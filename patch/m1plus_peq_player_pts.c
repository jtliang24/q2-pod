/* M1 Plus: decoded(), LENGTH and the skip and stop flags at V2.3's hciplayer addresses
 * (tools/m1plus.py PLAYER_PROFILE passes them). patch/peq_player.c includes this where upstream's
 * stand (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* written_audio_pts: seconds decoded so far, NOPTS (-2^63) without a stream;
 * the length is {media-info}'s whole seconds (demo's mclGetPlayTime). */
static double decoded(void) {
    char *mp = MPCTX, *sh = mp ? *(char **)(mp + 0x2c) : 0, *ds = mp ? *(char **)(mp + 0x34) : 0;
    return sh && ds ? ((double (*)(void *, void *))WRITTEN_AUDIO_PTS)(sh, ds) : -1;
}
#define LENGTH (*(volatile int *)LENGTH_ADDR)
#define NEXT_FLAG (*(volatile int *)NEXT_FLAG_ADDR)
#define STOP_FLAG (*(volatile int *)STOP_FLAG_ADDR)
#define KEEP_GAPLESS (*(volatile int *)KEEP_GAPLESS_ADDR)
#define SEEK_PENDING (*(volatile int *)SEEK_PENDING_ADDR)
#endif
