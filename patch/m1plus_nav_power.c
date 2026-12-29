/* M1 Plus: Power, V2.3's Idle page by role (upstream 1.6.4's ringnav_powermanager).
 * patch/navigation.c includes this where the Q2's stands. */
#if M1PLUS
extern int stock_shutdown_row_trampoline(widget_t *, event_t *);

static int power_switch_off(int shutdown) {
    /* V2.3's Auto-shutdown uses a signed word, its Auto-standby a byte. */
    return shutdown ? *(volatile int *)&g_savepower_mode <= 0 : !g_standbyflag;
}

/* Stock's row callbacks receive the Power window as context. Ask before invoking
 * either callback, so its switch, settings and idle timers still change together. */
static int power_switch_allowed(widget_t *win, int shutdown) {
    if ((shutdown && !st.charge_limit) || !power_switch_off(shutdown)) return 1;
    widget_t *wm = window_manager();
    char ask[0x200];
    if (shutdown)
        tk_snprintf(ask, sizeof ask, "%s\n%s",
                    tr("Charge Limit is not enforced while the M1 Plus is off."),
                    tr("Enable Auto-shutdown?"));
    else
        tk_snprintf(ask, sizeof ask, "%s\n%s", tr("Standby may leave the M1 Plus unresponsive."),
                    tr("Use Auto-shutdown instead. Enable Standby?"));
    if (confirm_over(ask, tr("Accept"), 0) != 10) return 0;
    /* During the modal loop another input could have closed Power or enabled the switch. */
    for (unsigned i = widget_count_children(wm); i--;)
        if (widget_get_child(wm, i) == win) return power_switch_off(shutdown);
    return 0;
}

/* Auto-shutdown's times past V2.3's four (docs/internals.md#auto-shutdown-times): rows of ours that
 * V2.3's page marks by its own image name, standby_imgchoice<mode + 1>. */
#define POWER_STOCK_TIMES 4
#define POWER_TIME "shutdown_time"
static int power_time(void *mode, event_t *event) {
    shutdown_pick(window_manager_get_top_window(window_manager()), (int)(long)mode);
    reset_poweroptions_timer(0, 1, 0);
    return 0;
}
/* Under standby_listitem5, V2.3's last time, and above Auto-standby's note, which stays last. */
static void power_times(widget_t *win, widget_t *view) {
    unsigned at = widget_count_children(view) - 1;
    for (int mode = POWER_STOCK_TIMES + 1; mode <= SHUTDOWN_TIMES; ++mode) {
        char name[32];
        widget_t *label = list_row(view, 0, power_time, (void *)(long)mode),
                 *row = P(label, W_PARENT), *mark = image_create(row, 282, 17, 26, 26);
        widget_set_text_utf8(label, tr(shutdown_names[mode - 1]));
        tk_snprintf(name, sizeof name, "standby_imgchoice%d", mode + 1);
        widget_set_name(mark, name);
        image_base_set_image(mark, "unselect");
        widget_set_name(row, POWER_TIME);
        widget_restack(row, at++);
    }
    shutdown_pick(win, *(volatile int *)&g_savepower_mode); /* the saved time's mark */
}

/* Our times show with V2.3's own. Its hidden rows (Auto-shutdown's minutes, Auto-standby's note)
 * keep the places they last had, now under the rows added above them, and AWTK gives a tap to a
 * hidden widget too, the list's last child first: only the rows that show take one. */
static void power_taps(widget_t *win) {
    widget_t *view = widget_lookup(win, VIEW_POWER, 1);
    for (unsigned i = view ? widget_count_children(view) : 0; i--;) {
        widget_t *row = widget_get_child(view, i);
        if (!tk_strcmp(widget_get_prop_str(row, "name", ""), POWER_TIME))
            widget_set_visible(row, !power_switch_off(1), 0);
        widget_set_sensitive(row, widget_get_visible(row));
    }
}

int ringnav_m1_standby_row(widget_t *win, event_t *event) {
    if (!power_switch_allowed(win, 0)) return 0;
    int result = stock_standby_row_trampoline(win, event);
    power_taps(win);
    return result;
}

int ringnav_m1_shutdown_row(widget_t *win, event_t *event) {
    if (!power_switch_allowed(win, 1)) return 0;
    int result = stock_shutdown_row_trampoline(win, event);
    power_taps(win);
    return result;
}

/* The Sleep Timer, V2.3's Idle page opened over Power or Home in its other form: the init's ctx
 * says which, and V2.3's own ignores it. */
#define SLEEP_PAGE ((void *)1)
int m1_sleep_open(void *ctx, event_t *event) {
    navigator_to_with_context("systemset/powermanager_page", SLEEP_PAGE);
    return 0;
}
/* V2.3's Back (0x4a9c30, both slides') stores the two selectors as the time left whatever they
 * show, so leaving Power would end a timer set over it, and leaving the Sleep Timer in its last
 * minute (00:00) would too. This runs before it, and only goes back. */
