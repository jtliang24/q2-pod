#!/usr/bin/env python3
"""HTTPS requests from several threads at once through a build's libcurl, as Tidal's pages make them, under qemu-mipsel.
Usage: test/m1plus/tls_threads.py BUILD [--libcurl FILE] (FILE stands in for the build's own libcurl)

A small MIPS program runs in the build's root filesystem against a server on this machine: THREADS threads, each with
ROUNDS new connections. glibc's heap checks are on. Every request must verify the server and bring its body back whole.
A libcurl whose mbedTLS has no thread support (docs/third-party.md#curl-and-mbedtls) damages the heap or fails handshakes.
Needs unsquashfs, openssl, qemu-mipsel, and the toolchain and curl that tools/thirdparty.py caches (a build has made them).
"""
import argparse, http.server, pathlib, shutil, ssl, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]/'tools'))
from m1plus import m1_thirdparty

THREADS, ROUNDS = 8, 12
BODY = bytes(range(256)) * 64

CLIENT = r'''
#include <curl/curl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
static char **args;
static int rounds, bad;
static size_t take(char *p, size_t size, size_t n, void *at) {
    size_t *got = at;
    for (size_t i = 0; i < size * n; i++, ++*got)
        if ((unsigned char)p[i] != (*got & 255)) return 0;
    return size * n;
}
static void *worker(void *unused) {
    for (int i = 0; i < rounds; i++) {
        size_t got = 0;
        long status = 0;
        CURL *c = curl_easy_init();
        curl_easy_setopt(c, CURLOPT_URL, args[1]);
        curl_easy_setopt(c, CURLOPT_CAINFO, args[2]);
        curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L);
        curl_easy_setopt(c, CURLOPT_TIMEOUT, 60L);
        curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, take);
        curl_easy_setopt(c, CURLOPT_WRITEDATA, &got);
        CURLcode r = curl_easy_perform(c);
        curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &status);
        curl_easy_cleanup(c);
        if (r || status != 200 || got != (size_t)atoi(args[5])) {
            __sync_fetch_and_add(&bad, 1);
            printf("curl %d (%s), status %ld, %u bytes\n", r, curl_easy_strerror(r), status, (unsigned)got);
        }
    }
    return 0;
}
int main(int argc, char **argv) { /* URL CA THREADS ROUNDS BYTES */
    pthread_t t[64];
    int n = atoi(argv[3]);
    args = argv;
    rounds = atoi(argv[4]);
    if (argc != 6 || n > 64 || curl_global_init(CURL_GLOBAL_DEFAULT)) return 2;
    for (int i = 0; i < n; i++) if (pthread_create(&t[i], 0, worker, 0)) return 3;
    for (int i = 0; i < n; i++) pthread_join(t[i], 0);
    printf("%d requests, %d failed\n", n * rounds, bad);
    return bad != 0;
}
'''


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Length', str(len(BODY)))
        self.end_headers()
        self.wfile.write(BODY)

    def log_message(self, *args):
        pass


class Server(http.server.ThreadingHTTPServer):
    """Each connection's handshake is in its own thread, so that they overlap here too."""
    daemon_threads = True
    request_queue_size = 64
    context: ssl.SSLContext

    def finish_request(self, request, client_address):
        with self.context.wrap_socket(request, server_side=True) as s:
            super().finish_request(s, client_address)

    def handle_error(self, request, client_address):
        pass  # the client reports its own failures


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('build', type=pathlib.Path)
    ap.add_argument('--libcurl', type=pathlib.Path)
    args = ap.parse_args()
    qemu = shutil.which('qemu-mipsel') or shutil.which('qemu-mipsel-static') or sys.exit('tls_threads.py: no qemu-mipsel on PATH')
    with tempfile.TemporaryDirectory(prefix='m1-tls-') as d:
        tmp = pathlib.Path(d)
        root = tmp/'root'
        subprocess.run(['unsquashfs', '-q', '-no-xattrs', '-d', root, args.build/'rootfs.squashfs', 'lib', 'usr/lib'],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        installed = (root/'usr/lib/libcurl.so.4').resolve()
        if args.libcurl: shutil.copyfile(args.libcurl, installed)
        thirdparty = m1_thirdparty()
        curl = thirdparty.build('curl')
        (tmp/'client.c').write_text(CLIENT)
        subprocess.run([*thirdparty.Env({}, 0).cc.split(), '-O2', f'-I{curl}/usr/include', tmp/'client.c', '-o', tmp/'client',
                        installed, f'-Wl,-rpath-link,{root}/usr/lib', '-lpthread'], check=True)
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes',
                        '-keyout', tmp/'key.pem', '-out', tmp/'cert.pem', '-days', '2', '-subj', '/CN=127.0.0.1',
                        '-addext', 'subjectAltName=IP:127.0.0.1'], check=True, stderr=subprocess.DEVNULL)
        server = Server(('127.0.0.1', 0), Handler)
        server.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server.context.load_cert_chain(tmp/'cert.pem', tmp/'key.pem')
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            p = subprocess.run([qemu, '-L', root, '-E', 'MALLOC_CHECK_=3', '-E', 'MALLOC_PERTURB_=165', tmp/'client',
                                f'https://127.0.0.1:{server.server_port}/', tmp/'cert.pem', str(THREADS), str(ROUNDS), str(len(BODY))],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300, cwd=tmp)
            code, out = p.returncode, p.stdout
        except subprocess.TimeoutExpired as e:
            code, out = 'none, still running after 300 s', (e.stdout or b'').decode(errors='replace')
        server.shutdown()
    if code != 0: sys.exit(f'{out}FAIL {THREADS} threads of HTTPS requests at once: exit {code}')
    print(f'ok   {THREADS} threads of HTTPS requests at once: {out.strip()}')


if __name__ == '__main__':
    main()
