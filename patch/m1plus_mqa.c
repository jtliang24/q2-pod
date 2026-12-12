/* M1 Plus: MQA's row in Playback settings and its mode on every player connection. Upstream dropped
 * both at 1.8.1, as stock Q2 V1.36's hciplayer has no MQA decoder; V2.1's still has one, so the M1
 * keeps 1.7.6's crossfade.c code here (docs/m1plus-sync.md: the M1's old behaviour stays in an M1
 * file). m1plus_nav_audioset.c builds the row; CALL_SITES['m1plus'] MQA_ACCEPT reaches mqa_accept
 * from mclWaitAccept.
 *
 * MQA (Q2POD MQA, read once, default off). hciplayer's start-of-track probe decodes about 2 s of a
 * FLAC or PCM track before it plays (docs/internals.md#mqa-detection), long enough to break a
 * gapless change. Off sends stock's {mcl-mqadecodemode\2}, which skips the probe, so MQA plays
 * undecoded; On sends 0, hciplayer's default. Send on accept before stock publishes the socket: its
 * first connection does not request player_initconfig. A toggle applies at the next audio init. */
#include "offsets.inc"
#include "peq.h"

static struct {
    int read, on;
    void *label;
} mqa __attribute__((section(".scratch")));

static int mqa_on(void) {
    if (!mqa.read) mqa.on = config_value("Q2POD", "MQA", 2, 0), mqa.read = 1;
    return mqa.on;
}
static void mqa_sync(int fd) {
    static const char on[] = "{mcl-mqadecodemode\\0}", off[] = "{mcl-mqadecodemode\\2}";
    if (fd > 0)
        send(fd, mqa_on() ? on : off, sizeof on - 1,
             0); /* -1: no player; stock never publishes 0 */
}
int mqa_accept(int fd, void *addr, unsigned *len) {
    int player = accept(fd, addr, len);
    mqa_sync(player);
    return player;
}
static void mqa_text(void) { list_toggle(mqa.label, "MQA", mqa_on()); }
void mqa_row(void *label) {
    mqa.label = label;
    mqa_text();
}
int mqa_click(void *ctx, event_t *event) {
    mqa.on = !mqa_on();
    write_int_config(mqa.on, "Q2POD", "MQA");
    mqa_sync(*(volatile int *)MCL_FD);
    mqa_text();
    return 0;
}
