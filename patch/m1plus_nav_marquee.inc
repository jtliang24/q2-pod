/* M1 Plus: every hscroll_label's holds and pace, as the Q2's ringnav_hscroll_start (navigation.c).
 * V2.1's hscroll_label_start has no delay (V1.36's HSCROLL_DELAY): it starts the label's 16 ms
 * timer (0x609648) at once. A start that would run holds MARQUEE_HOLD_MS first, on a timer of its
 * own in the label's timer slot, so a second start, stock's stop and the label's destroy see a
 * running label and remove it; its end clears the slot and starts the label through stock's start.
 * The lull (ringnav_hscroll_lull) is the Q2's. */
#if M1PLUS
static int hscroll_held(const void *info) {
    void *w = P(info, TIMER_CTX);
    I(w, HSCROLL_TIMER) = 0;
    stock_hscroll_start_trampoline(w);
    return 7; /* RET_REMOVE */
}
int ringnav_hscroll_start(void *w) {
    unsigned speed = (unsigned)I(w, HSCROLL_SPEED);
    if (!speed || speed > HSCROLL_PACE) I(w, HSCROLL_SPEED) = HSCROLL_PACE;
    if (I(w, HSCROLL_TIMER)) return stock_hscroll_start_trampoline(w); /* running: stock's no-op */
    I(w, HSCROLL_TIMER) = widget_add_timer(w, hscroll_held, MARQUEE_HOLD_MS);
    return 0;
}
#endif
