/* M1 Plus: System Setting in the iPod's order. patch/navigation.c includes this before
 * ringnav_systemset (docs/m1plus-ipod-ui.md item 3). */
#if M1PLUS
/* The rows by role in upstream's sysset_order: each id's V2.3 row (0 for a row V2.3 lacks), then
 * V2.3's extras by the id they follow: Screen Rotation and Theme after Language (Display's group,
 * the user's answer, Dec 6), Format card after Reset, and the rows other pages have (hidden below)
 * with upstream's hidden ones; a row no role names before About. V2.3's builder
 * (systemset_sysset_page_init) makes a row per syssetMenu entry, its icon get_systemset_showinfo's
 * (two tables, which differ only in Double Tap's icon, by a GPIO), and its click reads the row's
 * name, which is its menu index, so restacking keeps each click. App Store moved to the Library
 * (1.8.9). */
#define SYSSET_OTHER                                                                               \
    ((const char *)3) /* a row matching no role (a later firmware's, or sset_prove) */
static const char *const sysset_ids[] = {
    "system_language" /* 0 Language, hidden */,
    "sset_wifiset" /* 1 Wireless */,
    "sset_netservice" /* 2 Network */,
    "sset_display" /* 3 Display */,
    "sset_powermanager" /* 4 Power */,
    0 /* 5 Wheel Function */,
    "sset_carmode" /* 6 In-Vehicle, Power's: hidden */,
    0 /* 7 General */,
    0 /* 8 System */,
    0 /* 9 Certification, V1.39's: V2.3's sset_prove stays SYSSET_OTHER's */,
    0 /* 10 Appearance: our row draws Display's icon, so it follows Display */,
    ICON_FOLDERJUMP /* 11 Controls */,
    "system_time" /* 12 Date & Time */,
    "system_update" /* 13 Update */,
    "system_reset" /* 14 Reset */,
    "sset_about" /* 15 About */,
};
_Static_assert(sizeof sysset_ids / sizeof *sysset_ids == sizeof sysset_order,
               "a role per sysset_order id");
static const struct {
    unsigned char after;
    const char *role;
} sysset_extras[] = {
    { 0, "system_scrotate" },
    { 0, "sset_theme" },
    { 14, "system_formatcard" },
    { 14, SYSSET_OTHER },
    { 8, "sset_keylock" /* Buttons lock, Controls': hidden */ },
    { 8, "sset_doublewake" },
    { 8, "sset_tswake" } /* Double Tap to Turn On, Controls': hidden */,
};
#define SYSSET_EXTRAS (sizeof sysset_extras / sizeof *sysset_extras)
#define SYSSET_ROLES (sizeof sysset_ids / sizeof *sysset_ids + SYSSET_EXTRAS)
/* The roles in order: sysset_order's ids, each followed by its extras. */
static unsigned sysset_roles(const char **roles) {
    unsigned n = 0;
    for (unsigned k = 0; k < sizeof sysset_order; ++k) {
        unsigned id = sysset_order[k];
        if (sysset_ids[id]) roles[n++] = sysset_ids[id];
        for (unsigned e = 0; e < SYSSET_EXTRAS; ++e)
            if (sysset_extras[e].after == id) roles[n++] = sysset_extras[e].role;
    }
    return n;
}
static unsigned sysset_role(void *row, const char *const *roles, unsigned n) {
    unsigned other = 0;
    for (unsigned k = 0; k < n; ++k) {
        const char *role = roles[k];
        if (role == SYSSET_OTHER)
            other = k;
        else if (draws_image(row, role, 0))
            return k;
    }
    return other;
}
/* Restacks the rows once, each role in its place, rows of one role in V2.3's order. */
static void sysset_ipod_order(void *view) {
    void *rows[32];
    unsigned char role[32];
    const char *roles[SYSSET_ROLES];
    unsigned n = view ? widget_count_children(view) : 0, roles_n = sysset_roles(roles);
    if (n > sizeof rows / sizeof *rows) return;
    for (unsigned i = 0; i < n; ++i) {
        rows[i] = widget_get_child(view, i);
        role[i] = (unsigned char)sysset_role(rows[i], roles, roles_n); /* < roles_n */
    }
    unsigned at = 0;
    for (unsigned k = 0; k < roles_n; ++k)
        for (unsigned i = 0; i < n; ++i)
            if (role[i] == k) widget_restack(rows[i], at++);
}
/* System settings in the iPod's order. Upstream 1.6.4 moved In-Vehicle Mode and Boot to onto Power
 * (m1plus_nav_power.c), and Buttons lock onto Controls, a row here opening Display's Controls page
 * (m1plus_nav_display.c), where Double Tap to Turn On is too. Appearance's row opens Display's
 * Appearance page (2.0.7). */
int ringnav_systemset(void *win, void *ctx) {
    /* V2.3's rows whose roles are other pages' rows now, and Language, as the Q2's (1.8.4): Q2
     * Pod's pages and labels are English only, so V2.3's other languages read half-blank; hidden
     * until they are translated (docs/internals.md, English). */
    static const char *const hidden[] = { "system_language", "sset_carmode", "sset_keylock",
                                          "sset_doublewake", "sset_tswake" };
    int result = stock_systemset_trampoline(win, ctx);
    void *view = win ? widget_lookup(win, VIEW_SYSSET, 1) : (void *)0;
    if (!view) return result;
    display_link(view, ICON_DISPLAY, DISPLAY_APPEARANCE);
    display_link(view, ICON_FOLDERJUMP, DISPLAY_CONTROLS);
    sysset_ipod_order(view);
    for (unsigned i = 0, n = widget_count_children(view); i < n; ++i)
        for (unsigned k = 0; k < sizeof hidden / sizeof *hidden; ++k)
            if (draws_image(widget_get_child(view, i), hidden[k], 0))
                widget_set_visible(widget_get_child(view, i), 0, 0);
    return result;
}
/* Backup & Reset (reset_page): Export Settings and Import Settings (settings_backup.c) above V2.3's
 * two rows, which its page binds by name, so their place is free. No Run Setup Again: Setup is
 * unported. */
int ringnav_reset(widget_t *win, void *ctx) {
    int result = stock_reset_trampoline(win, ctx);
    widget_t *view = win ? widget_lookup(win, "reset_scrollview", 1) : (void *)0;
    if (view && widget_count_children(view) == 2) {
        widget_set_text_utf8(list_row(view, 0, settings_transfer, 0), tr("Export Settings"));
        widget_set_text_utf8(list_row(view, 0, settings_transfer, (void *)1),
                             tr("Import Settings"));
        widget_restack(widget_get_child(view, 2), 0);
        widget_restack(widget_get_child(view, 3), 1);
    }
    return result;
}
#endif
