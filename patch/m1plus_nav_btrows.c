/* M1 Plus: the Bluetooth page's rows. patch/settings.c includes this before the Q2's
 * ringnav_btrows. */
#if M1PLUS
/* The Bluetooth page's list, rebuilt whole on every search and link change: V2.3's rows with
 * Bluetooth on, then the device lists. Resume on connect and Control Device Volume follow the
 * fourth row each time, then, with a headset connected, Headset Button Test. The Q2's Bluetooth
 * Options page is unported (docs/m1plus-unported.md), so the rows stay here. No Receive Audio,
 * whose BT_SERVICE sites are unported (V2.3's getBtService), nor Auto Reconnect. */
int ringnav_btrows(widget_t *win, void *ctx) {
    static const char *const icons[] = { 0 };
    enum { OURS = 2 };
    int result = stock_btrows_trampoline(win, ctx);
    if (!g_bluetoothflag) return result;
    /* V2.3's (0x4a4194) takes any widget of the page, as its clicks pass their rows */
    win = win ? widget_get_window(win) : (void *)0;
    pod_rows(win, VIEW_BLUETOOTH, POD_RESUME, 1, icons);
    pod_rows(win, VIEW_BLUETOOTH, POD_BT_LINK, 1, icons);
    widget_t *view = win ? widget_lookup(win, VIEW_BLUETOOTH, 1) : (void *)0;
    unsigned n = view ? widget_count_children(view) : 0;
    if (n < OURS) return result;
    for (unsigned k = 0; k < OURS; ++k) {
        widget_t *row = widget_get_child(view, n - OURS + k);
        widget_resize(row, I(row, W_W), BT_ROW_H);
        widget_restack(row, 4 + k);
    }
    if (!bt_linkstatus || bt__recv_pageflag || headset_phone_link()) return result;
    widget_t *label = list_row_core(view, 0, 0, 0, 315, 0);
    /* V2.3's row is the label's list_item itself: its parent is the list */
    widget_t *item = P(label, W_PARENT);
    widget_set_text_utf8(label, tr("Headset Button Test"));
    widget_on(item, EVT_CLICK, button_test_click, label);
    widget_on(label, EVT_DESTROY, setting_gone, label);
    widget_resize(item, I(item, W_W), BT_ROW_H);
    widget_restack(item, 4 + OURS);
    return result;
}
/* The Q2's Bluetooth Options page, followed on the headset poll */
void bt_options_poll(void) {}
#endif
