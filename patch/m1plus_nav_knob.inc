/* M1 Plus: ringnav's knob: in Knob: Navigation the turns move the list and Previous goes back. patch/navigation.c includes this where it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
    int boot_guard = g_power_longkey || g_ingore_bootkey_flag || *(volatile unsigned char *)BOOT_KEY_GUARD;
    if (scan_end_key(event, key)) return STOP; /* before the knob's own uses of its keys */
    if (knob_nav_active()) {
        /* Knob Up: List Up, the default, takes the volume-up turn toward the list's top */
        unsigned up = st.knob_reverse ? KEY_NEXT : KEY_PREV, down = st.knob_reverse ? KEY_PREV : KEY_NEXT;
        if (key == KNOB_UP_KEY) key = up, I(event, EVENT_KEY) = up;
        else if (key == KNOB_DOWN_KEY) key = down, I(event, EVENT_KEY) = down;
        else if (key == KEY_POWER && !boot_guard) key = KEY_CENTER, I(event, EVENT_KEY) = KEY_CENTER;
    }
    /* Quick Settings keeps the knob's volume; its press closes it (quick_knob_key) */
    if (quick_knob_key(key, boot_guard)) return STOP;
    /* Crossfade's and Night Shift's page keep it too, its press turning their switch; on an Auto
     * time's page the knob sets the time (xfade_knob_key) */
    if (xfade_knob_key(key, boot_guard)) return STOP;
    /* Previous is Back: the page's back button, pressed (Home has nothing to go back to: there
     * it stays Previous track, but for its Settings list's back), also on a slider page, where the knob keeps the volume
     * (knob_back_active). It is the button stock takes as Previous: V2.3 swaps the two on a
     * rotated screen (on_wm_keyup_fun, rotate_mode 1). knob_gate() already leaves a dark screen
     * and the key lock to stock. */
    /* Its hold opened Now Playing (hold_previous): the release is spent, wherever it lands. */
    if (key == (g_rotate_mode == 1 ? KEY_FWD_BTN : KEY_BACK_BTN) && m1_return_latch) {
        m1_return_latch = 0;
        return STOP;
    }
    if (key == (g_rotate_mode == 1 ? KEY_FWD_BTN : KEY_BACK_BTN)) {
        widget_t *top = front_page();
        int volume = vol_top() != 0;
        /* An empty card source page takes Previous as Back in either Knob mode, but under the
         * volume dialog only in Knob: Navigation. */
        if ((usable() && source_empty(top) && (!volume || knob_gate())) ||
            (knob_back_active(top) && (!home_menu(top) || coverflow_home_sets(top)))) {
            timer_add(volume ? volume_close : previous_back, 0, 0);
            return STOP;
        }
    }
#endif
