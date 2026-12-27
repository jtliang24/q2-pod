/* M1 Plus: a card app's URL queue (tidal.c) on V2.3's Tidal player, which fetches each song's URL
 * on a worker of its own (TIDAL_WORKER), and does after its start what the Q2's Now Playing tick
 * does. */
#include "peq.h"
#include "offsets.inc"
#include "stock.h"
#include "m1plus_tidal.h"

extern int stock_tidaltrack_trampoline(void *a, void *b, void *c, void *d);

#define FLAG(at) (*(volatile unsigned char *)(at))

/* The worker whose song is still wanted (its pthread_self), 0 for none. A cancelled worker is
 * detached and runs on to its next cancellation point, maybe past the start of the one after it, so
 * each of its writes (tidal_worker_*) is made under this lock and only while it is still the one
 * here. It can't have exited while it is, so ending it (tidal_fetch_end, stock's own in tidal_song)
 * never acts on a dead handle. Nothing under the lock is a cancellation point, sleeps or takes
 * another lock. */
static struct {
    unsigned lock[16]; /* a zeroed pthread mutex, as td.lock */
    unsigned long now;
} tidal_worker __attribute__((section(".scratch")));

static int wanted(void) { return tidal_worker.now == pthread_self(); } /* under tidal_worker.lock */

/* The Tidal or HiFi Music worker still fetching ends, as get_tidal_trackurl ends it before it
 * creates the next (0x513f90): cancelled, joined, its handle cleared, and onlinewait with it. It is
 * detached, so the join returns at once. Its start can't come after this: stock's (0x5d6d08) sleeps
 * and sends, both cancellation points. Never called under a lock (td.lock, au.lock, au.start).
 * on_wm_idle_status's stop with Wi-Fi gone ends it here too (TIDAL_OFFLINE): stock's kept the dead
 * handle, for the next start to cancel again. */
void tidal_fetch_end(void) {
    volatile unsigned long *id = (volatile unsigned long *)PLAYURL_ID;
    pthread_mutex_lock(tidal_worker.lock);
    if (*id) {
        pthread_cancel(*id);
        pthread_join(*id, 0);
        *id = 0;
    }
    tidal_worker.now = 0;
    if (FLAG(ONLINEWAIT)) FLAG(ONLINEWAIT) = 0;
    pthread_mutex_unlock(tidal_worker.lock);
}

/* A Tidal song is asked for: stock's get_tidal_trackurl, whose new worker is the one wanted once
 * stock has its handle. onlinewait, Now Playing's spinner, is raised here, not by the worker, which
 * may be cancelled before it has begun. Offline stock leaves things as they are, a worker still
 * fetching too. */
int tidal_song(void *a, void *b, void *c, void *d) {
    pthread_mutex_lock(tidal_worker.lock);
    int ret = stock_tidaltrack_trampoline(a, b, c, d);
    tidal_worker.now = *(volatile unsigned long *)PLAYURL_ID;
    if (tidal_worker.now) FLAG(ONLINEWAIT) = 1;
    pthread_mutex_unlock(tidal_worker.lock);
    return ret;
}

/* TIDAL_WORKER's own steps, each stock's while its song is still the one wanted and nothing once it
 * isn't (tools/m1plus.py TIDAL_WORKER_CALLS). Its favourites check, whose answer is Now Playing's
 * heart: */
int tidal_worker_heart(const char *reply, const char *kind, int id, void *text,
                       unsigned char *heart) {
    unsigned char on = 0;
    int ret = tidalCheckIsUserFavorites(reply, kind, id, text, &on);
    pthread_mutex_lock(tidal_worker.lock);
    if (wanted()) *heart = on;
    pthread_mutex_unlock(tidal_worker.lock);
    return ret;
}

/* The URL kept as its queue row's path, which goes with the queue: */
void tidal_worker_path(char *path, const char *url) {
    pthread_mutex_lock(tidal_worker.lock);
    if (wanted()) memcpy(path, url, strlen(url) + 1);
    pthread_mutex_unlock(tidal_worker.lock);
}

/* And its end, once its song has started: the queue may advance (tidal_playurl), a start that was
 * to stay paused pauses, and the worker is over. mclSetPause sends, so it is outside the lock, with
 * the worker still there to be cancelled. */
void tidal_worker_end(void) {
    pthread_mutex_lock(tidal_worker.lock);
    int on = wanted();
    if (on) tidal_playurl(1);
    pthread_mutex_unlock(tidal_worker.lock);
    if (on && savestartbt) savestartbt = 0, mclSetPause();
    pthread_mutex_lock(tidal_worker.lock);
    if (wanted()) {
        tidal_worker.now = 0;
        *(volatile unsigned long *)PLAYURL_ID = 0;
        FLAG(ONLINEWAIT) = 0;
    }
    pthread_mutex_unlock(tidal_worker.lock);
}

/* Whether this worker's song is still the one to play. td.lock may be held, never the other way
 * round. */
int tidal_wanted(void) {
    pthread_mutex_lock(tidal_worker.lock);
    int on = wanted();
    pthread_mutex_unlock(tidal_worker.lock);
    return on;
}

/* tidal_play's count of songs started (td.gen), which ends the copy of the one before: a late
 * worker's would end the newer song's. */
void tidal_next_song(volatile unsigned *gen) {
    pthread_mutex_lock(tidal_worker.lock);
    if (wanted()) ++*gen;
    pthread_mutex_unlock(tidal_worker.lock);
}

/* The song a request of TIDAL_WORKER's names (".../tracks/<id>/playbackinfopostpaywall?..."), in
 * out, or "" for none. The request is the worker's own text, so it names what the URL is of; its
 * queue row may be another song's by now, or freed. */
static void request_id(const char *request, char out[21]) {
    const char *at = strstr(request, "/tracks/");
    unsigned n = 0;
    for (at = at ? at + 8 : ""; n < 20 && at[n] >= '0' && at[n] <= '9'; ++n) out[n] = at[n];
    out[at[n] == '/' ? n : 0] = 0;
}

/* TIDAL_WORKER's answer, at its call of mcl_tidalStartPlayer (tools/m1plus.py TIDAL_START), made
 * with no URL ("") too: its song plays and is kept (tidal.c tidal_play). 1 once another has been
 * asked for: nothing starts, nor is kept, and the worker goes on past its ending. */
int tidal_answer(const char *url, const char *request, const char *reply) {
    char id[21];
    request_id(request, id);
    return !tidal_wanted() || tidal_play(url, *id ? id : 0, reply);
}

/* The call itself: the URL in $a0, the request and the reply's file name on the worker's stack. 1
 * goes on at the worker's epilogue (TIDAL_ALL_RET). */
__asm__(".globl tidal_worker_play\n.set push\n.set noreorder\ntidal_worker_play:\n"
        "addiu $a1, $sp, 0x1828\naddiu $sp, $sp, -24\nsw $ra, 20($sp)\n"
        "jal tidal_answer\naddiu $a2, $sp, 0x1a80\n"
        "lw $ra, 20($sp)\nbeqz $v0, 1f\naddiu $sp, $sp, 24\n"
        "li $ra, " STR(TIDAL_ALL_RET) "\n1: jr $ra\nnop\n.set pop\n");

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
