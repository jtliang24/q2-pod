/* M1 Plus: the album rows' art keys on V2.3's album_page. patch/navigation.c includes this where it
 * stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* album_page's albumcoverinfo_init calls (0x5262d0, 0x526310, 0x526480), an artist's albums too. */
static const char *page_key(char *buf, void *list, unsigned i) {
    const char *k = artist_key(buf, list, i);
    return k ? k : split_key(buf, list, i);
}
#endif
