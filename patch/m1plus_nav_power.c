/* M1 Plus: Power, V2.1's Idle page by role (upstream 1.6.4's ringnav_powermanager). patch/navigation.c includes this
 * where the Q2's stands. */
#if M1PLUS
/* V2.1's Idle page (powermanager_page), which System's row names Power (tools/m1plus.py M1_LABELS), is two swipe
 * pages: the sleep timer, then standby_scrollview's Auto-standby, Auto-shutdown, their minutes and a note. Upstream's
 * Power rows go first on that list, in its order: Standby Limit, Charge Limit, USB DAC Charging (usb_charge.c's, the
 * DAC_CHARGE that V2.1's DAC dialog switches), In-Vehicle Mode (V2.1's car_mode, its
 * System row hidden: m1plus_nav_sysset.c), Battery History and, with Rockbox on the card, Boot to; V2.1's rows follow.
 * V2.1's page finds its rows by name (widget_lookup), so their place is free, and its list shows five rows, so
 * Battery History is in view. No icons, as V2.1's rows. No Smart Wi-Fi (m1plus_smart_wifi.c), no Wake row (V2.1 has
 * its own Double Tap, and the knob's press is not Centre) and no Volume Guard (the touch wheel's). */
int ringnav_powermanager(widget_t *win, void *ctx) {
    static const char *const icons[] = { 0 };
    int result = stock_power_trampoline(win, ctx);
    widget_t *view = win ? widget_lookup(win, VIEW_POWER, 1) : (void *)0;
    if (!view) return result;
    unsigned stock = widget_count_children(view);
    pod_rows(win, VIEW_POWER, POD_STANDBY, 1, icons);
    pod_rows(win, VIEW_POWER, POD_CHARGE, 1, icons); /* Low Power left in 1.6.7 */
    usb_charge_row(win, view);
    pod_rows(win, VIEW_POWER, POD_CARMODE, 1, icons);
    widget_set_text_utf8(list_row_into(view, 0, battery_history, 0), tr("Battery History")); /* battery.c's page */
    boot_row(view);
    for (unsigned k = 0, n = widget_count_children(view); stock + k < n; ++k)
        widget_restack(widget_get_child(view, stock + k), k);
    return result;
}
#endif
