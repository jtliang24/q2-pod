/* M1 Plus: Coverflow's covers by touch. patch/coverflow.c includes this in its touch block
 * (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* The covers' touch is coverflow.c's (touch): a drag follows the finger CF_DRAG_PX an album, the
 * release glides on at its speed, a tap brings a side cover to the centre or opens the centre one.
 * A cover's step in SLIDE_OFFSET is slide_stride's, as carousel_glide's: V2.3's covers' slide_menu
 * height, where the Q2's is its item's width and spacer. */
int stride_of(widget_t *s) { return slide_stride(s); }

/* A press at screen (x, y) in the back button's corner is the button's, not the covers'. */
static int back_corner(int x, int y) {
    int xy[2] = { x, y };
    widget_to_local(cf.covers, xy);
    return xy[0] < M1_BACK_W && xy[1] < 48;
}

/* A touch long-press's point (screen pixels) on the centre cover at rest, for its album or
 * playlist hold menu (queue_menu.c qm_hold). */
int coverflow_centre(int x, int y) {
    if (!cf.slide || cf.screen != COVERS || P(cf.slide, SLIDE_ANIMATOR) ||
        I(cf.slide, SLIDE_OFFSET))
        return 0;
    int xy[2] = { x, y }, top = fx.frame ? CF_TOP : I(cf.slide, W_Y);
    widget_to_local(cf.covers, xy);
    return xy[0] >= CF_CX - ART_SIZE / 2 && xy[0] < CF_CX + ART_SIZE / 2 && xy[1] >= top &&
           xy[1] < top + ART_SIZE;
}
#endif
