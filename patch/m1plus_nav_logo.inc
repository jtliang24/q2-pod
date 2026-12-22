/* M1 Plus: logo_sync's checks of a 320x480 card logo. patch/navigation.c includes this where it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
    const char *err = logo_refused;
    (void)unused;
    const char *src = LOGO_SRC;
    if (card_absent(src)) src = LOGO_OLD;
    if (access(src, 0)) {
        /* Only two definite absences clear the internal copy. */
        err = 0;
        if (*__errno_location() == 2 && card_mounted()) unlink(LOGO_DST);
    } else {
        b = read_all(src, LOGO_MAX, &n);
        if (strcmp(src, LOGO_OLD) && (!b || jpeg_size(b, n) != (320u << 16 | 480)) &&
            !access(LOGO_OLD, 0)) { /* the Q2's: the old folder's logo when the new one won't do */
            free(b);
            src = LOGO_OLD;
            b = read_all(src, LOGO_MAX, &n);
        }
    }
    if (b && jpeg_size(b, n) == (320u << 16 | 480)) {
#endif
