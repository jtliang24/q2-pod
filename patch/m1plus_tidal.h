/* M1 Plus: tidal.c's names that V2.3's Tidal player has otherwise. tidal.c includes this after its
 * own values of them; the routines are in m1plus_tidal.c. V2.3 has no stream thread parked for a
 * song: get_tidal_trackurl creates TIDAL_WORKER for each, and tidalfurlstart and transposition,
 * which drive the Q2's thread, are zero stubs here. */
#ifndef Q2_M1PLUS_TIDAL_H
#define Q2_M1PLUS_TIDAL_H
#if M1PLUS
int tidal_play(const char *url, const char *id, const char *reply); /* tidal.c's */
void tidal_fetch_end(void);
int tidal_wanted(void);
int tidal_asking(void);
int tidal_ask(const char *id);
int tidal_asked(void);
void tidal_next_song(volatile unsigned *gen);
int tidal_song(void *a, void *b, void *c, void *d);
void tidal_app_song(const char *path);
void tidal_url_started(int woken);
int tidal_cover_thumb(const char *id, const char *path, const char *to);
int tidal_app_cover(const char **cover, const char **name, void *r);
extern volatile int tidal_from_card;

/* stock's, at tools/m1plus.py APP_URL_CALLS (checked against the demo's symbols) */
#undef mclSetPause
#undef tidal_playurl
#undef toolsFreeStSongInfo
#undef curl_stop_httpget
#undef player_set_coverinfo
#define mclSetPause ((int (*)(void))0x5d4fc8u)
#define tidal_playurl ((int (*)(int))0x5d40e4u)
#define toolsFreeStSongInfo ((void (*)(void *))0x5eaaa0u)
#define curl_stop_httpget ((int (*)(void))0x4e93d8u)
#define player_set_coverinfo ((int (*)(const char *, const char *, int))0x4df420u)
#define tidalCheckIsUserFavorites                                                                  \
    ((int (*)(const char *, const char *, int, void *, unsigned char *))0x51da34u)

#define tidalDownloadImage ((int (*)(const char *, int, int, const char *))0x518114u)
#define mclGetCacheBuffer ((int (*)(void))0x5d69a8u)

#undef STREAM_THREAD
#undef COVER_ROW
#undef asked_for
#undef heart_back
#undef asking
#undef ask_song
#undef next_song
#undef song_wanted
#undef fetch_end
#undef stock_song
#undef app_song
#undef url_started
#undef starts_land
#undef app_cover
#undef cover_first
#undef cover_last
#define STREAM_THREAD 0
#define COVER_ROW "$s0"
#define asked_for(id) tidal_asked()
#define heart_back() ((void)0) /* an ask's favourites check stores none (tidal_worker_heart) */
#define asking() tidal_asking()
#define ask_song(id) tidal_ask(id)
#define next_song() tidal_next_song(&td.gen)
#define song_wanted() tidal_wanted()
#define fetch_end() tidal_fetch_end()
#define stock_song(a, b, c, d) tidal_song(a, b, c, d)
#define app_song(path) tidal_app_song(path)
#define url_started(woken) tidal_url_started(woken)
#define cover_first(id) (0 && cover_thumb(id)) /* the row's cover is an image id, not a file */
#define cover_last(pic, id, path) ((void)(pic), tidal_cover_thumb(id, path, TIDAL_COVER))
#define app_cover(cover, name, r) tidal_app_cover(cover, name, r)
#define stock_tidal_trampoline(url) (tidal_from_card = *(url) == '/', stock_tidal_trampoline(url))
/* A queue loading waits for a URL already inside stock's start (100 to 300 ms), which would
 * otherwise land over the queue's first song; one still waiting drops itself (playback_loads). */
#define starts_land() (pthread_mutex_lock(au.start), pthread_mutex_unlock(au.start))
#endif
#endif
