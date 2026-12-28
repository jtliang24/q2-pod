/* M1 Plus: the keys at the end of a library scan. patch/navigation.c includes this after
 * m1plus_nav_back.c. priority_key closes the finished dialog by Return or Centre, but V2.3's knob
 * press is KEY_POWER (converted only where ringnav navigates, not on a dialog) and its Previous
 * KEY_BACK_BTN, so they turned the screen off and skipped a song. */
#if M1PLUS
static unsigned scan_closed; /* when the finished dialog closed; 0: none yet */
static unsigned scan_held;   /* a key down at that close, its release still to come */

/* V2.3 gives a hardware key's event no time (input_thread_run 0x63c070 sets its type and key
 * alone), so the close stamps the keys waiting in the main loop's queue: all were pressed before
 * it. They stay queued, as the window manager's key records need them. A key whose release isn't
 * there yet is scan_held: the last one queued, or the knob's press, the one release V2.3 delivers
 * across a window change (0x6a9064). The queue is read unlocked, as wheel_post does. */
static int scan_gone(void *ctx, event_t *event) {
    (void)ctx, (void)event;
    if (!*(volatile int *)SCAN_DONE) return 0;
    scan_closed = (unsigned)time_now_ms();
    scan_held = 0;
    char *keys = window_manager_get_input_device_status(window_manager());
    for (int i = 0; keys && i < INPUT_KEY_COUNT; ++i)
        if (I(keys, INPUT_KEYS + i * INPUT_KEY_SIZE) == KEY_POWER) scan_held = KEY_POWER;
    char *loop = main_loop();
    volatile unsigned short *q = loop ? P(loop, LOOP_QUEUE) : 0;
    unsigned cap = q ? q[3] : 0, r = cap ? q[0] : 0;
    unsigned n = !cap ? 0 : q[2] ? cap : (q[1] + cap - r) % cap;
    for (; n; --n, r = (r + 1) % cap) {
        char *e = (char *)q + 8 + r * LOOP_EVENT_SIZE;
        unsigned type = I(e, EVENT_TYPE), key = I(e, EVENT_KEY);
        if (type != EVT_KEY_DOWN && type != EVT_KEY_UP) continue;
        I(e, EVENT_TIME) = scan_closed;
        if (type == EVT_KEY_DOWN)
            scan_held = key;
        else if (key == scan_held)
            scan_held = 0;
    }
    return 0;
}

/* ringnav_ui_load: every window as it loads. */
void scan_dialog_open(widget_t *win) {
    if (!tk_strcmp(widget_get_prop_str(win, "name", ""), SCAN_DIALOG))
        widget_on(win, EVT_WINDOW_CLOSE, scan_gone, (void *)0);
}

/* A key's release or hold at a scan's end reaches neither the player nor the screen: while the
 * finished dialog is in front (SCAN_DONE from 1), and after it has gone when the key was pressed
 * before that (scan_gone). Its timer (0x47c0c0) sleeps 1 s on the UI thread and then quits it, so
 * such a press is dispatched once it has closed. scan_held lasts 2 s, so a release that never comes
 * can't take a later press. The knob's press and Back close the dialog. While it scans, Back is the
 * dialog's Cancel (0x47bbbc), as the Q2's Return is; other keys are V2.3's. So are a held Power and
 * its release (g_power_longkey), and a dark screen's keys. */
int scan_end_key(const event_t *event, unsigned key) {
    if (!g_backlight_status || g_power_longkey) return 0;
    widget_t *top = window_manager_get_top_window(window_manager());
    if (top && !tk_strcmp(widget_get_prop_str(top, "name", ""), SCAN_DIALOG)) {
        int back = key == (g_rotate_mode == 1 ? KEY_FWD_BTN : KEY_BACK_BTN) && knob_gate();
        if (!*(volatile int *)SCAN_DONE) {
            if (back) *(volatile char *)SCAN_STOP = 1;
            return back;
        }
        if (key == KEY_RETURN) return 0; /* priority_key's */
        if (key == KEY_POWER || key == KEY_CENTER || back) dialog_quit(top, 0);
        return 1;
    }
    if (!scan_closed) return 0;
    if ((unsigned)I(event, EVENT_TIME) == scan_closed) return 1;
    if (!scan_held || key != scan_held) return 0;
    int late = (unsigned)time_now_ms() - scan_closed <= 2000;
    if (!late || I(event, EVENT_TYPE) == EVT_KEY_UP) scan_held = 0;
    return late;
}
#endif
