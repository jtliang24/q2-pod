/* M1 Plus: the M1's calls into queue_menu.c's statics, from navigation.c's M1 files (m1plus_nav.h),
 * as 1.7.3's split gave playlists.c m1_ple_open. patch/queue_menu.c includes this after qm_close
 * (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
int lp_entry(menu_t *m); /* m1plus_nav_lp_entry.c, in navigation.c: a touch hold's row (qm_hold) */
void m1_qm_close(void) { qm_close(); } /* Previous and a tap outside close the menu */
void *m1_page_tracks(void *page) {
    return page_tracks(page);
} /* lp_page: the pages a touch hold acts on */
/* The Sort row: a playlist song's is its playlist's (playlist_sort_by_alphabet) */
static const char *qm_sort_text(int order) {
    if (qm.qm_kind != QM_SONG) return sort_text(order);
    return order ? tr("Sort: Alphabetical") : tr("Sort: Time added");
}
#else
#define qm_sort_text sort_text
#endif
