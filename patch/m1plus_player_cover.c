/* M1 Plus: Now Playing's folder-image calls (PLAYER_COVER, ONLINE_COVER) and stock's folder-image
 * finder. patch/coverflow_art.c includes this after coverflow_player_cover, whose fallbacks these
 * are. */
#if M1PLUS
#ifndef PEQ_HOST
/* Whether stock's finder makes art of src: a picture it needn't hold whole, a PNG of 1 MiB at most
 * and in colour (its reader has none for greyscale), a JPEG of 6 MiB at most. */
static int finder_takes(const char *src) {
    int w, h, one, kind = picture_scan(src, &w, &h, &one);
    if (kind != PICTURE_PNG) return kind && !big_picture(src) && file_size(src) <= 6 << 20;
    unsigned char type = 0; /* IHDR's colour type */
    void *f = fopen(src, "rb");
    if (f && (fseek(f, 25, 0) || fread(&type, 1, 1, f) != 1)) type = 0;
    if (f) fclose(f);
    return type & 2 && !big_picture(src) && file_size(src) <= 1 << 20;
}
/* Whether one of the names the finder tries ahead of the folder's other pictures is there for it:
 * the track's own, cover and folder. */
static int finder_has_named(const char *track) {
    static const char *const ends[] = { ".jpeg", ".jpg", ".png" };
    const char *slash = strrchr(track, '/'), *dot = strrchr(track, '.');
    if (!slash) return 0;
    int folder = (int)(slash - track), base = dot > slash ? (int)(dot - track) : 1023;
    char src[1024];
    for (unsigned i = 0; i < 9; ++i) {
        const char *end = ends[i % 3];
        int n = i < 3 ? snprintf(src, sizeof src, "%.*s%s", base, track, end)
                      : snprintf(src, sizeof src, "%.*s/%s%s", folder, track,
                                 i < 6 ? "cover" : "folder", end);
        if (n < (int)sizeof src && finder_takes(src)) return 1;
    }
    return 0;
}
/* toolsGetExternCover's entry, so for Now Playing (whose file Home shows), the Albums grid (its own
 * call after grid_cover's too) and Folder view's folder row, which keeps what it finds: none beside
 * a cover or folder image stock would hold whole, unless a smaller picture of the names the finder
 * tries first is there too. The finder's probe refuses the big one, and with no other of those
 * names the finder would take the folder's next picture, a back cover, in its place. Counted in
 * art_refused, so an Albums row goes on to ffmpeg. */
static int kept_from_stock(const char *src);
static int kept(const char *src, const char *dst, int w, int h, unsigned *left) {
    return kept_from_stock(src);
}
int ringnav_extern_cover(const char *track, const char *dst, int w, int h) {
    return beside_art(track, dst, w, h, 0, 0, kept) && !finder_has_named(track)
               ? 0
               : stock_extern_cover_trampoline(track, dst, w, h);
}
#endif
/* V2.3's parseplaycover_thd makes the call under parse_cover_mutex, which the album grids' worker
 * and Coverflow's hold too (V2.3 has no player cover lock), so the folder images and ffmpeg run
 * with it dropped, as grid_cover's ffmpeg does: the paths are the thread's own. Stock's finder runs
 * under it, after a cover or folder image stock would hold whole went to ffmpeg (ff_big), as
 * coverflow_player_cover orders them. One ffmpeg can't make leaves the finder a smaller picture of
 * the names it tries first or nothing (ringnav_extern_cover), then a cover or folder image it can't
 * read, the track's own picture, or none. */
int m1plus_player_cover(const char *track, const char *dst, int w, int h) {
    unsigned left = FF_WAIT_MS; /* every ffmpeg in all, as coverflow_player_cover's */
    pthread_mutex_unlock((void *)parse_cover_mutex);
    int ok = beside_art(track, dst, w, h, 0, &left, ff_big);
    pthread_mutex_lock((void *)parse_cover_mutex);
    if (ok || toolsGetExternCover(track, dst, w, h) == 1) return 1;
    pthread_mutex_unlock((void *)parse_cover_mutex);
    ok = beside_art(track, dst, w, h, 0, &left, ff_thumb) ||
         (!marked_empty(track) && ff_thumb(track, dst, w, h, &left));
    pthread_mutex_lock((void *)parse_cover_mutex);
    return ok;
}
/* The same thread's covers from AirPlay, DLNA and HiFi (ONLINE_COVER), a downloaded file src that
 * V2.3 gives the finder, where V1.39 has toolsTidalSpecCover read the one file. The finder goes on
 * from a file it can't read (a server's error page, which curl_http_request takes for the picture,
 * or an empty file) to the folder's next picture, in /tmp the last track's cover, so it is never
 * asked. No JPEG or PNG is none, and so never gets to the shell and the uncapped ffmpeg stock's
 * routine has for a WebP. ffmpeg makes one stock would hold whole or can't make (a PNG over 1 MiB),
 * with the lock dropped as above; none if it can't. */
int m1plus_online_cover(const char *src, const char *dst, int w, int h) {
    int pw, ph, one;
    if (!picture_scan(src, &pw, &ph, &one)) return 0;
    if (!big_picture(src) && toolsTidalSpecCover(src, dst, w, h, 1) == 1) return 1;
    unsigned left = FF_WAIT_MS;
    pthread_mutex_unlock((void *)parse_cover_mutex);
    int ok = ff_thumb(src, dst, w, h, &left);
    pthread_mutex_lock((void *)parse_cover_mutex);
    return ok;
}
#endif
