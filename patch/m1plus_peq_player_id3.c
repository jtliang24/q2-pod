/* M1 Plus: MP3 ReplayGain through V2.3's ID3v2 walker, whose arguments are swapped.
 * patch/peq_player.c includes this where it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
#undef STOCK_ID3
#undef AV_DICT_SET
#undef AV_DICT_FREE
#undef RG_EXPORT
/* V2.3's call takes (version, stream). It reads the rest of the header and returns the tag's size;
 * the frames of a tag that leads the file are read after it, so our walk goes first. */
#define STOCK_ID3 ((int (*)(int, void *))STOCK_ID3_ADDR)
#define AV_DICT_SET ((int (*)(void **, const char *, const char *, int))AV_DICT_SET_ADDR)
#define AV_DICT_FREE ((void (*)(void **))AV_DICT_FREE_ADDR)
#define RG_EXPORT ((int (*)(void *, void *))RG_EXPORT_ADDR)
int id3_gain(int version, void *s) {
    /* stream_tell, less the "ID3" and version the caller has read */
    long long at = AT(s, 0x30, long long) + AT(s, 0x28, int) - AT(s, 0x2c, int) - 4;
    int ret = STOCK_ID3(version, s);
    int fd = AT(s, 0x14, int);
    long long back = lseek64(fd, 0, 1);
    unsigned char h[10], f[256];
    char t[256];
    void *dict = 0;
    if (back >= 0 && lseek64(fd, at, 0) == at && read(fd, h, 10) == 10 && !memcmp(h, "ID3", 3) &&
        (h[3] == 3 || h[3] == 4)) {
        int v4 = h[3] == 4;
        long long end = at + 10 + id3_int(h + 6, 1);
        at += 10;
        if (h[5] & 0x40 && read(fd, h, 4) == 4)
            at += v4 ? id3_int(h, 1) : 4 + id3_int(h, 0); /* extended header */
        while (at + 10 <= end && lseek64(fd, at, 0) == at && read(fd, h, 10) == 10 && h[0]) {
            unsigned n = id3_int(h + 4, v4), k, key;
            if (!memcmp(h, "TXXX", 4) && n <= sizeof f && read(fd, f, n) == (int)n &&
                (k = id3_txxx(f, n, t, sizeof t)) &&
                k > (key = strlen(t)) + 1) /* t is written, then read */
                AV_DICT_SET(&dict, t, t + key + 1, 0);
            at += 10 + n;
        }
        RG_EXPORT(0, dict);
        AV_DICT_FREE(&dict);
    }
    if (back >= 0) lseek64(fd, back, 0);
    return ret;
}
#endif
