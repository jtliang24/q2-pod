/* M1 Plus: the declarations navigation.h's files share of the M1's own routines
 * (docs/m1plus-roadmap.md U1c). navigation.h includes this after its headers; the V2.3 stand-ins
 * and the M1's globals are m1plus_nav_shims.c's. */
#if M1PLUS
extern int coverflow_centre(int x, int y); /* coverflow.c */
extern int coverflow_home_sets(void *top); /* coverflow.c: Home shows its Settings list */
/* Upstream 1.5.5's scheduling wrapper has no V2.3 call site yet (MAINSCHEDULING_CALL).
 * It remains inert until that port; V2.3 still runs its native scheduler. */
#define player_mainscheduling() 0
/* RETURN_RELEASE_LATCH (m1plus_offsets.inc): armed by Previous's hold (hold_previous), spent by its
 * release */
extern unsigned char m1_return_latch;
/* 1.7.3's split keeps these static in their files; the M1's calls from navigation.c reach them
 * through these */
int m1_ple_open(void *ctx, event_t *event); /* playlists.c ple_open: qm_run's playlist editor */
void m1_rate_close(
    int save); /* ratings.c rate_close: a tap outside the picker (m1plus_nav_touch.c) */
/* 1.8.7's split: Quick Settings' knob press (m1plus_quick_knob.c, in quick_settings.c, where
 * `quick` is static) */
int source_page(widget_t *top), source_empty(widget_t *top);
int source_open_current(void);
const char *station_app(void);     /* station.c */
int addon_slot_of(const char *id); /* addon.c */
int knob_gate(void); /* m1plus_nav_back.c: Knob: Navigation, where ringnav may navigate */
int quick_knob_key(unsigned key, int boot_guard); /* m1plus_nav_knob.inc's call */
void scan_dialog_open(widget_t *win);             /* m1plus_nav_scan.c */
int scan_end_key(const event_t *event, unsigned key);
int xfade_knob_key(unsigned key,
                   int boot_guard); /* crossfade.c: Crossfade's and Night Shift's page, the same */
void m1_qm_close(void); /* queue_menu.c qm_close: Previous and a tap outside close the menu */
void *m1_page_tracks(void *page); /* queue_menu.c page_tracks: the pages a touch hold acts on */
/* M1 Back and the input and editing units' calls into it. */
int chevron_input(void *e);
void screen_point(const void *e, int *x, int *y);
void bar_play_input(void *e), bar_key_target(void *e);
void *m1_back_of(void *w, int depth);
void dispatch_key(unsigned key);
void settings_row_border(void *row);
void settings_row_rests(void *row, int settings); /* row_layout.c ipod_list_layout */
int now_playing(void);
widget_t *row_scroller(widget_t *w, int depth);
int np_knob_key(void *top, unsigned key, int boot_guard);
int m1_np_dispatch(void *top, void *wm, unsigned key, int *result);
int m1_sleep_open(void *ctx, event_t *event); /* m1plus_nav_power.c: the Sleep Timer's page */
int m1_sleep_page(widget_t *top); /* m1plus_nav_settime.c: the setting editors take it */
#define SLEEP_ROW "_sleep_row"    /* Power's row, its label */
#define SLEEP_EDIT "_sleep_page"  /* the window's prop: Power's page is the Sleep Timer */
#define LP_TOUCH st.lp_touch      /* qm_hold runs for a touch hold (lp_fire) */
#endif
