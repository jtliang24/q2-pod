/* M1 Plus: System Setting in the iPod's order. patch/navigation.c includes this before ringnav_systemset
 * (docs/m1plus-ipod-ui.md item 3). */
#if M1PLUS
/* The rows by role, as the Q2's sysset_order has them, then V2.1's extras, then maintenance, About last (the
 * user's order, Nov 6). V2.1's builder (systemset_sysset_page_init) makes a row per syssetMenu entry, its icon
 * get_systemset_showinfo's (two tables, which differ only in Double Tap's icon, by a GPIO), and its click reads
 * the row's name, which is its menu index, so restacking keeps each click. App Store moved to the Library (1.8.9). */
#define SYSSET_OTHER ((const char *)3) /* a row matching no role (a later firmware's, or sset_prove) */
static const char *const sysset_roles[] = {
    "sset_wifiset",    "sset_netservice", "sset_display",      ICON_FOLDERJUMP /* Controls */,
    "sset_powermanager" /* Power */,      "sset_keylock" /* Buttons lock, hidden */, "system_time", "system_language",
    "sset_carmode" /* In-Vehicle, hidden */,
    "sset_doublewake", "sset_tswake" /* Double Tap to Turn On, hidden */, "system_scrotate", "sset_theme",
    SYSSET_OTHER,      "system_update",   "system_reset",      "system_formatcard",
    "sset_about",
};
#define SYSSET_ROLES (sizeof sysset_roles / sizeof *sysset_roles)
static unsigned sysset_role(void *row) {
    unsigned other = 0;
    for (unsigned k = 0; k < SYSSET_ROLES; ++k) {
        const char *role = sysset_roles[k];
        if (role == SYSSET_OTHER) other = k;
        else if (draws_image(row, role, 0)) return k;
    }
    return other;
}
/* Restacks the rows once, each role in its place, rows of one role in V2.1's order. */
static void sysset_ipod_order(void *view) {
    void *rows[32];
    unsigned char role[32];
    unsigned n = view ? widget_count_children(view) : 0;
    if (n > sizeof rows / sizeof *rows) return;
    for (unsigned i = 0; i < n; ++i) {
        rows[i] = widget_get_child(view, i);
        role[i] = (unsigned char)sysset_role(rows[i]); /* < SYSSET_ROLES */
    }
    unsigned at = 0;
    for (unsigned k = 0; k < SYSSET_ROLES; ++k)
        for (unsigned i = 0; i < n; ++i)
            if (role[i] == k) widget_restack(rows[i], at++);
}
/* System settings in the iPod's order. Upstream 1.6.4 moved In-Vehicle Mode and Boot to onto Power (m1plus_nav_power.c),
 * and Buttons lock onto Controls, a row here opening Display's Controls page (m1plus_nav_display.c), where Double Tap to
 * Turn On is too. */
int ringnav_systemset(void *win, void *ctx) {
    /* V2.1's rows whose roles are other pages' rows now, and Language, as the Q2's (1.8.4): Q2 Pod's pages and labels
     * are English only, so V2.1's other languages read half-blank; hidden until they are translated (docs/internals.md,
     * English). */
    static const char *const hidden[] = { "system_language", "sset_carmode", "sset_keylock", "sset_doublewake",
                                          "sset_tswake" };
    int result = stock_systemset_trampoline(win, ctx);
    void *view = win ? widget_lookup(win, VIEW_SYSSET, 1) : (void *)0;
    if (!view) return result;
    widget_set_text_utf8(list_row_into(view, ICON_FOLDERJUMP, display_open, (void *)DISPLAY_CONTROLS), tr("Controls"));
    sysset_ipod_order(view);
    for (unsigned i = 0, n = widget_count_children(view); i < n; ++i)
        for (unsigned k = 0; k < sizeof hidden / sizeof *hidden; ++k)
            if (draws_image(widget_get_child(view, i), hidden[k], 0)) widget_set_visible(widget_get_child(view, i), 0, 0);
    return result;
}
/* Named as m1plus_nav_library.c's tidal_downloads is: the Q2's System order. */
static const void *const m1_unported_sysset_order __attribute__((unused)) = sysset_order;
#endif
