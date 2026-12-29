/* M1 Plus: Bluetooth's own volume level, which V2.3 keeps apart. patch/navigation.c includes this
 * where it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
#define BT_VOLUME_KEY "BTVOLUME" /* its level is g_btvolume, navigation.h's BT_VOLUME */
/* On Bluetooth its own level, whether or not Control Device Volume is on: never the jacks'. */
int headset_gain(void) {
    if (mclGetOutputWay() != 1) return g_volume;
    return bt_audio_ready() && btvol.ready && BT_VOLUME ? 100 : BT_VOLUME;
}
#endif
