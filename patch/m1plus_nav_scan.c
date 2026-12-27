/* M1 Plus: the keys at the end of a library scan. patch/navigation.c includes this after
 * m1plus_nav_back.c. priority_key closes the finished dialog by Return or Centre, but V2.3's knob
 * press is KEY_POWER (converted only where ringnav navigates, not on a dialog) and its Previous
 * KEY_BACK_BTN, so they turned the screen off and skipped a song. */
#if M1PLUS
static unsigned scan_closed; /* when the finished dialog closed; 0: none yet */

static int scan_gone(void *ctx, event_t *event) {
    (void)ctx, (void)event;
    if (*(volatile int *)SCAN_DONE) scan_closed = (unsigned)time_now_ms();
    return 0;
}

/* ringnav_ui_load: every window as it loads. */
void scan_dialog_open(widget_t *win) {
    if (!tk_strcmp(widget_get_prop_str(win, "name", ""), SCAN_DIALOG))
        widget_on(win, EVT_WINDOW_CLOSE, scan_gone, (void *)0);
}

/* A key's release or hold at a scan's end reaches neither the player nor the screen: while the
 * finished dialog is in front (SCAN_DONE from 1), and after it has gone when the key was pressed
 * before that. Its timer (0x47c0c0) sleeps 1 s on the UI thread and then quits it, so such a press
 * is dispatched once it has closed; its event is stamped when pressed, and 2 s holds the sleep.
 * Nothing is left to clear. The knob's press and Back close the dialog. A held Power and its
 * release (g_power_longkey), and a dark screen's keys, are V2.3's. */
int scan_end_key(const event_t *event, unsigned key) {
    if (!g_backlight_status || g_power_longkey) return 0;
    widget_t *top = window_manager_get_top_window(window_manager());
    if (top && *(volatile int *)SCAN_DONE &&
        !tk_strcmp(widget_get_prop_str(top, "name", ""), SCAN_DIALOG)) {
        if (key == KEY_RETURN) return 0; /* priority_key's */
        if (key == KEY_POWER || key == KEY_CENTER ||
            (key == (g_rotate_mode == 1 ? KEY_FWD_BTN : KEY_BACK_BTN) && knob_gate()))
            dialog_quit(top, 0);
        return 1;
    }
    return scan_closed && scan_closed - (unsigned)I(event, EVENT_TIME) <= 2000;
}
#endif
