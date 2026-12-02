/* M1 Plus: Knob: Navigation on Set Time Manually. patch/navigation.c includes this before its
 * setting editors. */
#if M1PLUS
/* V2.1's Set Time Manually, datetime_page, is V1.32's manualtime_page in another form: a slide of
 * the time (tselector_hour, tselector_min), then one of the date (year, month, day), and no OK.
 * Either slide's Return (btn_timereturn, btn_datereturn: 0x4a576c) reads all five, sets the clock
 * and goes back. In Knob: Navigation the setting editors take it in the page's order: the knob
 * turns the outlined field, Centre moves to the next, onto the date's slide after the minute, and
 * on the day presses Return, as the own pages' Centre presses OK on their last field. Outside Knob:
 * Navigation the page stays V2.1's. */
#define SET_TIME_DATE 2 /* the first field on the date's slide */
static int set_time_page(void *top) {
    return top && !tk_strcmp(widget_get_prop_str(top, "name", ""), "datetime_page") &&
           knob_nav_active();
}
/* Field f's selector, or the page's Return past the last (back_of: the first, the time slide's). */
static void *set_time_widget(void *top, int f) {
    static const char *const names[] = { "tselector_hour", "tselector_min", "tselector_year",
                                         "tselector_month", "tselector_day" };
    return f >= 0 && f < 5 ? widget_lookup(top, names[f], 1) : back_of(top, 0);
}
/* f, or the first field of the slide showing (date: the slide view's value 1) when f is on the
 * other. */
static int set_time_field_on(int f, int date) {
    return date != (f >= SET_TIME_DATE) ? (date ? SET_TIME_DATE : 0) : f;
}
#else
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
