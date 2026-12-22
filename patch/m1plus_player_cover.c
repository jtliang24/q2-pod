/* M1 Plus: Now Playing's folder-image calls (PLAYER_COVER, ONLINE_COVER). patch/coverflow_art.c
 * includes this after coverflow_player_cover, whose fallbacks these are. */
#if M1PLUS
/* V2.3's parseplaycover_thd makes the call under parse_cover_mutex, which the album grids' worker
 * and Coverflow's hold too (V2.3 has no player cover lock), so the folder images and ffmpeg run
 * with it dropped, as grid_cover's ffmpeg does: the paths are the thread's own. Stock's finder runs
 * under it, after a cover or folder image stock would hold whole went to ffmpeg (ff_big), as
 * coverflow_player_cover orders them. */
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
