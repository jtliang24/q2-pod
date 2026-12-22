/* M1 Plus: CD Ripper's names (V2.3's own code; V1.39 has no CD Ripper). Disc titles come from gnudb
 * and MusicBrainz over plain HTTP, and V2.3 puts them in shell commands for popen() as root and
 * copies them into fixed buffers without a bound (CALL_SITES CD_RIP). */
#include "navigation.h"
#include <stdarg.h>

#define CD_TEXT 0x80 /* the rip thread's title buffer, and each field of a disc's details */
#define CD_NAME 0x40 /* each stack buffer of extractSongName's three callers */
#define CD_TRACKS 99 /* the most a CD has; gnudb numbers them from 0 */
#define CD_URL 0x100 /* the stack buffer of a MusicBrainz or cover request's path */

/* src's first len bytes (or up to its NUL) into dst's n, cut between UTF-8 characters. */
static unsigned rip_cut(char *dst, const char *src, unsigned len, unsigned n) {
    unsigned k = 0;
    while (k < len && k < n && src[k]) ++k;
    if (k == n)
        for (k = n - 1; k && (src[k] & 0xc0) == 0x80; --k) {}
    memcpy(dst, src, k);
    dst[k] = 0;
    return k;
}

/* The rip thread's two strcpys of a title into that buffer, and a name's copy into a field of a
 * disc's details. */
void ringnav_rip_text(char *dst, const char *src) { rip_cut(dst, src ? src : "", ~0u, CD_TEXT); }

/* One side of gnudb's "Artist / Title", its trailing spaces trimmed. */
static void rip_side(char *dst, const char *src, unsigned len, unsigned n) {
    unsigned k = rip_cut(dst, src, len, n);
    while (k && dst[k - 1] == ' ') dst[--k] = 0;
}

/* Stock's extractSongName, each side cut to its buffer of n bytes: without a / neither is written,
 * and one character is skipped after it. */
static void rip_split_n(const char *dtitle, char *title, char *artist, unsigned n) {
    const char *slash = strstr(dtitle, "/");
    if (!slash) return;
    rip_side(artist, dtitle, (unsigned)(slash - dtitle), n);
    rip_side(title, slash + (slash[1] ? 2 : 1), ~0u, n);
}

/* parseCdInfo's and the other MusicBrainz lookup's extractSongName, into 0x40 bytes of stack each.
 */
void ringnav_rip_split(const char *dtitle, char *title, char *artist) {
    rip_split_n(dtitle, title, artist, CD_NAME);
}

/* parseCdInfo's two strcpys of those into the disc's details, which hold more: split gnudb's DTITLE
 * again. */
void ringnav_rip_title(char *dst) {
    char artist[CD_TEXT];
    rip_split_n(*(const char **)M1_CD_DTITLE, dst, artist, CD_TEXT);
}
void ringnav_rip_artist(char *dst) {
    char title[CD_TEXT];
    rip_split_n(*(const char **)M1_CD_DTITLE, title, dst, CD_TEXT);
}

/* The list builder's extractSongName. Stock then keeps a heap copy of each name for the list's row;
 * make those here, whole, in the frame's two slots above the title's buffer (CD_RIP skips stock's).
 */
void ringnav_rip_row(const char *dtitle, char *title, char *artist) {
    unsigned n = (unsigned)strlen(dtitle) + 1;
    char **row_title = (char **)(title + 0xc4), **row_artist = (char **)(title + 0xcc);
    (void)artist;
    *row_title = calloc(n, 1);
    *row_artist = calloc(n, 1);
    rip_split_n(dtitle, *row_title, *row_artist, n);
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

/* parsecdentryfile's extractKeyValue: the reader indexes its two arrays with the n of gnudb's
 * TTITLE<n> and EXTT<n> unchecked, so a line numbering no track of a CD loses its key and is passed
 * over. */
void ringnav_rip_key(char *line, char **key, char **value) {
    const char *n;
    ((void (*)(char *, char **, char **))M1_CD_KEY_VALUE)(line, key, value);
    if (!*key) return;
    n = strstr(*key, "TTITLE") ? *key + 6 : strstr(*key, "EXTT") ? *key + 4 : 0;
    if (n && (unsigned)strtol(n, 0, 10) >= CD_TRACKS) *key = "";
}

/* Its realloc of the EXTT array, to the line's n + 1 entries, the new ones unset, while
 * init_cdtrackdata frees one for each TTITLE: a zeroed array of every track instead. */
void *ringnav_rip_extt(void *list, unsigned size) {
    (void)size;
    return list ? list : calloc(CD_TRACKS, sizeof(char *));
}

/* The sprintf of a request's path, in MusicBrainz's lookups and the release's cover: cut to its
 * buffer. */
int ringnav_rip_url(char *path, const char *fmt, const char *a, unsigned b, unsigned c) {
    return snprintf(path, CD_URL, fmt, a, b, c);
}
