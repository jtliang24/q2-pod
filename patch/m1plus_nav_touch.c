/* M1 Plus: Return synthesis, and the touch long-press that opens a row's hold menu.
 * patch/input_gates.c includes this beside ringnav_input (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
extern void coverflow_lost_touch(void);

/* A key's press and release, as the input thread queues a key's (the window manager drops a
 * release whose press it never saw: input_device_status). */
void dispatch_key(unsigned key) {
    unsigned ev[12] = { 0 };
    ev[1] = sizeof ev; /* event_t's size */
    ev[EVENT_KEY / 4] = key;
    ev[EVENT_TYPE / 4] = EVT_KEY_DOWN;
    stock_input_trampoline(window_manager(), (void *)ev);
    ev[EVENT_TYPE / 4] = EVT_KEY_UP;
    stock_input_trampoline(window_manager(), (void *)ev);
}
void dispatch_key_return(void) { dispatch_key(KEY_RETURN); }

/* Touch long-press: a press held still LONG_PRESS_MS on a row or tile of a library page opens
 * that row's hold menu, as Play/Pause held on a highlighted row does (qm_hold takes the row under
 * the finger). The native press is aborted, as a claimed pull is (pull_event), and the release's
 * click swallowed, so the row doesn't open as well. A press that moves is the list's scroll. */
static int lp_select(void *top) {
    /* A card app's covers: the centre one, whose row addon_hold takes */
    if (coverflow_app_at(top) >= 0) return coverflow_centre(st.lp_x, st.lp_y);
    const char *name = widget_get_prop_str(top, "name", "");
    if (tk_strcmp(name, "addon_page")) return 0;
    void *w = surface_under(top, (void *)0, (void *)0, 0);
    int cur = w && load(&g_menu, w, 0) && g_menu.kind == 1 ? lp_entry(&g_menu) : -1;
    if (cur < 0) return 0;
    ringnav_select(w, g_menu.id[cur], g_menu.rows);
    return 1;
}

/* The pages a hold can act on: V2.3's library pages, the payload's track lists (Most Played,
 * Ratings' and Long Songs', Coverflow's tracks), Coverflow's covers and the tracks. On the Library
 * qm_hold takes the Hi-Res row alone: a hold on another leaves its press to the row. */
static int lp_page(void *top) {
    const char *name = top ? widget_get_prop_str(top, "name", "") : "";
    if (!tk_strcmp(name, "addon_page") || !tk_strcmp(name, "library_page")) return 1;
    int ctx = top ? context_id(name) : -1;
    return ctx >= 0 &&
           (contexts[ctx].kind >= CTX_FOLDER || m1_page_tracks(top) || coverflow_album(top) ||
            coverflow_playlist(top) || coverflow_app_at(top) >= 0);
}

static int lp_fire(const void *unused) {
    (void)unused;
    st.lp_timer = 0;
    void *wm = window_manager(), *top = window_manager_get_top_window(wm);
    if (!top || top != st.lp_top || !window_manager_get_pointer_pressed(wm)) return 0;
    st.lp_touch = 1;
    int taken = lp_select(top) && addon_hold(top);
    if (!taken) taken = qm_hold();
    st.lp_touch = 0;
    if (!taken) return 0;
    st.lp_swallow = 1;
    unsigned abort_event[12];
    pointer_event_init(abort_event, EVT_POINTER_ABORT, top, st.lp_x, st.lp_y);
    widget_dispatch_event_to_target_recursive(top, (event_t *)abort_event);
    /* The abort goes down top's target chain, not to top's own handlers: Coverflow's touch, which
     * takes its release on the page, ends here, so no later release opens the album as a tap. */
    coverflow_lost_touch();
    return 0; /* RET_REMOVE */
}

static void lp_input(void *e) {
    unsigned type = e ? (unsigned)I(e, EVENT_TYPE) : 0;
    if (type == EVT_INPUT_POINTER_DOWN) {
        st.lp_swallow = 0;
        stop_timer(&st.lp_timer);
        void *top = window_manager_get_top_window(window_manager());
        if (!lp_page(top)) return;
        st.lp_top = top;
        screen_point(e, &st.lp_x, &st.lp_y); /* the widgets', and the abort's (lp_fire) */
        rearm(&st.lp_timer, lp_fire, LONG_PRESS_MS);
    } else if (st.lp_timer && type == EVT_INPUT_POINTER_MOVE) {
        int x, y;
        screen_point(e, &x, &y);
        int dx = x - st.lp_x, dy = y - st.lp_y;
        if (dx >= PULL_CLAIM_PX || -dx >= PULL_CLAIM_PX || dy >= PULL_CLAIM_PX ||
            -dy >= PULL_CLAIM_PX)
            stop_timer(&st.lp_timer);
    } else if (type == EVT_POINTER_UP)
        stop_timer(&st.lp_timer);
}

/* A press outside the hold menu, or outside the rating picker on Now Playing (its back button
 * included), closes it, as OK closes the menu and Return the Q2's picker: the menu runs nothing
 * (qm_close), the picker keeps the rating it had (rate_close(0)). The press goes no further, so
 * nothing under it is pressed, and its release finds no press to click. */
static int outside_of(void *w, int x, int y) {
    int xy[2] = { x, y };
    widget_to_local(w, xy);
    return xy[0] < 0 || xy[1] < 0 || xy[0] >= I(w, W_W) || xy[1] >= I(w, W_H);
}
static int touch_closes(void *e) {
    if (!e || I(e, EVENT_TYPE) != EVT_INPUT_POINTER_DOWN || !usable()) return 0;
    void *top = window_manager_get_top_window(window_manager()), *panel;
    int x, y;
    screen_point(e, &x, &y);
    if (st.qm_dialog && top == st.qm_dialog && outside_of(top, x, y)) {
        m1_qm_close();
        return 1;
    }
    if (st.rate_on && top == st.rate_on && (panel = widget_lookup(top, "rate_panel", 0)) &&
        outside_of(panel, x, y)) {
        m1_rate_close(0);
        return 1;
    }
    return 0;
}

/* playback.c's Volume guard is the Q2 touch wheel's (#if !M1PLUS there): the M1 Plus turns a knob,
 * and Power has no Volume Guard row. pod_values and ringnav_sleep still name these. */
int wheel_guard __attribute__((section(".scratch")));
void wheel_guard_reset(void) {}
#endif
