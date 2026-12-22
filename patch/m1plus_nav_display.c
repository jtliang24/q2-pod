/* M1 Plus: Display settings and its sub-pages. patch/settings.c includes this before the Q2's
 * ringnav_display (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* Double Tap to Turn On, the Controls row in the Wake row's place: V2.3's System row for it
 * (syssetMenu 7) flips doublewake_flag and saves it as SYSSET DOUBLEWAKE (on_syssetback_onclick,
 * 0x4ae390), as this does, and into_standby hands it to the panel (config_doublewake_switch). Its
 * label is that row's, the name get_systemset_showinfo gives by a GPIO: Double Tap Wake, or Tap to
 * Wake (tools/m1plus.py M1_LABELS). */
#define SYSSET_DOUBLE_TAP 7
static void double_tap_text(widget_t *label) {
    char name[64];
    list_toggle(label, "", g_doublewake_flag != 0);
    if (get_systemset_showinfo(SYSSET_DOUBLE_TAP, name) >= 0) widget_set_tr_text(label, name);
}
static int double_tap_click(void *label, event_t *event) {
    g_doublewake_flag = !g_doublewake_flag;
    write_int_config(g_doublewake_flag, "SYSSET", "DOUBLEWAKE");
    double_tap_text(label);
    return 0;
}
/* systemset_display_page_init: V2.3's four rows (Brightness, Screen Off, Lock screen, Atmosphere
 * Lamp), Smart Awake and Night Shift (1.6.0, with Brightness's icon) after Screen Off, as
 * upstream 1.6.4's, then Appearance and Coverflow (ipod-ui 4.3), each opening stock's page again
 * (display_open) with its stock rows dropped and its own instead, as the Q2's do. Appearance holds
 * Theme, Light Mode, Accent, Home, Shortcut (4.5, after Home as in the themes' options) and Battery
 * (4.5), Theme opening the built-ins' page (1.6.7; Minimal and Modern, Classic is unported);
 * Coverflow Artist Albums, Playlist View, Coverflow Sort, Refresh Coverflow, Fast Navigation, Scan
 * Song Durations and Position Bar. Controls is System's row (m1plus_nav_sysset.c), as
 * upstream 1.6.4's, on the same page: the volume knob's two rows in the wheel's place, Hold Return,
 * Buttons Lock (V2.3's keylock_page) and Double Tap to Turn On in Wake's place. No Corners (the
 * glass is square), no Centred Now Playing row here, no Wheel QS or Wheel Sensitivity (no wheel),
 * no Single Press Scrub (Centre's wheel scrub), no Key Tone or Click With Headphones (no buzzer),
 * no Volume Guard (the touch wheel's). ponytail: stock's page opened over itself; its own rows'
 * state is never touched on a sub-page. */
