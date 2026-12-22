/* M1 Plus: navigation.c's V2.3 stand-ins for V1.32 routines and the M1's own globals, once in the
 * payload (navigation.c includes this after its headers; m1plus_nav.h declares what the other files
 * call). */
#if M1PLUS
/* V1.32 routines V2.3 has no twin of that the iPod code the M1 now compiles reaches (M1PLUS_SHIMS
 * in tools/m1plus.py, listed by test/m1plus/ports.py); the Phase 4 item that ports each retires its
 * stand-in. */
int buzzeer_switch(int on) { return 0; } /* Key Tone: V2.3 has no buzzer command (progress 15) */
/* Headphones Required (1.8.1): V2.3 has no such setting; playback is never forbidden */
int check_forbid_play_no_headset(int notify) { return 0; }
/* A playlist's songs in V1.36's Time added order: V2.3's getMusicByPlayList has only that one
 * (playlists.c ple_query) */
int sort_playlist_addtime(int id) { return getMusicByPlayList(id); }
/* Album View's grid switch (1.8.4, library_lists.c album_view_toggle): V2.3's album_page has no
 * grid, so no click */
int album_covermode(void *page, event_t *event) { return 0; }
/* AWTK's widget_vtable_on_paint_self (1.8.4, font_weight.c), which V2.3's AWTK lacks: the widget's
 * own painter alone, no paint event. V2.3's vtables are flat, so its widget_on_paint_self
 * (0x671d78) calls this slot with no parent walk; it dispatches a paint event only where the slot
 * is empty, which this leaves out (RET_NOT_IMPL, as V1.36's). */
int widget_vtable_on_paint_self(widget_t *w, canvas_t *canvas) {
    const char *vt = w ? P(w, W_VT) : (const char *)0;
    int (*paint)(void *, void *) =
        vt ? *(int (*const *)(void *, void *))(vt + VT_ON_PAINT_SELF) : 0;
    return paint ? paint(w, canvas) : 3;
}
/* AWTK's tk_str_end_with, which V2.3's AWTK lacks */
int tk_str_end_with(const char *str, const char *part) {
    unsigned n = 0, m = 0;
    while (str[n]) ++n;
    while (part[m]) ++m;
    if (m > n) return 0;
    for (unsigned i = 0; i < m; ++i)
        if (str[n - m + i] != part[i]) return 0;
    return 1;
}
/* AWTK's unload by name, which V2.3's AWTK lacks (ipod-ui 4.5): V2.3's image_manager_lookup
 * (0x659a50) finds the cached bitmap by name and copies it, not owning its buffer, into a bitmap_t
 * (72 bytes); image_manager_unload_bitmap (0x65a204) removes every cached entry with that buffer,
 * which frees it. The copy is not used after. Home drops the player's cover file this way when the
 * next track writes the same name. */
int image_manager_unload_bitmap_by_name(image_manager_t *manager, const char *name) {
    unsigned bitmap[64]; /* bitmap_t */
    if (!manager || !name || image_manager_lookup(manager, name, bitmap))
        return 1; /* RET_FAIL; not cached */
    return image_manager_unload_bitmap(manager, bitmap);
}
/* The Q2 touch wheel's raw travel (playback.c, Q2 only): V2.3's knob posts keys, so these stay
 * zero. */
volatile int wheel_raw __attribute__((section(".scratch")));
volatile int wheel_travel __attribute__((section(".scratch")));
volatile int wheel_held __attribute__((section(".scratch")));
/* RETURN_RELEASE_LATCH (m1plus_offsets.inc): armed by Previous's hold (hold_previous), spent by its
 * release */
unsigned char m1_return_latch;
/* stb_truetype's (2.0.0, theme_fonts.c picked_face), static in V2.3's AWTK: a store theme's fonts
 * are never loaded on the M1 (the Theme Store is unported), so no face has a glyph of its own */
int stbtt_FindGlyphIndex(const void *info, int chr) { return 0; }
/* 2.0.0's Favourites repair after an update (playlist_repair.c, unported on the M1:
 * M1PLUS_UNPORTED_SOURCES) */
void favourites_scanned(void) {}
void favourites_poll(void) {}
/* 2.0.6's Hide Track Info row and its refresh on a link change (btmeta.c, unported on the M1:
 * M1PLUS_UNPORTED_SOURCES; V2.3 keeps stock Bluetooth metadata) */
void btmeta_link_changed(void) {}
void btmeta_row(widget_t *view) {}
#endif
