/* M1 Plus: ringnav_input's touches: the long-press, and q2video's back chevron. patch/input_gates.c includes the touch branch (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
    /* A dark hold of Previous or Next seeks (side_seek.c). V2.3's window manager has no key-down handler,
     * so its repeats stop here. Its release goes on, as V2.3's record of held keys needs it (0x6a8d0c),
     * and seeks here if nothing on the way did (scan_end_key, a window switch's filter). The latch keeps
     * Previous's from being Back if the screen came on under the hold. */
    if (type == EVT_KEY_DOWN && side_seek(key, 1)) return 0;
    if (type == EVT_KEY_UP && side_seek(key, 0)) {
        m1_return_latch = key == (g_rotate_mode == 1 ? KEY_FWD_BTN : KEY_BACK_BTN);
        int result = stock_input_trampoline(wm, e);
        m1_return_latch = 0;
        side_seek(key, 2); /* key as it came: V2.3's handlers swap the event's on a rotated screen */
        return result;
    }
    /* A window switch can filter the held Previous's release before on_wm_keyup_fun (ringnav). Keep the
     * latch armed through stock dispatch so ringnav can spend it, then clear it even if stock filtered it. */
    if (e && I(e, EVENT_TYPE) == EVT_KEY_UP && m1_return_latch &&
        I(e, EVENT_KEY) == (g_rotate_mode == 1 ? KEY_FWD_BTN : KEY_BACK_BTN)) {
        int result = stock_input_trampoline(wm, e);
        m1_return_latch = 0;
        return result;
    }
    if (touch_closes(e) || chevron_input(e)) {
        st.relight = 0;
        return 0;
    }
    bar_play_input(e);
    lp_input(e);
    {
        /* a finger the window manager gets (stale_heal), noted as the Q2 branch of ringnav_input does */
        if (type >= EVT_POINTER_FIRST && type <= EVT_POINTER_ABORT) {
            st.touch_at = st.last_input;
            st.touch_type = (int)type;
            st.touch_x = I(e, EVENT_X);
            st.touch_y = I(e, EVENT_Y);
            /* Restore the selection after a swipe. Arm before V2.3 dispatches the lift so a tap's
             * synchronous click can still hide the outline and stop the timer. */
            if (type == EVT_INPUT_POINTER_DOWN) st.relight = !st.touch_mode || st.untouch_timer;
            else if (type == EVT_POINTER_ABORT) st.relight = 0;
            else if (type == EVT_POINTER_UP && st.relight) {
                st.relight = 0;
                if (!st.lp_swallow) {
                    rearm(&st.untouch_timer, untouch, 0);
                    if (!st.untouch_timer) st.touch_mode = 0;
                }
            }
        }
        /* Buttons lock is the buttons': SyncLink's keys, which on_wm_idle_status posts, pass the lock test of
         * on_wm_keyup_fun (0x4cdce4) and ringnav's (#113), as the Q2 branch of ringnav_input does */
        int remote = (type == EVT_KEY_DOWN || type == EVT_KEY_UP) && remote_key(e);
        unsigned char lock = g_keylock_flag;
        if (remote) g_keylock_flag = 0;
        int result = stock_input_trampoline(wm, e);
        if (remote) g_keylock_flag = lock;
        /* no Quick Settings over a prompt (#303): as the Q2 branch of ringnav_input does */
        if (type == EVT_POINTER_FIRST) {
            void *front = window_manager_get_top_window(wm);
            if (front && !tk_strcmp(widget_get_prop_str(front, "name", ""), "confirminfo_dialog") &&
                I(g_pressdown_y, 0) < QS_PULL_Y)
                I(g_pressdown_y, 0) = QS_PULL_Y;
        }
        bar_key_target(e);
        if (e && I(e, EVENT_TYPE) == EVT_POINTER_UP) st.lp_swallow = 0; /* its click is past */
        return result;
    }
#endif