int ringnav_display(void *win, void *ctx) {
    static const char *const titles[] = { 0,       "Appearance", "Cover Flow", "Controls",
                                          "Theme", "Hide",       "Shortcut" },
                             *const sub_icons[] = { 0, ICON_DISPLAY, ICON_COVERMODE };
    static const char *const cf_icons[] = { ICON_COVERMODE, ICON_COVERMODE, "system_update" };
    static const char *const hold_icon[] = { ICON_FOLDERJUMP }, *const knob_icons[] = {
        ICON_FOLDERJUMP, ICON_FOLDERJUMP
    };
    /* Click With Headphones (9): Key Tone, no buzzer */
    static const unsigned char appearance[] = { 3, 6, 0, 1, 4, 2, 8 };
    int sub = display_sub, result = stock_display_trampoline(win, ctx);
    void *view = win ? widget_lookup(win, VIEW_DISPLAY, 1) : (void *)0;
    if (!view) return result;
    if (!sub) {
        /* V2.3's four rows (display_listitem_layout: a label at 12,20 and the arrow, no icon) get
         * one at 12,10 and their label at 60, as list_row_core lays a row out, before
         * ipod_list_layout maps them. The label rests on its start (only_focus: stock's own pass
         * parked "Atmosphere Lamp Settings" on its end); the selected row's marquee (marq_moved)
         * scrolls it. */
        static const char *const stock_icons[] = DISPLAY_STOCK_ICONS;
        _Static_assert(sizeof stock_icons / sizeof *stock_icons == 4, "Display's four V2.3 rows");
        for (unsigned i = 0; i < 4 && i < widget_count_children(view); ++i) {
            void *row = widget_get_child(view, i), *label = row_scroller(row, 0);
            if (!label || I(label, W_X) != 12) continue;
            image_base_set_image(image_create(row, 12, 10, 40, 40), stock_icons[i]);
            widget_move_resize(label, 60, I(label, W_Y), 220, I(label, W_H));
            hscroll_label_set_only_focus(label, 1);
            hscroll_label_set_xoffset(label, 0);
        }
        setting_row(view, 7); /* Smart Awake */
        night_row(list_row_into(view, ICON_DISPLAY, xfade_open,
                                (void *)3)); /* crossfade.c's page, Night Shift's */
        for (int i = DISPLAY_APPEARANCE; i <= DISPLAY_COVERFLOW; ++i)
            widget_set_text_utf8(list_row_into(view, sub_icons[i], display_open, (void *)(long)i),
                                 titles[i]);
        /* Upstream's main_order: Smart Awake and Night Shift after Brightness and Screen Off,
         * before Lock screen (V2.3's Atmosphere Lamp after it) */
        if (widget_count_children(view) == 8) {
            widget_restack(widget_get_child(view, 4), 2);
            widget_restack(widget_get_child(view, 5), 3);
        }
        return result;
    }
    widget_destroy_children(view);
    void *nav = widget_lookup(win, "view_navbar", 1), *title = nav ? widget_get_child(nav, 0) : 0;
    if (title) widget_set_text_utf8(title, titles[sub]);
    if (sub == DISPLAY_THEMES) { /* the Theme row's page (setting_row, 1.6.7): the M1's built-ins,
                                    as the Q2's */
        accent();
        for (int t = 0; t < THEME_N; ++t)
            widget_set_text_utf8(list_row(view, t == st.theme ? CHOICE_CHECK : "unselect",
                                          theme_pick, (void *)(long)t),
                                 themes[t].name);
        theme_view = view;
        return result;
    }
    if (sub == DISPLAY_SHORTCUT) { /* shortcut_pick.c's rows (1.9.4), opened on the chosen one, as
                                      the Q2's */
        shortcut_rows(view, 0); /* the Shortcut; the Pinned app row is unported */
        theme_view = view;
        return result;
    }
    /* Only this page's rows keep a label (the Theme page keeps Appearance's, open under it), and
     * Smart Awake's on Display's own page: a theme pick (theme_select) relabels the theme's
     * options, and a closed page's label is a freed widget */
    for (unsigned i = 0; i < sizeof st.setting_label / sizeof *st.setting_label; ++i)
        if (i != 7) st.setting_label[i] = (void *)0;
    if (sub == DISPLAY_COVERFLOW) {
        pod_rows(win, VIEW_DISPLAY, POD_ARTIST_CF, 1, cf_icons);
        /* Playlist View (1.8.0): List or Cover Flow; Cover Flow opens the playlists as covers over
         * V2.3's Playlists page (playlists.c ringnav_playlist), their art playlist_art.c's */
        pod_rows(win, VIEW_DISPLAY, POD_PL_CF, 1, cf_icons);
        pod_rows(win, VIEW_DISPLAY, POD_CF_SORT, 2, cf_icons + 1);
        /* Fast Navigation (1.8.0): a switch; on, Year sorts go by years (lettered), the knob's fast
         * steps a year at a time as they go a letter at a time by album or artist (home_step's
         * coverflow_jump) */
        pod_rows(win, VIEW_DISPLAY, POD_BIG_LIB, 1, cf_icons);
        /* Scan Song Durations (1.8.1): a switch; on, coverflow_scan_all's end has durations.c
         * measure the library */
        pod_rows(win, VIEW_DISPLAY, POD_SCAN_DURATIONS, 1, cf_icons);
        /* Position Bar (1.8.4): a switch; on, coverflow_position.c's strip under the captions shows
         * while browsing */
        pod_rows(win, VIEW_DISPLAY, POD_CF_POSITION, 1, cf_icons);
        return result;
    }
    if (sub == DISPLAY_APPEARANCE) { /* then Hide last, its own page (1.9.4), as the Q2's */
        static const char *const rate_icon[] = { ICON_DISPLAY };
        for (unsigned k = 0; k < sizeof appearance; ++k) setting_row(view, appearance[k]);
        pod_rows(win, VIEW_DISPLAY, POD_SAMPLERATE, 1, rate_icon);
        widget_set_text_utf8(list_row_into(view, ICON_DISPLAY, display_open, (void *)DISPLAY_HIDE),
                             "Hide");
        return result;
    }
    if (sub == DISPLAY_HIDE) {
        /* Hide Streaming and Hide Folder, Home's rows (1.8.4: coverflow_home_layout restacks them),
         * then the Library's Apps, Games and App Store rows (1.8.9). */
        static const char *const hide_icon[] = { ICON_DISPLAY, ICON_DISPLAY };
        pod_rows(win, VIEW_DISPLAY, POD_HIDE_STREAM, 2, hide_icon);
        pod_rows(win, VIEW_DISPLAY, POD_HIDE_APPS, 2, hide_icon);
        pod_rows(win, VIEW_DISPLAY, POD_HIDE_STORE, 1, hide_icon);
        return result;
    }
    /* Controls: the volume knob's role (read by knob_nav_active) and Navigation's direction, Hold
     * Return (Previous's hold and the chevron's, ipod-ui 4.4), Buttons Lock, then Double Tap to
     * Turn On */
    pod_rows(win, VIEW_DISPLAY, POD_KNOB, 2, knob_icons);
    pod_rows(win, VIEW_DISPLAY, POD_HOLD_HOME, 1, hold_icon);
    widget_set_tr_text(list_row_into(view, ICON_KEYLOCK, to_page, (void *)"systemset/keylock_page"),
                       "system_keylock");
    char icon[64]; /* its System row's icon, as its label */
    widget_t *tap = list_row(
        view, get_systemset_showinfo(SYSSET_DOUBLE_TAP, icon) >= 0 ? icon : ICON_KEYLOCK, 0, 0);
    widget_on(P(tap, W_PARENT), EVT_CLICK, double_tap_click, tap);
    double_tap_text(tap);
    return result;
}
#endif