static int power_back(void *ctx, event_t *event) {
    navigator_back();
    return STOP;
}
/* The Sleep Timer counts from the time showing as soon as it changes, by the knob or a finger,
 * where V2.3 waits for its Back: a dark screen, Now Playing or Home leave without one.
 * ponytail: V2.3's reload of the selectors as the page comes back to the front (0x4aa384) changes
 * them too, so the time left then loses its odd seconds. */
static int sleep_set(void *win, event_t *event) {
    widget_t *hour = widget_lookup(win, "tselector_hour", 1),
             *min = widget_lookup(win, "tselector_min", 1);
    if (!hour || !min || !g_sleepflag) return 0;
    int left = text_selector_get_value(hour) * 60 + text_selector_get_value(min);
    if (left != I(g_sleep_time, 0) / 60) I(g_sleep_time, 0) = left * 60;
    return 0;
}
/* The form's slide moves out of the slide view, which a finger would drag even with one slide, and
 * the other stays in it, hidden with the dots: V2.3's refresh still finds every widget by name. */
static void power_form(widget_t *win, int timer) {
    static const char *const names[] = { "btn_return0", "btn_return1", "tselector_hour",
                                         "tselector_min" };
    widget_t *w = widget_lookup(win, timer ? "view_sleep" : "view_standby", 1),
             *slides = widget_lookup(win, "slide_view", 1);
    if (w && slides) {
        widget_remove_child(slides, w);
        widget_add_child(P(slides, W_PARENT), w);
        widget_set_visible(slides, 0, 0);
    }
    if ((w = widget_lookup(win, "slide_indicator", 1))) widget_set_visible(w, 0, 0);
    for (unsigned i = 0; i < (timer ? 4 : 2); ++i)
        if ((w = widget_lookup(win, names[i], 1)))
            widget_on(w, i < 2 ? EVT_CLICK : EVT_VALUE_CHANGED, i < 2 ? power_back : sleep_set,
                      win);
    if (timer) prop(win, SLEEP_EDIT, 1);
}

/* V2.3's Idle page (powermanager_page), which System's row names Power (tools/m1plus.py M1_LABELS),
 * is two swipe pages: the sleep timer, then standby_scrollview's Auto-standby, Auto-shutdown, their
 * minutes and a note. Here each opens as a page of its own, without the other's slide or the dots:
 * Power is the list, and its first row opens the timer (m1_sleep_open), as the Q2's does.
 * Upstream's Power rows follow it: Standby Limit, Charge Limit,
 * Full Charge Once, USB DAC Charging (usb_charge.c's, the DAC_CHARGE that V2.3's DAC dialog
 * switches), Battery History, Smart Wi-Fi (smart_wifi.c), In-Vehicle Mode (V2.3's car_mode, its
 * System row hidden: m1plus_nav_sysset.c) and, with Rockbox on the card, Boot to; V2.3's rows
 * follow. V2.3's page finds its rows by name (widget_lookup), so their place is free. Its list
 * shows six rows, so Battery History is sixth, in view, not after In-Vehicle Mode as upstream has
 * it. No icons, as V2.3's rows. No Wake row (V2.3 has its own Double Tap, and the knob's press is
 * not Centre) and no Volume Guard (the touch wheel's). */
int ringnav_powermanager(widget_t *win, void *ctx) {
    static const char *const icons[] = { 0 };
    int result = stock_power_trampoline(win, ctx);
    widget_t *view = win ? widget_lookup(win, VIEW_POWER, 1) : (void *)0;
    if (!view) return result;
    power_form(win, ctx == SLEEP_PAGE);
    if (ctx == SLEEP_PAGE) return result;
    unsigned stock = widget_count_children(view);
    widget_set_name(list_row_into(view, 0, m1_sleep_open, 0), SLEEP_ROW);
    sleep_row(win);
    pod_rows(win, VIEW_POWER, POD_STANDBY, 1, icons);
    pod_rows(win, VIEW_POWER, POD_CHARGE, 1, icons); /* Low Power left in 1.6.7 */
    pod_rows(win, VIEW_POWER, POD_FULL_ONCE, 1, icons);
    usb_charge_row(win, view);
    widget_set_text_utf8(list_row_into(view, 0, battery_history, 0),
                         tr("Battery History")); /* battery.c's page */
    pod_rows(win, VIEW_POWER, POD_SMART_WIFI, 1, icons);
    pod_rows(win, VIEW_POWER, POD_CARMODE, 1, icons);
    boot_row(view);
    for (unsigned k = 0, n = widget_count_children(view); stock + k < n; ++k)
        widget_restack(widget_get_child(view, stock + k), k);
    power_times(win, view);
    power_taps(win);
    return result;
}
#endif
