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

/* The cover an app's song r asks V2.3's thread (parseplaycover_thd) for, and its type. Its line's
 * URL is 2's, the thread's download. With none, the thread passes an empty address over (0x4df77c),
 * the last song's cover still up, so a song on the card is asked for as a local queue's is
 * (0x4e067c: path, file name, 0), its own art or the placeholder a local song has, and a streamed
 * one by an address libcurl refuses to parse: nothing is fetched, and the thread ends with the
 * last cover's file removed, no cover (1) and its finish flag set. Not file:///, which libcurl
 * opens: the empty download has the finder take another picture in /tmp. */
int tidal_app_cover(const char **cover, const char **name, void *r) {
    const char *path = P(r, REC_PATH);
    if (*cover && **cover) return 2;
    if (!path || !*path) {
        *cover = "none://";
        return 2;
    }
    const char *slash = strrchr(path, '/');
    *cover = path;
    *name = slash ? slash + 1 : path;
    return 0;
}
