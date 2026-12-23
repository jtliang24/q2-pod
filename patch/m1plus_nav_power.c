/* M1 Plus: Power, V2.3's Idle page by role (upstream 1.6.4's ringnav_powermanager).
 * patch/navigation.c includes this where the Q2's stands. */
#if M1PLUS
extern int stock_shutdown_row_trampoline(widget_t *, event_t *);

static int power_switch_off(int shutdown) {
    /* V2.3's Auto-shutdown uses a signed word, its Auto-standby a byte. */
    return shutdown ? *(volatile int *)&g_savepower_mode <= 0 : !g_standbyflag;
}

/* Stock's row callbacks receive the Power window as context. Ask before invoking
 * either callback, so its switch, settings and idle timers still change together. */
static int power_switch_allowed(widget_t *win, int shutdown) {
    if ((shutdown && !st.charge_limit) || !power_switch_off(shutdown)) return 1;
    widget_t *wm = window_manager();
    char ask[0x200];
    if (shutdown)
        tk_snprintf(ask, sizeof ask, "%s\n%s",
                    tr("Charge Limit is not enforced while the M1 Plus is off."),
                    tr("Enable Auto-shutdown?"));
    else
        tk_snprintf(ask, sizeof ask, "%s\n%s", tr("Standby may leave the M1 Plus unresponsive."),
                    tr("Use Auto-shutdown instead. Enable Standby?"));
    if (confirm_over(ask, tr("Accept"), 0) != 10) return 0;
    /* During the modal loop another input could have closed Power or enabled the switch. */
    for (unsigned i = widget_count_children(wm); i--;)
        if (widget_get_child(wm, i) == win) return power_switch_off(shutdown);
    return 0;
}

int ringnav_m1_standby_row(widget_t *win, event_t *event) {
    return power_switch_allowed(win, 0) ? stock_standby_row_trampoline(win, event) : 0;
}

int ringnav_m1_shutdown_row(widget_t *win, event_t *event) {
    return power_switch_allowed(win, 1) ? stock_shutdown_row_trampoline(win, event) : 0;
}

/* V2.3's Idle page (powermanager_page), which System's row names Power (tools/m1plus.py M1_LABELS),
 * is two swipe pages: the sleep timer, then standby_scrollview's Auto-standby, Auto-shutdown, their
 * minutes and a note. Upstream's Power rows go first on that list: Standby Limit, Charge Limit,
 * Full Charge Once, USB DAC Charging (usb_charge.c's, the DAC_CHARGE that V2.3's DAC dialog
 * switches), Battery History, In-Vehicle Mode (V2.3's car_mode, its System row hidden:
 * m1plus_nav_sysset.c) and, with Rockbox on the card, Boot to; V2.3's rows follow. V2.3's page
 * finds its rows by name (widget_lookup), so their place is free. Its list shows five rows, so
 * Battery History is fifth, in view, not after In-Vehicle Mode as upstream has it. No icons, as
 * V2.3's rows. No Smart Wi-Fi (m1plus_smart_wifi.c), no Wake row (V2.3 has its own Double Tap, and
 * the knob's press is not Centre) and no Volume Guard (the touch wheel's). */
int ringnav_powermanager(widget_t *win, void *ctx) {
    static const char *const icons[] = { 0 };
    int result = stock_power_trampoline(win, ctx);
    widget_t *view = win ? widget_lookup(win, VIEW_POWER, 1) : (void *)0;
    if (!view) return result;
    unsigned stock = widget_count_children(view);
    pod_rows(win, VIEW_POWER, POD_STANDBY, 1, icons);
    pod_rows(win, VIEW_POWER, POD_CHARGE, 1, icons); /* Low Power left in 1.6.7 */
    pod_rows(win, VIEW_POWER, POD_FULL_ONCE, 1, icons);
    usb_charge_row(win, view);
    widget_set_text_utf8(list_row_into(view, 0, battery_history, 0),
                         tr("Battery History")); /* battery.c's page */
    pod_rows(win, VIEW_POWER, POD_CARMODE, 1, icons);
    boot_row(view);
    for (unsigned k = 0, n = widget_count_children(view); stock + k < n; ++k)
        widget_restack(widget_get_child(view, stock + k), k);
    return result;
}
#endif
