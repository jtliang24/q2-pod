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
 * Lamp), Smart Awake and Night Shift (1.6.0, with Brightness's icon) after Screen Off, as upstream
 * 1.6.4's, then Appearance and Coverflow (ipod-ui 4.3), each opening stock's page again
 * (display_open) with its stock rows dropped and its own instead, as the Q2's do. Appearance holds
 * Theme, Light Mode, Accent, Home Screen (2.0.7's page: Layout, Shortcut, Pinned App, Show Folder
 * and Show Streaming), Battery (4.5), Now Playing, the sample rate, Reduce Motion and Show in
 * Library, Light Mode and Night Shift opening their pages (their Auto's From and Until,
 * crossfade.c), Theme opening the built-ins' page (1.6.7; Minimal and Modern, Classic is unported);
 * Coverflow Artist Albums, Playlist View, Coverflow Sort, Refresh Coverflow, Fast Navigation, Scan
 * Song Durations, Position Bar, Hide Duplicate Albums, Hide Duplicate Songs and Log Failed Artwork.
 * Controls is System's row (m1plus_nav_sysset.c), as upstream 1.6.4's, on the same page: the volume
 * knob's two rows in the wheel's place, Hold Return, Buttons Lock (V2.3's keylock_page) and Double
 * Tap to Turn On in Wake's place. No Corners (the glass is square), no Centred Now Playing row
 * here, no Wheel QS or Wheel Sensitivity (no wheel), no Single Press Scrub (Centre's wheel scrub),
 * no Key Tone or Click With Headphones (no buzzer), no Volume Guard (the touch wheel's). ponytail:
 * stock's page opened over itself; its own rows' state is never touched on a sub-page. */
int ringnav_display(void *win, void *ctx) {
    static const char *const cf_icons[] = { ICON_COVERMODE, ICON_COVERMODE, "system_update" };
    static const char *const hold_icon[] = { ICON_FOLDERJUMP }, *const knob_icons[] = {
        ICON_FOLDERJUMP, ICON_FOLDERJUMP
    };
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
        night_menu_row(list_row_into(view, ICON_DISPLAY, display_open, (void *)DISPLAY_NIGHT));
        display_link(view, ICON_DISPLAY, DISPLAY_APPEARANCE);
        display_link(view, ICON_COVERMODE, DISPLAY_COVERFLOW);
        /* Upstream's main_order: Smart Awake and Night Shift after Brightness and Screen Off,
         * before Lock screen (V2.3's Atmosphere Lamp after it) */
        if (widget_count_children(view) == 8) {
            widget_restack(widget_get_child(view, 4), 2);
            widget_restack(widget_get_child(view, 5), 3);
        }
        return result;
    }
    widget_destroy_children(view);
    settings_title(win, display_titles[sub]);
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
    if (sub == DISPLAY_SHORTCUT || sub == DISPLAY_PINNED) { /* shortcut_pick.c's rows (1.9.4),
                                                               opened on the chosen one, as the
                                                               Q2's */
        shortcut_rows(view, sub);
        theme_view = view;
        return result;
    }
    if (sub == DISPLAY_NIGHT) { /* Night Shift's slider page, then its Auto's two times' */
        night_row(list_row_into(view, ICON_DISPLAY, xfade_open, (void *)3));
        auto_row(list_row_into(view, ICON_DISPLAY, xfade_open, (void *)4), 0);
        auto_row(list_row_into(view, ICON_DISPLAY, xfade_open, (void *)5), 1);
        return result;
    }
    if (sub == DISPLAY_LIGHT) { /* Light Mode's switch and its Auto times */
        light_row = list_row(view, ICON_DISPLAY, setting_click, (void *)SETTING_LIGHT);
        widget_on(light_row, EVT_DESTROY, setting_gone, light_row);
        setting_text(SETTING_LIGHT);
        auto_row(list_row_into(view, ICON_DISPLAY, xfade_open, (void *)6), 2);
        auto_row(list_row_into(view, ICON_DISPLAY, xfade_open, (void *)7), 3);
        return result;
    }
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
        /* 1.9.1's three: Hide Duplicate Albums and Songs, then Log Failed Artwork, upstream's order
         * (their ids are Log first) */
        pod_rows(win, VIEW_DISPLAY, POD_CF_DUP_ALBUMS, 2, cf_icons);
        pod_rows(win, VIEW_DISPLAY, POD_CF_ART_LOG, 1, cf_icons);
        return result;
    }
    if (sub == DISPLAY_APPEARANCE) {
        static const char *const rate_icon[] = { ICON_DISPLAY };
        setting_row(view, SETTING_THEME);
        setting_row(view, SETTING_LIGHT);
        setting_row(view, SETTING_ACCENT);
        display_link(view, ICON_COVERMODE, DISPLAY_HOME);
        setting_row(view, SETTING_BATTERY);
        setting_row(view, SETTING_NPCENTRED);
        pod_rows(win, VIEW_DISPLAY, POD_SAMPLERATE, 1, rate_icon);
        pod_rows(win, VIEW_DISPLAY, POD_REDUCE_MOTION, 1, rate_icon);
        display_link(view, ICON_DISPLAY, DISPLAY_SHOW_LIBRARY);
        return result;
    }
    if (sub == DISPLAY_HOME) {
        /* Pinned App, Show Folder and Show Streaming are Home's rows (coverflow_home_layout
         * restacks them), hidden under Carousel, which has its own cards (home_visibility) */
        setting_row(view, SETTING_HOME);
        setting_row(view, SETTING_SHORTCUT);
        pinned_label = list_row(view, ICON_COVERMODE, display_open, (void *)DISPLAY_PINNED);
        widget_on(pinned_label, EVT_DESTROY, setting_gone, pinned_label);
        pinned_text();
        pod_row(view, POD_HIDE_FOLDER, ICON_DISPLAY);
        pod_row(view, POD_HIDE_STREAM, ICON_DISPLAY);
        home_visibility();
        return result;
    }
    if (sub == DISPLAY_SHOW_LIBRARY) { /* the Library's rows that can be hidden (hides[]) */
        for (unsigned i = 0; i < sizeof hides; ++i) pod_row(view, hides[i], ICON_DISPLAY);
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
