/* M1 Plus: a card app's URL queue (tidal.c) on V2.3's Tidal player, which fetches each song's URL
 * on a worker of its own (TIDAL_WORKER), and does after its start what the Q2's Now Playing tick
 * does. */
#include "peq.h"
#include "offsets.inc"
#include "stock.h"
#include "m1plus_tidal.h"

extern int stock_tidaltrack_trampoline(void *a, void *b, void *c, void *d);

#define FLAG(at) (*(volatile unsigned char *)(at))

/* The online queue's song plays from a file on the card: its copy in Tidal Downloads, or a card
 * app's card path. Set as each starts (m1plus_tidal.h stock_tidal_trampoline, tidal_app_song). */
volatile int tidal_from_card __attribute__((section(".scratch")));

/* Now Playing's play button (0x53ca54) asks the player how much of an online song is buffered, and
 * shows the loading picture in its place at 0 unless the song is paused. The player buffers no
 * file, so one from the card counts as whole. */
int tidal_cache_buffer(void) {
    return tidal_from_card && I(MCL_TYPE, 0) == 0xf1 ? 100 : mclGetCacheBuffer();
}

/* The image id whose picture the cover thread last asked for (parseplaycover_thd, 0x4dfc6c), which
 * goes with the type 7 it sets once the file is written. */
static char cover_id[64] __attribute__((section(".scratch")));
int tidal_cover_get(const char *id, int w, int h, const char *file) {
    tk_snprintf(cover_id, sizeof cover_id, "%s", id);
    return tidalDownloadImage(id, w, h, file);
}

/* The player's picture file of r, a song of a Tidal queue, for Home: file once the cover thread has
 * written r's, 0 until then; r's path is no key, as it is empty until the URL is there. -1 for any
 * other row, a card app's too. */
#define TIDAL_ALBUM "/tmp/album_tidal.jpg"
int tidal_home_cover(void *r, const char **file) {
    const char *id = r && I(MCL_TYPE, 0) == 0xf1 ? P(r, REC_TIDAL_ID) : 0, *cover;
    if (!id || tk_str_start_with(id, "app:")) return -1;
    cover = P(r, REC_COVER);
    int ready = g_playcover_type == 7 && cover && *cover && !strcmp(cover, cover_id) &&
                !access(TIDAL_ALBUM, 0);
    *file = ready ? "file://" TIDAL_ALBUM : 0;
    return ready ? 7 : 0;
}

/* The worker whose song is still wanted (its pthread_self), 0 for none. A cancelled worker is
 * detached and runs on to its next cancellation point, maybe past the start of the one after it, so
 * each of its writes (tidal_worker_*) is made under this lock and only while it is still the one
 * here. It can't have exited while it is, so ending it (tidal_fetch_end, stock's own in tidal_song)
 * never acts on a dead handle. Nothing under the lock is a cancellation point, sleeps or takes
 * another lock. */
static struct {
    unsigned lock[16]; /* a zeroed pthread mutex, as td.lock */
    unsigned long now;
    int all; /* now is Download All's ask (tidal_ask), whose song never plays */
} tidal_worker __attribute__((section(".scratch")));

/* Under tidal_worker.lock: whether this thread is that worker; it over; and any worker ended. */
static int wanted(void) { return tidal_worker.now == pthread_self(); }
static void worker_over(void) {
    tidal_worker.now = 0, tidal_worker.all = 0;
    *(volatile unsigned long *)PLAYURL_ID = 0;
    if (FLAG(ONLINEWAIT)) FLAG(ONLINEWAIT) = 0;
}
static void worker_end(void) {
    unsigned long id = *(volatile unsigned long *)PLAYURL_ID;
    if (id) pthread_cancel(id), pthread_join(id, 0);
    worker_over();
}

/* The Tidal or HiFi Music worker still fetching ends, as get_tidal_trackurl ends it before it
 * creates the next (0x513f90): cancelled, joined, its handle cleared, and onlinewait with it. It is
 * detached, so the join returns at once. Its start can't come after this: stock's (0x5d6d08) sleeps
 * and sends, both cancellation points. On the jacks it mutes them before that, and takes the start
 * seek, so tidal_play asks whether the song is wanted right before it. A cancel in the
 * few instructions between is left: the lock can't be held over a sleep, and the next song, whose
 * own start mutes and unmutes, is not playing yet. Never called under a lock (td.lock, au.lock,
 * au.start).
 * on_wm_idle_status's stop with Wi-Fi gone ends it here too (TIDAL_OFFLINE): stock's kept the dead
 * handle, for the next start to cancel again. */
void tidal_fetch_end(void) {
    pthread_mutex_lock(tidal_worker.lock);
    worker_end();
    pthread_mutex_unlock(tidal_worker.lock);
}

/* A Tidal song is asked for: stock's get_tidal_trackurl, whose new worker is the one wanted once
 * stock has its handle. onlinewait, Now Playing's spinner, is raised here, not by the worker, which
 * may be cancelled before it has begun. Offline stock leaves things as they are, a worker still
 * fetching too; Download All's is ended first, so that one is never taken for this song's.
 * savestartbt set by now is an earlier song's: stock's restart of a paused one (save_start_player)
 * sets it after the start, for a song on the card too, which never takes it. */
int tidal_song(void *a, void *b, void *c, void *d) {
    pthread_mutex_lock(tidal_worker.lock);
    if (tidal_worker.all) worker_end();
    savestartbt = 0;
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
    if (wanted() && !tidal_worker.all) *heart = on;
    pthread_mutex_unlock(tidal_worker.lock);
    return ret;
}

