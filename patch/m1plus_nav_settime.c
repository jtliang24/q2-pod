/* M1 Plus: Knob: Navigation on Set Time Manually, and Time zone's row labels. patch/setting_edit.c
 * includes this before its setting editors. */
#if M1PLUS
/* Zone zone's label ("GMT-12 Baker Island") into timezone_listitem_layout's 128-byte buf, for its
 * strcpy from stock's 27-entry table (m1plus.py CALL_SITES TIMEZONES), as build.py's
 * patch_timezones relabels the Q2's; ringnav_timezone_row then shows the offset in effect now. */
char *m1_timezone_label(char *buf, int zone) {
    static const char *const labels[] = TIMEZONE_LABELS;
    const char *s = zone >= 0 && zone < (int)(sizeof labels / sizeof *labels) ? labels[zone] : "";
    unsigned n = 0;
    for (; s[n] && n < 127; ++n) buf[n] = s[n];
    buf[n] = 0;
    return buf;
}
/* V2.3's Set Time Manually, datetime_page, is V1.32's manualtime_page in another form: a slide of
 * the time (tselector_hour, tselector_min), then one of the date (year, month, day), and no OK.
 * Either slide's Return (btn_timereturn, btn_datereturn: 0x4a61cc) reads all five, sets the clock
 * and goes back. In Knob: Navigation the setting editors take it in the page's order: the knob
 * turns the outlined field, Centre moves to the next, onto the date's slide after the minute, and
 * on the day presses Return, as the own pages' Centre presses OK on their last field. Outside Knob:
 * Navigation the page stays V2.3's. */
#define SET_TIME_DATE 2 /* the first field on the date's slide */
static int set_time_page(void *top) {
    return top && !tk_strcmp(widget_get_prop_str(top, "name", ""), "datetime_page") &&
           ringnav_knob_nav();
}
/* Field f's selector, or the page's Return past the last (back_of: the first, the time slide's). */
static void *set_time_widget(void *top, int f) {
    static const char *const names[] = { "tselector_hour", "tselector_min", "tselector_year",
                                         "tselector_month", "tselector_day" };
    return f >= 0 && f < 5 ? widget_lookup(top, names[f], 1) : m1_back_of(top, 0);
}
/* f, or the first field of the slide showing (date: the slide view's value 1) when f is on the
 * other. */
static int set_time_field_on(int f, int date) {
    return date != (f >= SET_TIME_DATE) ? (date ? SET_TIME_DATE : 0) : f;
}
/* Power's page as the Sleep Timer (m1plus_nav_power.c): hour, minutes, then the switch's row in
 * OK's place, alone while the switch is off and the selectors hidden. */
int m1_sleep_page(widget_t *top) {
    return top && widget_get_prop_int(top, SLEEP_EDIT, 0) && ringnav_knob_nav();
}
static int sleep_off(widget_t *top) {
    widget_t *time = m1_sleep_page(top) ? widget_lookup(top, "view_selectors", 1) : (void *)0;
    return time && !widget_get_visible(time);
}
#else
#define m1_sleep_page(top) 0
#define sleep_off(top) 0
static int set_time_page(void *top) {
    (void)top;
    return 0;
}
#define SET_TIME_DATE 0
static void *set_time_widget(void *top, int f) {
    (void)top, (void)f;
    return (void *)0;
}
static int set_time_field_on(int f, int date) {
    (void)date;
    return f;
}
#endif
