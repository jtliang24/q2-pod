/* M1 Plus: Now Playing's folder-image calls (PLAYER_COVER, ONLINE_COVER) and stock's folder-image
 * finder. patch/coverflow_art.c includes this after coverflow_player_cover, whose fallbacks these
 * are. */
#if M1PLUS
#ifndef PEQ_HOST
/* toolsGetExternCover's entry, so for Now Playing (whose file Home shows), the Albums grid (its own
 * call after grid_cover's too) and Folder view's folder row, which keeps what it finds: none beside
 * a cover or folder image stock would hold whole. The finder's probe refuses that one, and the
 * finder would take the folder's next picture, a back cover, in its place. Counted in art_refused,
 * so an Albums row goes on to ffmpeg. */
static int kept_from_stock(const char *src);
static int kept(const char *src, const char *dst, int w, int h, unsigned *left) {
    return kept_from_stock(src);
}
int ringnav_extern_cover(const char *track, const char *dst, int w, int h) {
    return beside_art(track, dst, w, h, 0, 0, kept)
               ? 0
               : stock_extern_cover_trampoline(track, dst, w, h);
}
#endif
/* V2.3's parseplaycover_thd makes the call under parse_cover_mutex, which the album grids' worker
 * and Coverflow's hold too (V2.3 has no player cover lock), so the folder images and ffmpeg run
 * with it dropped, as grid_cover's ffmpeg does: the paths are the thread's own. Stock's finder runs
 * under it, after a cover or folder image stock would hold whole went to ffmpeg (ff_big), as
 * coverflow_player_cover orders them. One ffmpeg can't make leaves the finder nothing
 * (ringnav_extern_cover), then a smaller cover or folder image, the track's own picture, or none.
 */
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
 * V2.3 gives the finder, where V1.39 has toolsTidalSpecCover read the one file. The finder's probe
 * refuses one stock would hold whole and goes on to the folder's next picture, in /tmp the last
 * track's cover, so ffmpeg alone makes it, with the lock dropped as above; none if it can't. */
int m1plus_online_cover(const char *src, const char *dst, int w, int h) {
    if (!big_picture(src)) return toolsGetExternCover(src, dst, w, h);
    unsigned left = FF_WAIT_MS;
    pthread_mutex_unlock((void *)parse_cover_mutex);
    int ok = ff_thumb(src, dst, w, h, &left);
    pthread_mutex_lock((void *)parse_cover_mutex);
    return ok;
}
#endif