/* The URL kept as its queue row's path, which goes with the queue (Download All's has none): */
void tidal_worker_path(char *path, const char *url) {
    pthread_mutex_lock(tidal_worker.lock);
    if (wanted() && !tidal_worker.all) memcpy(path, url, strlen(url) + 1);
    pthread_mutex_unlock(tidal_worker.lock);
}

/* The worker over, unless another is the one wanted by now. */
static void worker_done(void) {
    pthread_mutex_lock(tidal_worker.lock);
    if (wanted()) worker_over();
    pthread_mutex_unlock(tidal_worker.lock);
}

/* And its end, once its song has started: the queue may advance (tidal_playurl), a start that was
 * to stay paused pauses, and the worker is over. The flag is taken under the lock, as the next
 * start sets it once its own worker is made (0x4e2ce8). mclSetPause sends, so it is outside the
 * lock, with the worker still there to be cancelled. */
void tidal_worker_end(void) {
    pthread_mutex_lock(tidal_worker.lock);
    int on = wanted(), pause = on && savestartbt;
    if (on) tidal_playurl(1);
    if (pause) savestartbt = 0;
    pthread_mutex_unlock(tidal_worker.lock);
    if (pause) mclSetPause();
    worker_done();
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

/* Download All's songs (tidal.c tidal_poll) are fetched by the same worker, one at a time and only
 * while none fetches a song to play. Whether this answer is to such an ask, and whether one is
 * out: */
int tidal_asked(void) {
    pthread_mutex_lock(tidal_worker.lock);
    int on = wanted() && tidal_worker.all;
    pthread_mutex_unlock(tidal_worker.lock);
    return on;
}
int tidal_asking(void) {
    pthread_mutex_lock(tidal_worker.lock);
    int on = tidal_worker.all && tidal_worker.now == *(volatile unsigned long *)PLAYURL_ID;
    pthread_mutex_unlock(tidal_worker.lock);
    return on;
}

/* Its thread: TIDAL_WORKER on a queue row of its own with the song's id alone, all the worker reads
 * (its path is tidal_worker_path's). On this stack, the row lasts as long as the worker, cancelled
 * or not, and no other ask shares it. */
static void *tidal_ask_thread(void *arg) {
    char id[48];
    unsigned row[0x58 / 4] = { 0 };
    tk_snprintf(id, sizeof id, "%s", (const char *)arg);
    free(arg);
    P(row, REC_TIDAL_ID) = id;
    return ((void *(*)(void *))TIDAL_WORKER)(row);
}

/* The song asked for: 1 when its worker runs, as playurl_id, so a song to play ends it. It can't
 * see itself unwanted before this lock goes. Under td.lock, on the UI thread. */
int tidal_ask(const char *id) {
    volatile unsigned long *worker = (volatile unsigned long *)PLAYURL_ID;
    unsigned long t = 0;
    char *arg = calloc(1, 48);
    if (!arg) return 0;
    tk_snprintf(arg, 48, "%s", id);
    pthread_mutex_lock(tidal_worker.lock);
    int ok = !*worker && !pthread_create(&t, 0, tidal_ask_thread, arg);
    if (ok) pthread_detach(t), *worker = tidal_worker.now = t, tidal_worker.all = 1;
    pthread_mutex_unlock(tidal_worker.lock);
    if (!ok) free(arg);
    return ok;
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
 * with no URL ("") too: its song plays and is kept (tidal.c tidal_play). 1 for Download All's song,
 * only kept, and once another has been asked for: nothing starts, nor is kept then. The worker goes
 * on past its ending, so it is over here. */
int tidal_answer(const char *url, const char *request, const char *reply) {
    char id[21];
    request_id(request, id);
    /* "" with no id read, never 0, which is HiFi Music's: its worker isn't one of these */
    int past = !tidal_wanted() || tidal_play(url, id, reply);
    if (past) worker_done();
    return past;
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
 * refresh (MCL_CHANGED), which mclAutoChange asks for in its local branch alone. savestartbt is an
 * earlier song's, as in tidal_song. */
void tidal_app_song(const char *path) {
    tidal_fetch_end();
    savestartbt = 0;
    song_unread();
    tidal_from_card = path && *path;
    if (tidal_from_card) FLAG(MCL_CHANGED) = 1;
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

/* The cover of a song Tidal Downloads has just copied, its row's image id, as a picture in
 * to: 1 when there is one. A row of V2.3's has no file, so it is fetched, as V2.3's cover
 * thread does, at 640 px and within its 6 seconds. thumb makes none of a server's error page. The
 * songs of one album that follow each other share the first's. Only the download thread calls it.
 * Only a FLAC takes one (tag). An id as long as V2.3's 64-byte copy of it, or none, has no picture.
 */
#define TIDAL_PICTURE "/tmp/.tidal_picture.jpg"
int tidal_cover_thumb(const char *id, const char *path, const char *to) {
    static char had[48];
    if (!*id || strlen(id) >= sizeof had || !tk_str_end_with(path, ".flac")) return 0;
    if (!strcmp(id, had) && !access(to, 0)) return 1;
    *had = 0;
    int pic = tidalDownloadImage(id, 640, 640, TIDAL_PICTURE) == 1 &&
              thumb(TIDAL_PICTURE, to, 640, 640);
    unlink(TIDAL_PICTURE);
    if (pic) tk_snprintf(had, sizeof had, "%s", id);
    return pic;
}
