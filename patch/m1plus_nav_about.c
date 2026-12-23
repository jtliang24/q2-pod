/* M1 Plus: About's CFW. Version and Credits rows in V2.3's own rows. patch/navigation.c includes
 * this where it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* V2.3's About (systemset_about_page_init's widget_foreach callback, 0x4a1d20): each row is a
 * list_item holding one hscroll_label, getFormatString's title and the value as "%s:%s"; FW.
 * Version is scrlabel1, from demo's version literal (the updater tag). It shows the stock
 * firmware's again, and a row in the same widgets and styles after it shows this build's. */
static void about_row(void *label, const char *key, const char *value) {
    char title[0x100], text[0x200];
    getFormatString(key, title, sizeof title);
    tk_snprintf(text, sizeof text, "%s:%s", title, value);
    widget_set_text_utf8(label, text);
}
/* Wi-Fi MAC: its 17 characters run close to the row's end, so a tap or Centre on its row toasts the
 * value whole, the label's text after the title's ':', as the Q2's about_mac does. */
static int about_mac(void *label, event_t *event) {
    char text[0x200];
    const char *mac = text;
    widget_get_text_utf8(label, text, sizeof text);
    while (*mac && *mac != ':') ++mac;
    if (*mac && mac[1]) toast(mac + 1);
    return 0;
}
/* The rows but Wi-Fi MAC's: a click that does nothing, so every row is one of ringnav's targets
 * (its clickable rows) and the knob's highlight walks them all in order, as on the Q2, whose stock
 * rows all click. */
static int about_none(void *row, event_t *event) { return 0; }
/* A row in V2.3's About's widgets and styles, at its end. */
static void *about_item(void *view, const char *text) {
    void *item = list_item_create(view, 0, 0, 0, 0);
    widget_use_style(item, ROW_STYLE);
    void *label = hscroll_label_create(item, 12, 20, 260, 21);
    widget_use_style(label, ROW_LABEL_STYLE);
    widget_set_text_utf8(label, text);
    return item;
}
int ringnav_about(void *win, void *ctx) {
    int result = stock_about_trampoline(win, ctx);
    void *view = win ? widget_lookup(win, VIEW_ABOUT, 1) : (void *)0;
    void *fw = win ? widget_lookup(win, ABOUT_FW_LABEL, 1) : (void *)0;
    void *mac = win ? widget_lookup(win, ABOUT_MAC_LABEL, 1) : (void *)0;
    if (mac && P(mac, W_PARENT)) widget_on(P(mac, W_PARENT), EVT_CLICK, about_mac, mac);
    if (view && fw) {
        about_row(fw, "about_version", STOCK_VERSION);
        char cfw[0x100];
        tk_snprintf(cfw, sizeof cfw, "CFW. Version:%s", Q2POD_VERSION);
        widget_restack(about_item(view, cfw), 2);
    }
    for (unsigned i = 0, n = view ? widget_count_children(view) : 0; i < n; ++i) {
        void *row = widget_get_child(view, i);
        if (row && (!mac || row != P(mac, W_PARENT))) widget_on(row, EVT_CLICK, about_none, row);
    }
    if (view && fw)
        widget_on(about_item(view, tr("Credits")), EVT_CLICK, about_credits, 0); /* settings.c */
    return result;
}
#endif
