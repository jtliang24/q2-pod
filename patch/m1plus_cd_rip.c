/* M1 Plus: CD Ripper's names (V2.3's own code; V1.39 has no CD Ripper). Disc titles come from gnudb
 * and MusicBrainz over plain HTTP, and V2.3 puts them in shell commands for popen() as root
 * (CALL_SITES CD_RIP). */
#include "navigation.h"
#include <stdarg.h>

#define CD_TEXT 0x80 /* the rip thread's title buffer, and each field of a disc's details */

/* The rip thread's two strcpys of a title into that buffer: cut between UTF-8 characters. */
void ringnav_rip_text(char *dst, const char *src) {
    unsigned k = 0;
    while (k < CD_TEXT && src[k]) ++k;
    if (k == CD_TEXT)
        for (k = CD_TEXT - 1; k && (src[k] & 0xc0) == 0x80; --k) {}
    memcpy(dst, src, k);
    dst[k] = 0;
}

/* The thread's call of stock's helper (0x530ec8) that sprintfs the album into 0x100-byte paths of
 * the output's folder: the album cut as a title is. */
void ringnav_rip_dir(char *dir, const char *album, int count) {
    char cut[CD_TEXT];
    ringnav_rip_text(cut, album);
    ((void (*)(char *, const char *, int))M1_CD_RIP_DIR)(dir, cut, count);
}

/* The thread's two snprintfs of the ffmpeg command: every "%s" goes in single quotes (sh_quoted),
 * so the shell expands nothing. A command that does not fit n is ":", never a cut one. */
int ringnav_rip_cmd(char *cmd, unsigned n, const char *fmt, ...) {
    unsigned at = 0, k, w;
    const char *q;
    va_list ap;
    va_start(ap, fmt);
    for (; (q = strstr(fmt, "\"%s\"")); fmt = q + 4, at += w) {
        k = (unsigned)(q - fmt);
        if (at + k + 3 > n) goto no; /* sh_quoted writes '' and NUL unasked */
        memcpy(cmd + at, fmt, k);
        at += k;
        if (!(w = sh_quoted(cmd + at, n - at, "\"%s\"", va_arg(ap, const char *)))) goto no;
    }
    va_end(ap);
    for (k = 0; fmt[k]; ++k) {}
    if (at + k >= n) goto no;
    memcpy(cmd + at, fmt, k + 1);
    return (int)(at + k);
no:
    return snprintf(cmd, n, ":");
}

/* The snprintf of the pgrep that finds that ffmpeg to kill it: the whole pattern in single quotes,
 * so a ' in the track's path cannot end them. */
int ringnav_rip_pgrep(char *cmd, unsigned n, const char *fmt, const char *path) {
    char pattern[0x200];
    unsigned len = (unsigned)snprintf(pattern, sizeof pattern, "ffmpeg -y -i %s -c:a", path);
    unsigned at = len < sizeof pattern ? sh_quoted(cmd, n, "pgrep -a -f \"%s\"", pattern) : 0;
    (void)fmt; /* pgrep -a -f '<the pattern>' */
    return at ? (int)at : snprintf(cmd, n, ":");
}
