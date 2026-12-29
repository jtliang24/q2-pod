/* Bluetooth's volume for each device: the level saved and loaded under the device that plays. */
#include "navigation.h"

/* Bluetooth keeps a level for each device, under Q2POD BTV and its address (headset_volume_key),
 * through output_volume.c's volume save (vsave) and output change (ringnav_output). btv.key is the
 * device whose level g_volume holds, "" before one is known. A device with no level of its own
 * yet, or not known yet, starts at the lower of PLAYSET BT_VOLUME (every device's one level until
 * 1.9.6, still saved while no device is known) and the wired level, so it is never louder than
 * either. Default Volume stays the boot's, wired, as before: a device connecting after the boot
 * takes its own level.
 *
 * ponytail: a key for every device ever connected, never removed (about 20 bytes of config.ini
 * each). Inferred from stock's callers: the device is in the link list by the
 * time stock moves the output to it (handleBluetoothLink, checkBluetoothStatus); if it isn't,
 * the lower level plays until bt_device_poll's next look, at most 500 ms.
 *
 * V2.3 keeps Bluetooth's level apart from the jacks' (g_btvolume, PLAYSET BTVOLUME), so on the M1
 * g_btvolume holds btv.key's level and BTVOLUME is the shared one. The wired level is g_volume as
 * it is, not as saved: Startup Volume and DLNA change it without a save. */
static struct {
    char key[16];
    unsigned at; /* bt_device_poll's last look */
    int capped;  /* playback level plus one when Max Volume cut the device's saved level */
} btv __attribute__((section(".scratch")));

const char *bt_volume_key(void) { return btv.key; }

void bt_volume_device(void) {
    headset_volume_key(btv.key);
    btv.capped = 0;
}

/* An output switch or a cast must not save the cap as the headset's own level. Actual volume
 * changes go straight to ringnav_write_config, even a turn back to the cap. */
void output_volume_save(void) {
    if (btv.capped == g_volume + 1 && mclGetOutputWay() == 1) return;
    write_int_config(g_volume, "PLAYSET", "VOLUME");
}

/* The saved level of output way (1: Bluetooth, btv.key's device), def if none, in Max Volume. */
int output_volume(int way, int def) {
    int wired = M1PLUS && way == 1 ? g_volume : volume_value("PLAYSET", "VOLUME", def), v = wired;
    if (way == 1) {
        int shared = M1PLUS ? volume_value("PLAYSET", "BTVOLUME", 50) /* V2.3's default */
                            : volume_value("PLAYSET", "BT_VOLUME", wired);
        v = btv.key[0] ? volume_value("Q2POD", btv.key, -1) : -1;
        btv.capped = v > g_maxvolume ? g_maxvolume + 1 : 0;
        if (v < 0) v = shared < wired ? shared : wired;
        if (M1PLUS && v > g_maxvolume) btv.capped = g_maxvolume + 1;
    }
    return v > g_maxvolume ? g_maxvolume : v;
}

#if M1PLUS
/* bt_volume_load's: a level the device hasn't been sent, for bt_device_poll. */
static int bt_unsent __attribute__((section(".scratch")));

/* The connected device's level into g_btvolume. A device's first level is saved as its own, or a
 * louder jack or BTVOLUME would raise it at a later connection; Max Volume's cap never is. */
void bt_volume_load(void) {
    bt_volume_device();
    g_btvolume = (unsigned char)output_volume(1, 0);
    if (btv.key[0] && !btv.capped && volume_value("Q2POD", btv.key, -1) < 0)
        write_int_config(g_btvolume, "PLAYSET", "BTVOLUME"); /* held under btv.key */
    bt_unsent = 0;
}

/* Another Bluetooth device, or the one that plays first known, with the output still Bluetooth: its
 * level, the last device's held save written first. ringnav_btvol looks before each level it
 * passes on, so the last device's never reaches the new one. */
void bt_device_check(void) {
    char key[16];
    if (mclGetOutputWay() != 1) return;
    headset_volume_key(key);
    if (!key[0] || !tk_strcmp(key, btv.key)) return;
    volume_save_flush();
    bt_volume_load();
    headset_volume_reset();
    bt_unsent = 1;
}

/* Every 500 ms while Bluetooth plays: a device that came with the output left as it was. */
void bt_device_poll(void) {
    unsigned now = time_now_ms();
    if (now - btv.at < 500 || mclGetOutputWay() != 1) return;
    btv.at = now;
    bt_device_check();
    if (!bt_unsent) return;
    bt_unsent = 0;
    device_set_volume(g_btvolume, 1);
}
#else
/* Another Bluetooth device, or the one that plays first known, with the output left as it was
 * (ringnav_output loads a level only as Bluetooth comes or goes): its own level, the last
 * device's held save written first. Every 500 ms while Bluetooth plays, not while a speaker casts
 * (airplay.c gives the level back at its end; the next look loads the device's if it changed). */
void bt_device_poll(void) {
    unsigned now = time_now_ms();
    if (now - btv.at < 500 || mclGetOutputWay() != 1 || airplay_on()) return;
    btv.at = now;
    char key[16];
    headset_volume_key(key);
    if (!key[0] || !tk_strcmp(key, btv.key)) return;
    volume_save_flush();
    memcpy(btv.key, key, sizeof key);
    g_volume = (unsigned char)output_volume(1, g_volume);
    headset_volume_reset();
    device_set_volume(g_volume, 1);
}
#endif
