/* M1 Plus: Coverflow's covers by touch. patch/coverflow.c includes this where it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* The covers' touch (navigation.c slide_swipe): a swipe turns them a cover per CF_STRIDE px, as
 * the frame draws them (the flat fallback's at its own stride). A tap on the centre cover opens
 * it, as Centre does, and one on a side cover brings that cover to the centre. The back button's
 * press is its own. */
/* A finger on the covers (the frame's still test, fx_render): the M1's swipe holds them from its press to its
 * release (m1plus_nav_slide.c slide_swipe), as the Q2's tc.down. */
static int touched(void) { return slide_held(cf.slide); }
/* The Q2's are in coverflow.c's touch block, which the M1 leaves out; 1.8.4's coverflow_tail and coverflow_position.c
 * call them. A cover's step in SLIDE_OFFSET is slide_stride's, as carousel_glide's: V2.1's covers' slide_menu
 * height, where the Q2's is its item's width and spacer. */
int stride_of(widget_t *s) { return slide_stride(s); }
int covers_live(void) { return cf.slide && cf.screen == COVERS && !cf.timer; }

static int covers_touched(void *ctx, event_t *e) {
    (void)ctx;
    if (cf.screen != COVERS || !cf.slide || cf.timer) return 0;
    int xy[2] = { I(e, EVENT_X), I(e, EVENT_Y) }, depth = fx.frame != 0;
    widget_to_local(cf.covers, xy);
    int px = xy[0] < M1_BACK_W && xy[1] < 48 ? 0 : depth ? CF_STRIDE : slide_stride(cf.slide);
    int bounded = coverflow_bounded(cf.slide);
    int top = I(cf.slide, W_Y), d = xy[0] - CF_CX, far = d < 0 ? -d : d;
    if (!slide_swipe(cf.slide, e, px, bounded) || xy[1] < top || xy[1] >= top + I(cf.slide, W_H))
        return 0;
    if (far < ART_SIZE / 2) /* the centre cover */
        return pick((void *)(long)I(cf.slide, SLIDE_INDEX), 0);
    /* The side covers' places on the screen: the theme's shelf (coverflow.shelf, 1.8.1), its first cover x1 out and z1
     * back, each next one xs and zs further, seen from eye (coverflow.c pose's projection at rest). */
    int eye = cfs.eye > 0 ? cfs.eye : 1, x1 = cfs.x1 * eye / (eye + cfs.z1),
        xs = (cfs.x1 + cfs.xs) * eye / (eye + cfs.z1 + cfs.zs) - x1;
    if (xs < 1) xs = 1;
    int k = !depth || far < x1 + xs / 2 ? 1 : 2 + (far - x1 - xs / 2) / xs;
    slide_step(cf.slide, d < 0 ? -k : k, bounded);
    return 0;
}

/* A touch long-press's point (screen pixels) on the centre cover, whose album menu it opens
 * (navigation.c qm_hold), at rest. */
int coverflow_centre(int x, int y) {
    if (!cf.slide || cf.screen != COVERS || P(cf.slide, SLIDE_ANIMATOR) || I(cf.slide, SLIDE_OFFSET))
        return 0;
    int xy[2] = { x, y }, top = fx.frame ? CF_TOP : I(cf.slide, W_Y);
    widget_to_local(cf.covers, xy);
    return xy[0] >= CF_CX - ART_SIZE / 2 && xy[0] < CF_CX + ART_SIZE / 2 && xy[1] >= top &&
           xy[1] < top + ART_SIZE;
}
#endif
