/* M1 Plus: ringnav's media keys, taken before V2.3's on_wm_keyup_fun, which ringnav hooks. patch/navigation.c includes this where it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
    /* V2.3 has no key-up filter: this hooks on_wm_keyup_fun itself, which plays, skips and wakes
     * as it runs and returns 0. So the keys taken below are taken before it, and its key lock
     * (screen off, locked, mode other than 1: 0x4cdce4) is kept. */
    int locked = !g_backlight_status && g_keylock_flag && g_keylock_mode != 1;
    if (key == KEY_PLAY && hold_released()) return STOP;
    if (!locked && (media_focused() || media_owner() != 1) &&
        (key == KEY_PLAY || key == KEY_FWD_BTN || key == KEY_BACK_BTN)) {
        media_key(side_key(key)); /* what a headset's Next and Previous give it */
        return STOP;
    }
    /* search_key (1.3.8) closes the library search's keyboard on Return, which the M1 doesn't
     * have: V2.3's search dialog closes by its back button. */
    (void)search_key;
    /* The source page owns scrub before stock sees Centre or the knob's power release. */
    widget_t *source_top = window_manager_get_top_window(window_manager());
    if (source_page(source_top) && usable() && !boot_guard) {
        unsigned source_button = key == KEY_POWER ? KEY_CENTER : key;
        if (knob_gate()) {
            if (key == KNOB_UP_KEY) source_button = KEY_NEXT;
            if (key == KNOB_DOWN_KEY) source_button = KEY_PREV;
        }
        if (source_key(source_top, source_button)) return STOP;
    }
    /* Knob: Navigation's press and turns on Now Playing, which scrub (m1plus_nav_np.c) */
    if (np_knob_key(window_manager_get_top_window(window_manager()), key, boot_guard)) return STOP;
    int result = stock_keyup_trampoline(ctx, event);
#endif
