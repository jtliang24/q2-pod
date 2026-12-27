/* M1 Plus: a card app's URL queue (tidal.c) on V2.3's Tidal player, which fetches each song's URL
 * on a worker of its own (TIDAL_WORKER), and does after its start what the Q2's Now Playing tick
 * does. */
#include "peq.h"
#include "offsets.inc"
#include "stock.h"
#include "m1plus_tidal.h"

#define FLAG(at) (*(volatile unsigned char *)(at))

/* The Tidal or HiFi Music worker still fetching ends, as get_tidal_trackurl ends it before it
 * creates the next (0x513f90): cancelled, joined, its handle cleared, and onlinewait, which a
 * cancelled worker leaves set, with it. It is detached, so the join returns at once. Its start
 * can't come after this: stock's (0x5d6d08) sleeps and sends, both cancellation points. Never
 * called under a lock (td.lock, au.lock, au.start). */
void tidal_fetch_end(void) {
    volatile unsigned long *worker = (volatile unsigned long *)PLAYURL_ID;
    if (*worker) {
        pthread_cancel(*worker);
        pthread_join(*worker, 0);
        *worker = 0;
    }
    if (FLAG(ONLINEWAIT)) FLAG(ONLINEWAIT) = 0;
}

/* get_id3info reads a song's tags and asks for its cover only when its path isn't the last one's
 * (0x4e0880). An app's songs have none (the URL, which can hold a token, stays in tidal.c), so the
 * last one's becomes no song's. */
static void song_unread(void) { FLAG(g_play_id3_info) = '?'; }

/* An app's song is asked for. One on the card has its start followed by on_wm_idle_status's
 * refresh (MCL_CHANGED), which mclAutoChange asks for in its local branch alone. */
void tidal_app_song(const char *path) {
    tidal_fetch_end();
    song_unread();
    if (path && *path) FLAG(MCL_CHANGED) = 1;
}

/* An app's URL is with the player: what the worker does then (0x51e25c), on the UI thread. The
 * queue may advance once the song ends (tidal_playurl), and on_wm_idle_status, by MCL_CHANGED,
 * reads the tags, tells Bluetooth and SyncLink, and refreshes Now Playing. woken: the app wasn't
 * running when the song was asked for, so a cover it serves is asked for again. */
void tidal_url_started(int woken) {
    if (woken) song_unread();
    tidal_playurl(1);
    FLAG(MCL_CHANGED) = 1;
}
