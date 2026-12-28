/* The M1 Plus's values for every name of patch/offsets.inc, which includes this file for M1PLUS: V2.3
 * layout, ABI and asset names, each found in V2.3's own code or assets (docs/m1plus-roadmap.md ground
 * rules). An upstream name missing here fails the M1 compile, so a sync gives each new one a V2.3
 * value or compiles its feature out. Names V2.3 shares with V1.32 keep V1.32's comments. */

/* A name whose code can't run on M1, since the hook or call site that reaches it isn't ported
 * (M1PLUS_PORTS 'unported'): #define NAME M1_UNPORTED. test/m1plus/ports.py lists each. A name that
 * code the M1 runs uses gets its V2.3 value instead. */
#define M1_UNPORTED 0
/* The same for an address code reads through I() or P(): 0 there would be arithmetic on a null pointer,
 * a GNU extension -Werror refuses. Low memory is unmapped, so a read faults as one at 0 would. */
#define M1_UNPORTED_ADDR 4

#define UI_W 320
#define UI_H 480
#define BOTTOM 450
#define STATUS_H 30 /* the status bar: BOTTOM is UI_H - STATUS_H */
#define CORNER_R 0
#define STATUS_MARGIN 6 /* corner_x(7, 16) + STATUS_PAD of tools/ipod.py: the glass is square, the slack stays */
#define BAR_BACK_W 32 /* the status bar's back chevron: its image's width, STATUS_H tall (ipod-ui 4.2) */
/* Its tap (ipod-ui 4.3): twice the image's width, so a finger (or a case's lip) finds it, and in Minimal SET_TOP into
 * the page too, above a settings list's first row (Classic's sits flush under the bar); the image keeps its slim
 * look. */
#define BAR_BACK_HIT_W 64
/* The status bar's play state as a Play/Pause button: its tap's width, centred on the icon (m1plus_nav_back.c). */
#define BAR_PLAY_HIT_W 45
#define BAR_CORNER_R 0
#define I(p, o) (*(int *)((char *)(p) + (o)))
#define P(p, o) (*(void **)((char *)(p) + (o)))
#define FNV_SEED 2166136261u /* FNV-1a offset basis */
#define W_X 0x00
#define W_Y 0x04
#define W_W 0x08
#define W_H 0x0c
#define W_FOCUS 0x24            /* stock focused flag byte (tests) */
#define IM_WIDGET 0x04 /* input_method_t's editing target, V2.3's input_method_request @0x65a508 (V1.32's too) */
/* the default input method's open keyboard window, 0 once it closes: V2.3's close handler reads it
 * @0x69850c to close it (V1.32's 0x0c, @0x68bbec) */
#define IM_KEYBOARD 0x08
/* keyboard_t: an opt: key's letter is open to its next press, V2.3's keyboard_on_key arming its 800 ms timer
 * @0x603dc8 (V1.32's 0x104) */
#define KB_LETTER_TIMER 0xec
#define EDIT_MODEL 0xbc /* edit_t's text_edit_t, V2.3's edit_set_cursor @0x62e48c (V1.32's 0xc8) */
/* V2.3's widget_t has one field fewer before its parent: the block to the vtable is 4 lower (parent
 * window_close and widget_to_global, emitter widget_off_by_func, children layout
 * widget_set_children_layout, vtable widget_get_type 0x70); subclasses still start at 0x78. */
#define W_PARENT 0x44
#define W_KEY_TARGET 0x54 /* the child that takes keys: widget_on_keyup @0x675044, widget_on_pointer_down_children @0x675788 */
#define W_CHILDREN 0x58
#define W_EMITTER 0x5c
#define W_CHILDREN_LAYOUT 0x64
#define W_VT 0x70
#define VT_ON_PAINT_SELF 0x5c /* widget_vtable_t's on_paint_self, as V2.3's widget_on_paint_self (0x671d78) calls it */
/* children_layouter_t: V2.3's str_t params is 12 bytes (V1.32's 16), so its vtable is at 0xc
 * (children_layouter_default_create, 0x63f12c). The default layouter's rows and cols follow at 0x10
 * and 0x12, then its x, y and spacing bytes (its set_param, 0x63e2e4: x 0x14, y 0x15, s 0x16). */
#define CHILDREN_LAYOUT_VTABLE 0x0c
#define DEFAULT_LAYOUT_X_MARGIN 0x14
#define DEFAULT_LAYOUT_SPACING 0x16
#define EMIT_TYPE 0x08
#define EMIT_PENDING_REMOVE 0x14 /* emitter_remove_item sets it there; V2.3 keeps no other flag */
#define EMIT_NEXT 0x20
#define ROW_HEIGHT 0x78         /* table_client row height */
#define ROW_INDEX 0x78          /* table_row logical index (same slot) */
#define SLIDE_INDEX 0x78        /* slide_menu current index (same slot) */
#define TABLE_ROWS 0x7c         /* table_client logical row count */
#define SELECTOR_INDEX 0x7c     /* text_selector selected option (same slot) */
#define VIEW_CONTENT_H 0x7c     /* scroll_view content height (same slot) */
#define SCROLL_X 0x80           /* scroll_view horizontal offset */
#define TABLE_TOP 0x80          /* table_client viewport top (same slot) */
#define SCROLL_Y 0x84           /* scroll_view viewport top */
#define VIEW_HORIZONTAL 0x90    /* scroll_view xslidable */
#define VIEW_VERTICAL 0x91      /* scroll_view yslidable */
#define VIEW_SNAP 0x92          /* scroll_view snap_to_page */
#define TABLE_ANIMATOR 0xd0
#define VIEW_ANIMATOR 0xe8
#define EVENT_TYPE 0x00
#define EVENT_KEY 0x18
#define EVENT_TARGET 0x10
#define EVENT_TIME 0x08 /* low word of the uint64 time_now_ms stamp: V2.3's event_init (0x6f8e40) stores it at 8 */
#define EVENT_X 0x18           /* pointer_event_init @0x644498 */
#define EVENT_Y 0x1c
#define EVT_POINTER_FIRST 0xff /* the pointer events the wm dispatches: tslib_run's down 0xff (V2.3 0x63b834, as EVT_INPUT_POINTER_DOWN) */
#define EVT_POINTER_DOWN 0x100 /* wm registers on_wm_tsdown_before_fun for this type @0x525aa0 */
#define EVT_POINTER_MOVE_BEFORE 0x102 /* wm move-before forwards this type to the down hook @0x525a84 */
#define EVT_POINTER_UP_BEFORE 0x104
#define EVT_POINTER_UP 0x103
#define EVT_POINTER_ABORT 0x107
/* A press as the input thread queues it for window_manager_dispatch_input_event (tslib_run: 0xff
 * on the first sample with pressure, then 0x101 moves, 0x103 on release; V2.3 0x63b834); the wm
 * turns it into EVT_POINTER_DOWN for widgets. */
#define EVT_INPUT_POINTER_DOWN 0xff
#define EVT_INPUT_POINTER_MOVE 0x101
#define EVT_DESTROY 0x0c
/* The stock settings lists the payload adds rows to, and the icons its rows borrow (each in the
 * firmware's UI assets and images; tools/build.py checks them against the rootfs). V2.3 names its
 * lists <page>_scrollview, and its 40 px settings icons pset_ and sset_. */
#define VIEW_ABOUT "about_scrollview"
#define ABOUT_FW_LABEL "scrlabel1"            /* About's FW. Version row */
#define ABOUT_MAC_LABEL "scrlabel3"           /* About's Wi-Fi MAC row (test/m1plus/build.py) */
#define ROW_STYLE "list_item_style"            /* V2.3's settings row (list_row_core) */
#define ROW_LABEL_STYLE "srlabel_leftwhite21_style"
#define ROW_CHEVRON "right_arrow"
#define VIEW_SYSSET "sysset_scrollview"
#define VIEW_POWER "standby_scrollview" /* Idle (powermanager_page) */
#define VIEW_DISPLAY "display_scrollview"
#define VIEW_PLAYSET "playset_scrollview"
#define VIEW_BLUETOOTH "bluetooth_scrollview"
/* System Update (netupdate.c ringnav_fwupdate): fwupdate_page's list_items, listitem_sd and
 * listitem_online, are the buttons, each with its hscroll_label first. The init's visit (0x4a7680)
 * binds each one's click by name, the window its ctx: TF card update (fwupdate_tf, 0x4a7bc0) and
 * Shanling's server (FWUPDATE_ONLINE: check_otginfo, "Confirmed%s?", fwdownload_page), which comes off. */
#define VIEW_FWUPDATE "fwupdate_scrollview"
#define FWUPDATE_BUTTON(row) (row)
#define FWUPDATE_ONLINE 0x4a7840
#define FWUPDATE_TAKE(button, win) widget_off_by_func(button, EVT_CLICK, (void *)FWUPDATE_ONLINE, win)
/* Network Update (netupdate.c): V2.3's TF card update flashes the card's update.bin, the asset of
 * an M1 release (tools/release_m1.py). Its thread (0x471680) runs update_firmware, which unpacks it
 * beside itself (tar xvf /mnt/mmc/update.bin -C mnt/mmc), as the Q2's does; before that,
 * check_updatefw_exist (0x4d9474) refuses a card with under 0.1 GB (102.4 MB) free with update.bin
 * in place. So the room is the file plus the larger of its unpacking and 40 MB, which with
 * SH_RESERVE's 64 MB leaves stock its 0.1 GB whatever the file's size. */
#define NU_ASSET "update.bin"
#define NU_FILE "/mnt/mmc/update.bin"
#define NU_ROOM(size) ((size) + ((size) > (40u << 20) ? (unsigned long long)(size) : 40ull << 20))
#define BT_ROW_H 64 /* its rows' height (the list builder's list_item_create) */
#define ICON_CHARGE 0 /* USB DAC Charging on Power has no icon, as V2.3's standby rows (m1plus_nav_power.c) */
#define ICON_POWER "sset_powermanager"
#define BOOT_ICON 0 /* Boot to on Power has no icon, as V2.3's standby rows (m1plus_nav_power.c) */
#define STR_CARMODE "sset_carmode" /* In-Vehicle Mode's label: V2.3's System row's string */
#define ICON_KEYLOCK "sset_keylock"
#define ICON_DISPLAY "sset_display"
/* Display's four V2.3 rows (systemset_display_page_init builds them with no icon), in its order: Brightness, Screen
 * Off, Lock screen, Atmosphere Lamp Settings; all V2.3's own (settings_icons) */
#define DISPLAY_STOCK_ICONS { ICON_DISPLAY, "sset_lighttime", "sset_screenlock", "sset_atmosphereled" }
#define ICON_COVERMODE "pset_covermode"
#define ICON_KEYTONE ICON_DISPLAY /* Click With Headphones is Q2 only (no buzzer): no row on M1 */
#define ICON_FOLDERJUMP "pset_jumpfolder"
#define ICON_MEMPLAY "pset_memplay" /* Resume Songs' row */
#define ICON_BALANCE "pset_balance" /* Mono Audio's row */
#define ICON_GAPLESS "pset_gapless"
#define ICON_DSDOUTPUT "pset_dsdoutput" /* MQA's row */
/* The payload's own widgets' styles: V1.32's, or V2.3's nearest of the same widget type, colour,
 * size and alignment (V2.3 has no centred 18 px label, no right-aligned 20 px scrolling label: their
 * nearest are 20 px and 16 px). */
#define STYLE_LISTITEM_BLACK "list_item_black_style"
#define STYLE_BTN_LISTITEM "btn_listmore_style"
#define STYLE_LABEL_WHITE18C "label_centerwhite20_style"
#define STYLE_LABEL_WHITE20C "label_centerwhite20_style"
#define STYLE_LABEL_WHITE20L "navbar_leftlabel_white"
/* Now Playing's genre scroller (genre_fill, 1.6.7) stands in for V2.3's label_genre, inline white 18 px centred: V2.3's theme
 * has no such named style, and its white centred scroll label is 20 px */
#define STYLE_SCRLABEL_WHITE16C "srlabel_msgwhite_style"
#define STYLE_SCRLABEL_WHITE20C "srlabel_msgwhite_style"
#define STYLE_SCRLABEL_WHITE20L "srlabel_leftwhite20_style"
#define STYLE_SCRLABEL_WHITE20R "srlabel_item_right_gray16_styl"
#define STYLE_SCRLABEL_WHITE24L "srlabel_leftwhite22_style"
/* USB Storage's OK to Disconnect (usb_poll) stands in for V2.3's scrlabel_info, inline white 22 px centred: V2.3's
 * theme has no such named style, and its white centred scroll label is 20 px */
#define STYLE_SCRLABEL_WHITE24C "srlabel_msgwhite_style"
/* V2.3's title-bar back button (btn_return in its pages' navigationbar_view). The payload's pages no longer copy it: the
 * status bar's chevron closes them (4.2). */
#define STYLE_NAVBAR_RETURN "navbar_btnreturn_style"
#define ICON_RETURN "return"
#define ICON_RETURN_DOWN "return_down"
#define M1_BACK_W 48 /* the width titles keep clear at a payload page's top left, where the button was: 4.4 and 4.5 relay them */
/* The iPod Home in portrait (ipod-ui 4.5, tools/m1plus_ipod.py home_page): HOME_ROW rows, the library's pitch; Split's
 * art across the top, UI_W x HOME_ART_H, the menu under it; Carousel's cards HOME_CARD square (190 px art, caption). */
#define HOME_ROW 64
#define HOME_ART_H 200
#define HOME_CARD 290
#define M1PLUS_CONTEXTS "m1plus_contexts.inc" /* V2.3's pages ringnav navigates, for patch/contexts.inc */
/* A CHOICE picker's checked option: V2.3 has no "select" image; its pickers set "selected", and
 * "unselect" otherwise, as V1.32 (timezone_listitem_layout, 0x4a2388 and 0x4a2420) */
#define CHOICE_CHECK "selected"
/* Time zone's first zone row: V2.3's page builder (0x4a2e84) makes Automatic, then the caption, then
 * timezone_listitem_layout(item, i) for zone i - 2 */
#define TZ_ROW 2
/* Scan Folders' row click (0x4ace28): a tap left of x 91 ticks its row, past it opens the folder (slti 0x5b,
 * 0x4aced8) */
#define TICK_COLUMN 91
/* V2.3's AWTK numbers its events differently from V1.32's from focus on: one lower to the key
 * events (one entry fewer before them), two higher from the window events. Each is V2.3's value in
 * the same stock function that uses V1.32's: widget_on_keydown (0x670908: 0x10f, 0x111, long
 * 0x110), widget_on_keyup (0x674f10: 0x114 before children), home_page_init's on_wm_keyup_fun
 * (0x113), widget_set_focused_internal (0x10d, 0x10e), and the pages' window and value bindings. */
#define EVT_KEY_DOWN 0x10f
#define EVT_KEY_DOWN_BEFORE 0x111
#define EVT_KEY_UP 0x113
#define EVT_KEY_UP_BEFORE 0x114
#define EVT_WINDOW_OPEN 0x12b /* window_base_on_event @0x67ae24 sets the opened stage */
#define EVT_WINDOW_BACKGROUND 0x12c
#define EVT_WINDOW_FOREGROUND 0x12d /* playset_playset_page_init binds its list's rebuild to it */
#define EVT_WINDOW_CLOSE 0x12e
#define PULL_SEARCH_PX 48       /* device tuning: release distance from the initial touch */
#define PULL_CLAIM_PX 8
#define QUICK_EDGE_PX 81        /* V2.3 on_wm_tsmove_fun opens the pull-down from y < 81 (0x4cdad0) */
#define EVT_CLICK 0x10c
#define EVT_FOCUS 0x10d
#define EVT_BLUR 0x10e
#define EVT_IM_ACTION 0x13c /* the keyboard's OK, input_method_dispatch_action @0x65ac0c (V1.32's 0x13a) */
#define EVT_SCROLL 0x14e /* stock scroll_view on_scroll @0x5f3c68; table setter emits this too */
#define EVT_SCROLL_END 0x14f /* stock lists queue their visible covers on this (album page registers @0x4a4e30) */
#define VIEW_ON_SCROLL 0x100 /* scroll_view callback installed by list_view, called by touch @0x5f3c84 */
#define CANVAS_X 0x00
#define CANVAS_Y 0x04
#define CANVAS_LCD 0x30
#define CANVAS_ALIGN_V 0x28
#define CANVAS_ALIGN_H 0x2c
#define FONT_GET_GLYPH 0x24 /* font_t's get_glyph: V2.3's font_get_glyph @0x654ab0 is V1.36's leaf, word for word */
#define LCD_FILL_COLOR 0xbc
#define LCD_STROKE_COLOR 0xc0
#define LCD_TEXT_COLOR 0xb8     /* lcd_set_text_color @0x64b6c4 */
/* Selection outline tuning. RADIUS > 2 or the stock rounded path squares off; tests read these.
 * The shade uses the same stock dark surface as the fill at an alpha that keeps the outline
 * above 3:1 on pure white art (0x99 is the floor); on dark rows it matches the stock background
 * exactly and disappears. The line is translucent white at OUTLINE_ALPHA, so it reads as a soft
 * grey on the dark theme instead of a hard white edge; lower OUTLINE_ALPHA or SHADE_ALPHA
 * together and the contrast margin over bright art erodes. */
#define RADIUS 9
#define FILL_RGB 0x2b2b2b
#define FILL_ALPHA 0x40
#define SHADE_ALPHA 0xb3
#define OUTLINE_RGB 0xffffff
#define OUTLINE_ALPHA 0xb3
/* iPod accents, in the order of the Accent setting (IPOD/ACCENT in config.ini; 0 is the default):
 * { selection top, bottom, light tone, red tone, highlight }, 0xRRGGBB. Equal stops keep
 * selection flat on the Q2 panel; retain the fine top highlight. White text holds
 * 4.5:1 on every top. The light tone, the top lightened 12% toward white (Graphite keeps #6E6E6E),
 * is the Now Playing progress fill (3:1 or more on TRACK_COLOR). The highlight is the bar's one-pixel
 * top edge: the light tone, except Graphite's restrained #555555 over its flat bar. The red tone is what stock red #FF1448 becomes (switches, ticks, red text and
 * buttons): Graphite's is silver, so a lit switch reads against the grey off state; the others
 * reuse the light tone, 3:1 or more under white.
 * Crimson keeps every stock color. */
#define ACCENTS { 0x424242, 0x424242, 0x6e6e6e, 0xd8d8d8, 0x555555 }, /* Graphite */ \
                { 0xe8123f, 0xe8123f, 0xeb2f56, 0xff1448, 0xeb2f56 }, /* Crimson */ \
                { 0x13838d, 0x13838d, 0x30929b, 0x30929b, 0x30929b }, /* Tidal */ \
                { 0x8c732c, 0x8c732c, 0x9a8446, 0x9a8446, 0x9a8446 }, /* Champagne */ \
                { 0x2a6ad8, 0x2a6ad8, 0x447cdd, 0x447cdd, 0x447cdd }, /* Cobalt, the iPod's blue */ \
                { 0xc45400, 0xc45400, 0xcb681e, 0xcb681e, 0xcb681e }, /* Tangerine, the orange Q2 */ \
                { 0x903868, 0x903868, 0x9d4f7a, 0x9d4f7a, 0x9d4f7a }, /* Plum, the purple Q2 */ \
                { 0x424242, 0x424242, 0x6e6e6e, 0xd8d8d8, 0x555555 }, /* Ivory: Graphite, MINIMAL_FILL fills */ \
                { 0x647f34, 0x647f34, 0x778e4c, 0x778e4c, 0x778e4c }, /* Green, the green Q2 (#119: the shell's sage, darkened for white text); after Ivory so saved values keep */ \
                { 0x2a6ad8, 0x2a6ad8, 0x447cdd, 0x447cdd, 0x447cdd }, /* Classic-Blue: Cobalt, Classic's own band fills */ \
                { 0xffbbdd, 0xffbbdd, 0xc96396, 0xffb6de, 0xffbbdd }, /* Pink, pale */ \
                { 0xc3281c, 0xc3281c, 0xca4237, 0xca4237, 0xca4237 }, /* Red */ \
                { 0x8f5958, 0x8f5958, 0x9c6c6c, 0x9c6c6c, 0x9c6c6c }, /* Burgundy */ \
                { 0x5e785b, 0x5e785b, 0x71886e, 0x71886e, 0x71886e }, /* Mountain-Green */ \
                { 0x424242, 0x424242, 0x6e6e6e, 0xd8d8d8, 0x555555 }  /* Custom: Graphite until set */
#define CUSTOM_ACCENT 14
#define CRIMSON 1
#define MINIMAL_ACCENT 7 /* Minimal theme only; its default */
/* The confirm pop-up's stock red discs (confirm_ok, confirm_cancel and their pressed images) take
 * this dark surface under every accent, Crimson included, through the same red-blend mapping: the
 * OK disc becomes CONFIRM_SURFACE, Cancel's lighter tint a mid grey, and the near-white glyphs stay
 * near white (14.2:1 and 5.6:1). The wheel's focus is the accent tile behind the disc, framed white. */
#define CONFIRM_SURFACE 0x2b2b2b
#define CONFIRM_IMAGE "confirm_"
/* Quick settings' active controls (drop_wifiopen, drop_btopen, drop_highgain, ...) are the same
 * red discs with white glyphs, so they take CONFIRM_SURFACE too. Their inactive discs stay stock
 * #444444 and disabled ones keep their grey glyphs. The brightness suns (DROPDOWN_SUN*) sit on
 * black, not a disc, so they keep the accent's red tone. */
#define DROPDOWN_IMAGE "drop_"
/* Stock's red button backgrounds (btn_enter, btn_red and their pressed images) sit under a white
 * label that is not in the image, so they take the light tone like an image with white on its red. */
#define BUTTON_IMAGE "btn_"
#define DROPDOWN_SUN "drop_ligh"
/* An active control's white glyph turns CONFIRM_SURFACE on an accent tone brighter than this
 * (perceived 0-255, 0.299 R + 0.587 G + 0.114 B): Graphite's silver; the others keep white. */
#define GLYPH_LIGHT_MAX 160
/* bitmap_t (docs/internals.md#accent): format u16 @0xe, 1 RGBA, 2 ABGR, 3 BGRA, 4 ARGB, 4 bytes a pixel
 * by bitmap_get_bpp_of_format; per format, the byte offsets of r, g, b and a. */
#define BITMAP_RGBA_AT { { 0, 1, 2, 3 }, { 3, 2, 1, 0 }, { 2, 1, 0, 3 }, { 1, 2, 3, 0 } }
#define BITMAP_RGBA8888 1
#define BITMAP_PREMULTI 16 /* AWTK's BITMAP_FLAG_PREMULTI_ALPHA in bitmap_t's u16 flags @0xc */
#define STOCK_RED 0xff1448
#define RED_TOLERANCE 8 /* per channel, 0-255: how far a color may sit from a red/neutral blend */
/* iPod black status chrome, in both Themes; TRACK_COLOR is Now Playing's progress track. */
#define BAR_COLOR 0x000000
#define TRACK_COLOR 0x1c1c1c
#define NP_TIMES_PX 14 /* Now Playing's times, and the volume text in their place */
#define NP_ART_RADIUS 12 /* Now Playing's art corners (paint_cover), as stock's play_defaultcover scaled to the art */
#define NP_ART_RADIUS_AT 166 /* px, the art side that radius (and a theme's shelf radius) is for */
/* A radius-r corner's arc at row y (0 the outermost): how far in it starts, in 1/16 pixels. */
static inline int arc_out(int r, int y) {
    if (!r) return 0;
    int d = 2 * (r - y) - 1, v = (4 * r * r - d * d) * 64, s = 0;
    while ((s + 1) * (s + 1) <= v) ++s;
    return 16 * r - s;
}
#define PLACEHOLDER "default_album_flow" /* Cover Flow's and Spotify's missing art */
#define VOL_POLL_MS 50 /* how often the volume indicator checks for a change */
/* The volume panel off Now Playing (vol_paint): exactly over Quick Settings' brightness row
 * (tools/ipod.py checks it), its rounded corners clear of the 80px glass corners. */
#define VOL_PANEL_X 26
#define VOL_PANEL_Y 256
#define VOL_PANEL_H 48
#define VOL_PANEL_PAD 20
#define VOL_PANEL_BAR 10
#define VOL_PANEL_TEXT 52
#define VOL_PANEL_PX 20 /* the panel's number */
#define VOL_PANEL_TRACK 0x5a5a5a
/* The centred 16px clock and battery clear the rounded glass; widths are checked with the stock font. */
#define STATUS_GAP 4
#define BATT_PCT_W 42
#define BATT_PCT_PX 16
#define BATT_BODY_W 16
#define BATT_BODY_H 11
#define BATT_INSIDE_W 28
#define BATT_INSIDE_H 15
#define BATT_INSIDE_TEXT_DY 1
#define BATT_INSIDE_PX 13
#define BATT_INSIDE_RGB 0xf5f5f5
#define BATT_NUB_W 2
#define BATT_NUB_H 5
#define BATT_PX 16
#define BATT_GAP 2
/* Icon + Percent: BATT_PX digits' ink (rows 8-20 of the 30 px bar, line box centred) sits a row
 * above the centred BATT_BODY_H icon (rows 10-20), so the icon rises BATT_PCT_DY to share its centre. */
#define BATT_PCT_DY 1
#define BATT_CHARGE_RGB 0x34c759
#define BATT_LOW_RGB 0xff1448
#define BATT_ROOM 115 /* 320 - STATUS_MARGIN - (160 + CLOCK_TEXT / 2 + CLOCK_GAP): the right group clears the clock (ipod-ui 4.2) */
/* Plain Bluetooth ink and codec reaches from the right edge of their stock canvases. */
#define BT_REACH 10
#define BT_CODECS { "bar_sbc", "bar_aac", "bar_aptx", "bar_aptxhd", "bar_ldac" }
#define BT_CODEC_REACH { 22, 12, 27, 41, 36 }
#define BT_GLYPH "bar_btcon" /* the white Bluetooth glyph; stock's bar_bt is the grey one */
/* A new codec badge shows CODEC_MS, then fades out and the glyph in, CODEC_STEPS steps of
 * CODEC_STEP_MS each way. */
#define CODEC_MS 1000
#define CODEC_STEP_MS 25
#define CODEC_STEPS 6
/* iPod: the full-screen art (stock's bigcover_page) shows the song name BC_MS, then it and its shade
 * fade out in BC_STEPS steps, BC_STEP_MS apart. */
#define BC_MS 3000
#define BC_STEP_MS 50
#define BC_STEPS 8
/* iPod drill rows: the stock list_into image sits where stock rows put their own img_into, its left
 * edge CHEVRON_W from the row's right edge (8 px margin + 50 px image), so every `>` lines up. */
#define CHEVRON_W 58
/* iPod Home: Split gives the menu half the screen (HOME_SPLIT_W) in both themes, the art the rest right of it;
 * Minimal's Full rows are full width. Labels end HOME_LABEL_END from the row's edge. The selection
 * dot (HOME_DOT px) sits at HOME_DOT_X, clear of the bottom row's corner, HOME_DOT_GAP before the
 * labels (HOME_TEXT_X in tools/ipod.py). */
#define HOME_FULL_ROW 320
#define HOME_LABEL_END 16
#define HOME_SPLIT_LABEL_END 8 /* Split: the art, not a corner, is beside the labels */
#define HOME_DOT_X 12
#define HOME_DOT 6
#define HOME_DOT_GAP 8
#define HOME_SPLIT_W 160
#define HOME_MODERN_ROW 314 /* Modern's Full rows (1.6.7 renamed Classic, as 1.6.4 had it, Modern) */
#define HOME_TOP 8 /* Minimal's decorative inset; Modern starts below the status bar. */
#define HOME_CHEVRON_SHIFT 6
#define HOME_MODERN_TEXT_X 20
#define HOME_MODERN_LABEL_END (CHEVRON_W - 10)
#define NP_BAR_CLASSIC 8
#define NP_BAR_MINIMAL 4
#define MINIMAL_FILL 0xeeeeec
#define MINIMAL_CHEVRON 0x777777
/* iPod Light Mode (IPOD/LIGHT 1, docs/ipod.md#light-mode): every neutral colour (channels within
 * LIGHT_SPREAD) flips per channel, black to LIGHT_PAPER and white to LIGHT_INK; hues are kept.
 * Accents keep their colours, and ink on a coloured selection stays white. A theme image without
 * colour flips too when it is mostly glyph: under LIGHT_SURFACE (1/n of its area) opaque and darker
 * than LIGHT_GLYPH, so a grey or dark disc keeps its white glyph. The M1 has no iPod build, so the
 * Q2's white chevron is never loaded. */
#define LIST_INTO_WHITE "right_arrow" /* V2.3's payload row chevron */
#define LIGHT_PAPER 0xf4
#define LIGHT_INK 0x16
#define LIGHT_SPREAD 16
#define LIGHT_CHROMA 40
#define LIGHT_GLYPH 0xa0
#define LIGHT_SURFACE 4
#define LIGHT_BAR 0xdedede      /* Classic's status bar in Light Mode, as an iPod's, flat */
/* Minimal's small capitals are SUDO_TRACK px apart (draw_spaced); secondary text is SUDO_MUTED. */
#define SUDO_TRACK 2
#define SUDO_MUTED 0x8c8c8c
#define HOME_CAPS_PX 18 /* Minimal's Home labels */
#define MARK_PX 14 /* and the status bar's idle Q2 */
/* Minimal's selection is a card SEL_INSET px in from each side of the row, corners SEL_RADIUS. */
#define SEL_INSET 6
#define SEL_RADIUS 6
#define TILE_INSET 2 /* album cards stay inside their tile on all four sides */
#define TILE_CLEARANCE 4 /* artwork and labels sit this far inside the card */
#define EDIT_OK_PX 18 /* the date, time and sleep timer pages' OK label, on that card */
/* Minimal's Now Playing album is NP_CAPS_PX capitals, NP_CAPS_INSET in from its label's edge as
 * stock hscroll_label insets the title and artist (margin_left, default 2, 0x60df94). */
#define NP_CAPS_PX 15
#define NP_CAPS_INSET 2
#define PAGE_SLIDE_MS 200
#define NP_ARTIST_RGB 0xcccccc
/* Now Playing's text (local, Spotify and Radio): the title over the artist and album, the album
 * lighter than the other grey text so it reads at a glance. */
#define NP_TITLE_PX 22
#define NP_META_PX 18
#define NP_ALBUM_RGB 0xbbbbbb
/* iPod Now Playing's lyrics (lyrics.c, docs/ipod.md#lyrics): a line of one row is LYRIC_SLOT high,
 * its text and the gap to the next, a longer one more; the first after a blank LYRIC_SLOT
 * (tools/ipod.py's list layout) so it can sit in the middle as the playing line does; text LYRIC_X
 * from the left, as the art. The sung part LYRIC_LIT, the rest of the playing line LYRIC_DIM, the
 * other lines LYRIC_REST. */
#define LYRIC_SLOT 59
#define LYRIC_X 16
#define LYRIC_LIT 0xffffff
#define LYRIC_DIM 0x808080
#define LYRIC_REST 0x5f5f5f
/* Now Playing (ipod-ui 4.6, tools/m1plus_ipod.py playing_page), in the 320x450 window: the top row, the art slide with the
 * art and the text under it, the dots, the bar (V2.3's x and width, a touch high around its row), the times, then V2.3's
 * transport row. */
#define NP_TOP_H 40
#define NP_BACK_W 48
#define NP_ICON_W 46
#define NP_SLIDE_Y 44
#define NP_ART_X 56
#define NP_ART_Y 44
#define NP_ART 208
#define NP_TEXT_X 16
#define NP_TEXT_W 288
#define NP_TITLE_Y 258
#define NP_ARTIST_Y 290
#define NP_ALBUM_Y 316
#define NP_DOTS_Y 340
#define NP_BAR_X 12
#define NP_BAR_W 296
#define NP_BAR_CY 362
#define NP_BAR_TOUCH 28
#define NP_AB_Y 364 /* getx_by_playtime's row for the A-B dots (0x53d5c4) */
#define NP_TIMES_Y 368
#define NP_BUTTONS_Y 384
/* Shared source Now Playing, laid out for V2.3's portrait screen. */
#define SPOT_ART_X NP_ART_X
#define SPOT_ART_Y NP_ART_Y
#define SPOT_ART_PX NP_ART
#define SPOT_TEXT_X NP_TEXT_X
#define SPOT_TEXT_W NP_TEXT_W
#define SPOT_TITLE_Y NP_TITLE_Y
#define SPOT_ARTIST_Y NP_ARTIST_Y
#define SPOT_ALBUM_Y NP_ALBUM_Y
#define SPOT_BAR_X NP_BAR_X
#define SPOT_BAR_H NP_BAR_CLASSIC
#define SPOT_BAR_Y 358
#define SPOT_BAR_W NP_BAR_W
#define SPOT_TIMES_Y NP_TIMES_Y
#define SPOT_TIME_X NP_BAR_X
/* iPod settings rows (docs/ipod.md#settings): Minimal starts SET_TOP below the status bar, Classic flush, and
 * holds SET_ROWS complete SET_ROW rows (ipod-ui 4.3: six 72 px rows in the 450 px under the bar). V2.3 builds
 * each row as a list_item_style list_item holding its children itself, no inner button (m1plus_nav_rows.c):
 * a SET_STOCK_ICON icon at 12,10, a label at 60,20 (12,20 without an icon) and trailing images ending at x
 * 308 (a 57x28 switch, right_arrow, a tick), all centred on a SET_STOCK_BODY body; items made SET_STOCK_ROW
 * high, or left 0 for the list's default height, become SET_ROW. The icon stays SET_ICON at SET_ICON_X, the
 * text starts SET_GAP after it (or at SET_TEXT_X without one) and trailing images end SET_EDGE from the right
 * edge. SET_STOCK_X and SET_STOCK_W are the row itself; SET_STOCK_TRAIL is a 50 px image ending at 308. */
#define SET_ROW 72
#define SET_TOP 8
#define SET_ROWS 6
#define SET_ICON 40
#define SET_ICON_X 28
#define SET_GAP 12
#define SET_TEXT_X 20
#define SET_EDGE 24
#define SET_STOCK_ROW 64
#define SET_STOCK_BODY 60
#define SET_STOCK_X 0
#define SET_STOCK_W UI_W
#define SET_STOCK_ICON 40
#define SET_STOCK_TRAIL 258   /* a 50 px trailing image ending where V2.3's end, at x 308 */
#define SET_RIGHT_SIDE 150    /* stock children starting here keep to the right edge */
#define SET_MAPPED "_set_row" /* a V2.3 row's custom prop once ipod_list_layout has mapped it */
/* iPod library rows (ipod-ui 4.4): LIB_ROWS complete LIB_PITCH rows from the top of the 450 px under the bar (the
 * title bar hidden), each a LIB_BODY body, as V2.3's Folders rows already are. V2.3's other library rows are 60 on a
 * 56 body (LIB_STOCK_PITCH, LIB_STOCK_BODY); their text views re-centre by half the difference. Their art keeps V2.3's
 * size, LIB_ART: 40 px icons drawn 1:1 (centred) and 60 px album covers the layouter scales, so ART_INSET is
 * LIB_ART_INSET. */
#define LIB_PITCH 64
#define LIB_BODY 60
#define LIB_ROWS 7
#define LIB_ART 40
#define LIB_ART_INSET 10
#define LIB_STOCK_PITCH 60
#define LIB_STOCK_BODY 56
#define LIST_DEFAULT_ITEM_HEIGHT 0x7c  /* list_view default_item_height */
#define IMAGE_DRAW_SCALE_DOWN 5        /* "scale_down" in the stock draw type table @0x9097b0 */
#define IMAGE_DRAW_CENTER 1            /* "center", the same table */
/* iPod fast-scroll letter: the selected row's first character in white, LETTER_PX high, on a
 * LETTER_BOX square of the stock dark surface at LETTER_ALPHA, centred over the list. */
#define LETTER_BOX 80
#define LETTER_RADIUS 12
#define LETTER_ALPHA 0xd9
#define LETTER_PX 60
#define LETTER_MS 400
/* iPod Now Playing scrub: SCRUB_STEP seconds per detent times the list ramp, previewed until
 * centre or Return commits it, or SCRUB_MS without input commits it and puts the wheel back on volume. */
#define SCRUB_STEP 5
#define DOUBLE_CLICK_MS 250 /* a second centre press within this is a double press */
#define WAKE_MS 500 /* Wake: Double press, the screen-off double press; looser, done blind in a hand */
#define SCRUB_MS 3000
/* With the screen off the UI loop idles this long a turn instead of stock's 8 ms, about 10 turns a
 * second; screen-off keys (volume, play/pause, wake) wait at most this much longer. */
#define SCREEN_OFF_SLEEP_MS 100
/* Screen off, nothing playing (media_playing) and the DAC already off (check_dacoff_state, about 31
 * s after playback stops; g_dacoff_time -1): the turn idles DARK_IDLE_SLEEP_MS, about 4 turns a
 * second, so a Q2 left dark without Standby stops waking the CPU for nothing. The first key waits
 * at most that; Wake's second press is timed at the screen-off pace. */
/* 1.9.1's is 1000, its loop_wait ended at once by a key (ringnav_queue_event's loop_wake); the M1 takes no
 * QUEUE_LEAF, so a key waits its idle out: 250 kept. */
#define DARK_IDLE_SLEEP_MS 250
/* Stock's player status sync and cover pollers sleep at least this long a turn while ringnav_sleep finds
 * the player dark and quiet (ringnav_dark_usleep; tools/m1plus.py DARK_POLLS). */
#define DARK_POLL_US 1000000
/* Bluetooth absolute volume is read back this often with the screen off and no volume limit to
 * hold, or after the headset refused it (bt_volume_poll); 400 ms otherwise. A headset's own volume
 * keys show on the M1 that late. */
#define BT_VOLUME_SLOW_MS 2000
#define BT_VOLUME_LIMIT_MS 1000
/* Screen on, once IDLE_MS pass without input or a window animation, each turn idles IDLE_SLEEP_MS
 * (about 30 passes a second; the first input after waits at most that). */
#define IDLE_MS 2000
#define IDLE_SLEEP_MS 25
/* Charge limit: the charger stops at CHARGE_STOP percent and starts again at CHARGE_RESUME,
 * checked every CHARGE_POLL_MS. */
#define CHARGE_STOP 80
#define CHARGE_RESUME 75
#define CHARGE_POLL_MS 5000
/* The charge switch (usb_charge.c charge_set): the AXP2101 driver's attribute, 1 charging, 0 the
 * charge current 0, which V2.3's toolsSetChargeSwitch (0x5f0444) echoes to. V2.3 keeps the USB DAC
 * charging choice as PLAYSET DAC_CHARGE (the DAC screen's switch, usbdac_chargeflag). */
#define CHARGER_SYSFS "/sys/class/power_supply/battery/charger"
#define DAC_CHARGE_SECTION "PLAYSET"
#define DAC_CHARGE_KEY "DAC_CHARGE"
#define DAC_CHARGE_DEFAULT 1 /* turned On once (usb_charge.c dac_default) */
/* check_otg_status's last reading of the ID pin PD18 (a word in V2.3's .data, 1 at boot): 0 while
 * the M1 powers a USB device, which the USB charging guard reads as the Q2's g_last_otgid. */
#define OTG_LAST_ID 0x980fb0
/* Standby limit (docs/internals.md#standby-limit): its three choices after Off, in hours of one
 * Standby, after which the Q2 powers off. The M1 hooks V2.3's toolsIntoStandby (0x5e8d90) the same way. */
#define STANDBY_LIMIT_1 1
#define STANDBY_LIMIT_2 8
#define STANDBY_LIMIT_3 24
#define STANDBY_LIMIT_4 12
#define CARD_STATUS M1_UNPORTED /* Q2-only path */
/* check_cardmount_status's request for on_wm_timer_dialogresponse's TF card toast (1.7.3, V1.32 0xa37c97): V2.3's is a
 * word stock sets to 1 and tests for 1 (test/m1plus/build.py), so ringnav_cardmount's zero to its low byte drops it */
#define CARD_TOAST 0xa088c8
#define CARD_QUIET_MS 15000
/* Smart Wi-Fi (1.7.3): unported, smart_wifi.c is not compiled (m1plus_smart_wifi.c in its place). Its tunables as
 * upstream's, and NET_TYPE (initNetworkModule's type, V1.32 0xa3bf04) unported. */
#define SMART_POLL_MS 1000
#define SMART_IDLE_MS 300000
#define SMART_RELEASE_MS 30000
#define SMART_CONNECT_MS 15000
#define NET_TYPE M1_UNPORTED_ADDR
/* The Wi-Fi signal (ringnav_wifi_signal) is read from the driver again at most every
 * WIFI_SIGNAL_MS; its two pollers each ask about once a second. */
#define WIFI_SIGNAL_MS 1000
/* The battery level (ringnav_battery_level) is read from the kernel again at most every
 * BATTERY_LEVEL_MS. */
#define BATTERY_LEVEL_MS 1000
/* Resume (docs/internals.md#resume): tracks of Q2POD RESUMEMIN minutes or longer (crossfade.c
 * resume_min) keep their place in the RESUME_SLOTS most recent; a place within RESUME_EDGE_S of
 * either end is forgotten. Saved on a track change, a pause and every RESUME_SAVE_S of play;
 * restored if the track has played less than RESUME_START_S when first seen playing. */
#define RESUME_SLOTS 512
#define RESUME_EDGE_S 30
#define RESUME_SAVE_S 60
#define RESUME_START_S 5
/* Play counts (docs/internals.md#play-counts): a track over LISTEN_MIN_S counts once half of it,
 * or LISTEN_MAX_S, has been heard; PLAYS_SLOTS counts are kept, the lowest replaced when full but
 * never one of the PLAYS_FRESH counted last, and Most Played lists the top PLAYS_TOP. */
#define LISTEN_MIN_S 30
#define LISTEN_MAX_S 240
#define PLAYS_SLOTS 512
#define PLAYS_FRESH 128
#define PLAYS_TOP 100
/* Ratings (docs/internals.md#ratings): RATE_SLOTS songs keep 1-4 hearts (5 is My Fav); holding
 * Now Playing's heart RATE_HOLD_MS opens the picker. */
#define RATE_SLOTS 4096
#define RATE_HOLD_MS 500
/* Now Playing's heart and its stock click, which toggles My Fav for the playing track (manage_myfav)
 * and the heart with it; playing_page_init binds it with the window. */
#define VIEW_FAV "btn_fav"
/* Now Playing's, the big cover's and the volume dialog's other widgets, by V2.3's names. */
#define NP_COLUMN_X 0 /* V2.3's column, its x and width, and its slide_view's height (Centred Now Playing's np_full) */
#define NP_COLUMN_W 320
#define NP_COLUMN_SLIDE_H 254
#define VIEW_COVER "img_playcover"
#define VIEW_BIGCOVER "img_playcover"
#define VIEW_LYRIC "view_lyrics"
#define VIEW_DOTS "slide_indicator"
#define VIEW_MORE "btn_more"
#define VIEW_VOL "progressbar_vol"
#define ICON_BIGCOVER "p_bigdefault"
#define FAV_CLICK_ADDR 0x53d080
#define STYLE_FAV "btn_imgfav_style"
#define STYLE_UNFAV "btn_imgunfav_style"
#define ICON_FAV "p_fav"
#define ICON_UNFAV "p_unfav"
/* The playlist page's row click, which in add mode 2 (Now Playing's hold) adds the queue's selected
 * record, with the row as context. */
#define PLAYLIST_PICK_ADDR 0x53ef00
/* playlist_page's Import click, which asks and then imports: playlist_seconditem_layout binds it to the
 * button in the page's second row (0x53fe54), and tools/m1plus.py checks that bind. */
#define PLAYLIST_IMPORT_ADDR 0x53fadc
#define PLAYLIST_REMOVE_TITLE M1_PLAYLIST_REMOVE_TITLE
/* Quick Settings: V2.3's pull-down, dialog/dropdown_dialog.bin (dialog_dropdown_dialog_init, ipod-ui 4.7) */
#define QUICK_NAME "dropdown_dialog"
/* Lock screen (lockscreen.c): the lock window's clock and battery, which Large lays out again. */
#define VIEW_LOCK_TIME "dclock_time"
#define VIEW_LOCK_DATE "dclock_date"
#define VIEW_LOCK_LEVEL "pgbar_battery"
#define LOCK_CLOCK_Y 60 /* Large's top line: all above the now-playing card at 362 */
/* The Lock screen page (systemset_screensaver_page_init): view_covers holds V2.3's picture grid,
 * 90 x 135 pictures three to a row, over its Time show and About rows; its visit binds the first
 * SAVER_PICTURES pictures' clicks to V2.3's pick (saver_pick). */
#define VIEW_SAVER_COVERS "view_covers"
#define VIEW_SAVER_TIME "listitem_time"
#define VIEW_SAVER_ABOUT "listitem_about"
#define ICON_SAVER_CLOCK "screensaver_timeshow" /* Time show's own, on the Clock row */
#define SAVER_PICTURES 6
#define SAVER_X 12
#define SAVER_COL 103
#define SAVER_ROW 143
#define SAVER_ITEM 58 /* Time show to About */
#define VIEW_LOCK_BATTERY "img_battery"
/* ... and its song's title and artist (view_bottomview's hscroll_labels), which lockscreen.c lock_titles
 * writes again on a song change */
#define VIEW_LOCK_TITLE "view_scrlabel_title"
#define VIEW_LOCK_ARTIST "view_scrlabel_artist"
/* The status bar's widgets by name (ipod-ui 4.2): V2.3's system_bar.bin has img_playstate, img_btclass and the battery as
 * a progress bar over its icon, and no label_eq, label_idle or label_battery; the rewrite adds view_battery. A name
 * absent from the bar is a null lookup, which bar_state_sync tolerates. */
#define STATUSW_BT "img_btclass"
#define STATUSW_WIFI "img_wifi"
#define STATUSW_PCT "pgbar_battery"
#define STATUSW_SLOT "view_battery"
#define STATUSW_ICON "img_battery"
#define STATUSW_IDLE "label_idle"
#define STATUSW_STATE "img_playstate"
#define STATUSW_EQ "label_eq"
#define STATUS_LOWCHARGE "bar_lowpower"
/* M1 Plus: a press held still this long on a library row opens its hold menu (ringnav_input). */
#define LONG_PRESS_MS 500
/* Long Songs (docs/internals.md#long-songs): songs longer than this. */
#define LONG_SONG_S 600
/* End bump and wrap, audited row lists only (see ring_list in patch/navigation.c). A detent past an
 * end nudges the outline; further detents stop there while the wheel keeps turning, and the first
 * same-direction detent after a pause of EDGE_PAUSE_MS moves to the other end of the same list. */
#define BUMP_PX 6
#define BUMP_MS 120
#define EDGE_PAUSE_MS 200 /* above WHEEL_RUN_MS, so a spin never counts as a pause */
#define BAR_VALUE 0x7c /* scroll_bar native value, maintained by list/table scroll callbacks */
#define KEY_VOLUMEDOWN 221
#define KEY_VOLUMEUP 220
/* The knob's clockwise (volume-up) and anticlockwise turns: V2.3 swaps the two keys on a turned
 * screen (on_wm_keyup_fun and the volume dialog, rotate_mode 1), and the payload sees them first */
#define KNOB_UP_KEY (g_rotate_mode == 1 ? KEY_VOLUMEDOWN : KEY_VOLUMEUP)
#define KNOB_DOWN_KEY (g_rotate_mode == 1 ? KEY_VOLUMEUP : KEY_VOLUMEDOWN)
#define KEY_POWER 210
#define KEY_PLAY 213
#define KEY_BACK_BTN 214 /* on_wm_keyup_fun: 214 prev_quick_click, 215 next_quick_click (0x4cddb4) */
#define KEY_FWD_BTN 215
#define KEY_RETURN 170
#define KEY_CENTER 218
/* The key stock asks Shut Down? for when held (on_wm_keylong_fun, 0x4ce03c: Power) */
#define SHUTDOWN_KEY KEY_POWER
#define KEY_PREV 172
#define KEY_NEXT 173
#define WM_KEY_SLEEP KEY_POWER
/* Stock drops wheel ticks while KEY_LOCKOUT is set, 800 ms after Centre, so a press that brushes
 * the wheel cannot scroll; only its first LOCKOUT_KEEP x 100 ms are kept (ringnav). */
#define LOCKOUT_KEEP 2
/* Wheel ticks during a page's slide or before its list loads wait up to HOLD_MS, at most HOLD_MAX
 * of them, then play into the page one per HOLD_POLL_MS, so a turn begun on Back or Select carries
 * on instead of being lost. */
#define HOLD_MS 1200
#define HOLD_MAX 8
#define HOLD_POLL_MS 16
/* The wheel (playback.c wheel_sample): knob units per tick at 50% Wheel sensitivity (a seventh of
 * a turn), 200 a turn, and stock's poster encoderknob_thread_run+0x150, which dispatches the
 * thread info's key event. */
#define WHEEL_TICK_UNITS 28
#define WHEEL_INFO_EVENT 0x20 /* event type: 0x110 key down, 0x114 key up */
#define WHEEL_INFO_KEY 0x38   /* the event's key (EVENT_KEY) */
/* main_loop_queue_event (0x65d118) is V2.3's leaf too, its queue_event slot at +0x18; the M1 doesn't take
 * upstream's QUEUE_LEAF (1.6.4: Wheel QS's lift flooded the queue with the touch thread's empty events).
 * main_loop_simple_init (0x698158) stores its 20-entry queue at +0x38; event_queue_send (0x6a8070)
 * uses the same four halfword counters as V1.36. The loop's poster drops the oldest on a full queue. */
#define LOOP_POST 0x18
#define LOOP_QUEUE 0x38
#define LOOP_EVENT_SIZE 0x30 /* a queued event, from the queue's +8 (event_queue_recv 0x6a7fd4) */
#define WHEEL_QUEUE_FREE 8
/* The stale press backstop (navigation.c stale_heal, 1.6.4) runs on the M1 too: m1plus_nav_input.inc notes
 * each finger that reaches the window manager. Its --dev note (stale_note, q2-wheel.log) is the Q2's alone,
 * so main_loop_simple's pressed byte is unread here. V2.3's is 0x44 as V1.32's: input_dispatch_to_main_loop
 * (0x63b270) sets it on a press and clears it on the release. stale_heal reads the window manager's own flag
 * (window_manager_get_pointer_pressed 0x67c2f0: vtable +0x88, slot +0x44, wm+0x104). */
#define LOOP_PRESSED M1_UNPORTED
#define STALE_TOUCH_MS 5000
/* An empty Library list's page (navigation.c empty_toast): V2.3's window_base_on_event (0x67ad5c) sets the
 * window's stage 3 on EVT_WINDOW_OPEN (0x12b, 0x67ae24), as V1.32's. */
#define WINDOW_STAGE_OPENED 3
/* ... and 5 on the background event (0x12c, 0x67b018), 3 again on EVT_WINDOW_FOREGROUND (0x67af98). */
#define WINDOW_STAGE_SUSPENDED 5
#define EMPTY_POLL_MS 50
/* V2.3 has no wheel lockout and no Return key latch. on_wm_keyup_fun (0x4cdc4c) drops a power
 * (knob) release while this byte or g_power_longkey (tools/build.py M1PLUS_RAW_GLOBALS) is set and
 * clears both; to_poweroptions sets this one after into_standby returns (0x4ce9dc). */
#define BOOT_KEY_GUARD 0xa088c3

/* slide_menu_scroll_to @0x5f7600 and completion @0x5f7854; animator
 * start @0x669cb0, time_elapse @0x66a2d4, scroll_set_params @0x686324. */
/* V2.3's slide_menu has no spacer: on_scroll_done (0x6165f4) moves value - round(xoffset / h),
 * and scroll_to (0x616478) keeps xoffset at 0x88 and its animator at 0xb8, which it registers for
 * 0x127. widget_animator_t is 4 bytes on: time_elapse (0x677878) and scroll_set_params (0x690f04). */
#define SLIDE_OFFSET 0x88
#define SLIDE_ANIMATOR 0xb8
#define ANIM_WIDGET 0x04 /* widget_animator_init (0x6776f8) */
#define ANIM_ELAPSED 0x14
#define ANIM_START_TIME 0x1c
#define ANIM_DURATION 0x24
/* widget_animator_init (0x6776b0) stores easing_get's callback at 0x677748. */
#define ANIM_EASING 0x44
#define ANIM_X_TO 0x64
#define ANIM_X_FROM 0x6c
#define EVT_ANIM_END 0x127
#define slide_stride(w) I(w, W_H)
#define SLIDE_EASING 8          /* stock scroll_to easing */
/* V2.3's easing_get (0x6f8308) indexes its 24 callbacks: the sixth (0x6f79c4) is 1 + (k - 1)^3. */
#define EASE_CUBIC_OUT 5 /* AWTK easing_type_t: starts at 3x the mean speed, then decelerates */
/* Touch on the covers (coverflow.c touch), upstream's but CF_DRAG_PX */
#define CF_DRAG_PX 100     /* finger travel per album: CF_STRIDE, the shelf's step between covers */
#define CF_SLOP 8          /* px a touch moves before it is a drag, not a tap */
#define CF_PROJECT_MS 400  /* a flick's reach: the finger's speed carried on for this long */
#define CF_FLICK 250       /* px/s: a release this fast moves on at least to the next cover */
#define CF_STILL_MS 60     /* a finger resting this long before it lifts throws nothing */
#define CF_VMAX 6000       /* px/s, the fastest flick counted: 24 albums' glide */
#define CF_GLIDE_MAX 1400  /* ms, the longest glide */
#define CF_SETTLE_MS 280   /* a release with no flick settles on the nearest cover */
#define CF_TAP_MS 320           /* Cover Flow's glide to a near album (coverflow_tail), upstream's */

/* Play/Pause hold queue menu (docs/internals.md). AWTK input_device_status lives at
 * wm+0x98 (window_manager_get_input_device_status @0x672934): 16 key records of 0x18 bytes from
 * +0x30, each {key, long fired, u64 press time @8, aborted @0x10}. */
#define EVT_KEY_LONG 0x110
#define INPUT_KEYS 0x18
#define INPUT_KEY_SIZE 0x18
#define INPUT_KEY_COUNT 16
#define INPUT_KEY_TIME 0x08
/* stSongInfo rows of p_deque_showlist and the mcl queue. */
#define REC_ID 0x00             /* -1/-2: unknown album/artist */
/* a Tidal queue row's song id: TIDAL_WORKER, which get_tidal_trackurl (0x513ed8) hands the whole
 * row, reads it at 0x51ddc0. */
#define REC_TIDAL_ID 0x04
/* V2.3's Tidal player (m1plus_tidal.c): the thread that fetches one song's URL and starts it, its
 * handle while it runs (HiFi Music's worker's too), the byte it holds at 1 meanwhile, Now Playing's
 * refresh, which it sets at its end, and the player's byte (mclGetChangeFlag) that has
 * on_wm_idle_status do what follows a start. */
#define TIDAL_WORKER 0x51dd38
#define PLAYURL_ID 0xa0804c
#define ONLINEWAIT 0xa08e58
#define AUTOCHANGE_REFRESH 0xa0a182
#define MCL_CHANGED 0xa0f2ff
/* tidal_start passes no song id: its one caller is HiFi Music's worker (0x50142c), whose songs aren't
 * Tidal's and only stream. TIDAL_WORKER's call goes to tidal_worker_play instead (m1plus_tidal.c). */
#define TIDAL_ID_REG "$zero"
#define REC_NAME 0x08          /* the file name; REC_TITLE is the tag's, empty when untagged */
#define REC_PATH 0x0c
#define REC_TITLE 0x10
#define REC_ALBUM 0x14
#define REC_ARTIST 0x18
#define REC_GENRE 0x1c
#define REC_ALBUM_ARTIST 0x24   /* albumsonger; empty or null in folder-queue records */
#define REC_INITIAL 0x54        /* the title's first letter, `*` or `#`: getsidebarbyoffset's lb (0x4d9f80) */
#define REC_COVER 0x28          /* an online row's cover, as V2.3's get_id3info reads it (0x4e08a4) */
#define REC_TYPE 0x34           /* 8 song, 4 directory */
#define REC_TRACK 0x3c          /* the tag's track and disc numbers, 0 when untagged */
#define REC_DISC 0x40
#define REC_CUE_START 0x48      /* a CUE track's start and end seconds, 0 otherwise */
#define REC_CUE_END 0x4c
#define REC_TWIN REC_CUE_END    /* -1 on a sorted Albums row whose name is another album's too (art_key); its builder leaves 0 */
#define REC_CREATED 0x50        /* songtable's time_create (toolsGetFileCreateTime) */
/* A row's size: platformTypeRegister registers stSongInfo with 0x58 (0x5de3f0), as V1.32 does. */
#define REC_SIZE 0x58
/* libcstl 2.2.0's deque, as offsets.inc's: the same library file. Its element type's record: the size, then the name */
#define DEQUE_TYPE 0x100
/* g_play_id3_info, as player_get_id3info (0x515d70) parses the playing file: its path, then tags. */
#define ID3_ALBUM 0x404
#define ID3_ARTIST 0x504
#define ID3_TITLE 0x684
/* toolsGetMusicInfo's info (ID3_ALBUM's base): abmartist, its id3 field 6, copied to +0x580 @0x5f0ce8 as
 * V1.32 does. ringnav_music_info isn't hooked on M1 (toolsGetMusicInfo, roadmap U4); now_tag reads it. */
#define MUSIC_INFO_ALBUM_ARTIST 0x580
#define ID3_ALBUM_ARTIST (ID3_ALBUM + MUSIC_INFO_ALBUM_ARTIST) /* a CUE track's, from its file (ringnav_id3_path) */
/* Lyrics from tags (ringnav_lyric). mclLoadExLyric (0x5d4b54) clears the list under its lock, both off
 * GOT[gp-0x7f4c] (0xa10000): -0xdac and -0xda0, as mclGetLyricSize reads them (0x5d4b24, 0x5d4b10).
 * MCL_POS sits 0xf8 past the list, as on V1.32. V2.3's libtag_c.so.2.0.1 is the Q2's (TAG_C_SHA), so
 * its exports are offsets.inc's; demo's GOT slot for taglib_file_new is its own (-0x8dc($gp)). */
#define MCL_LYRICS 0xa0f254
#define MCL_LYRIC_LOCK 0xa0f260
#define LYRIC_ROW_BUILDER 0x53be40 /* show_player_face's (0x53dad0); V2.3's one mclGetLyricTime reader */
#define TAGLIB_NEW_GOT 0xa07c74
#define TAGLIB_FILE_NEW 0x98e0
#define TAGLIB_PROPERTY_GET 0xb4dc
#define TAGLIB_PROPERTY_FREE 0xb700
/* V2.3's seven options rows are in playmore_dialog.bin: A-B repeat, Speed, Add to Playlist,
 * search, Album info, Artist info, Delete. No kind table: the M1 hook uses the native asset's
 * order, pinned by the build suite. */
#define PLAYMORE_ROWS 0
#define PLAYMORE_COUNT 7
#define PLAYMORE_PLAYLIST 2
#define PLAYMORE_SEARCH 3
#define PLAYMORE_ALBUM 4
#define PLAYMORE_ARTIST 5
#define PLAYMORE_DELETE 6
#define CLASS_ALBUMS 0xf003     /* all albums: rows open getMusicByAlbum (load_localclass_list 0xff10) */
/* album_page's grid (V1.36's album_modetype 1): V2.3's album_page has no grid and no album_modetype, whose
 * stand-in reads 0, so the grid's code (navigation.c's touch map) never runs; upstream's value, copied. */
#define ALBUM_GRID 3
/* Marked folders stay indexed for playlists; the wrappers expand this before grouping. */
#include "library_scope.h"
#define MUSIC_WHERE "fileurl not like '/mnt/mmc/audiobooks/%' and fileurl not like '/mnt/mmc/podcasts/%' and fileurl not like '%.m4b' and " LIBRARY_SCOPE_TOKEN
/* Tags may store a full date (20220510 or 2022-05-10); compare the year before aggregating. */
#define SONG_YEAR "case when cast(year as text) glob '[1-9][0-9][0-9][0-9]*' then cast(substr(year,1,4) as integer) else 0 end"
#define ALBUM_DATE "max(case when year between 10000000 and 99999999 then year else (" SONG_YEAR ")*10000 end)"
#define ALBUM_YEAR "(" ALBUM_DATE "/10000)"
/* One row per album, as album_cmp tells them apart (coverflow.c; navigation.c's Era). */
#define ALBUM_GROUP " group by album COLLATE NOCASE," \
    "ifnull(albumsonger,'') COLLATE NOCASE,case ifnull(albumsonger,'') when '' then rtrim(fileurl,replace(fileurl,'/','')) end"
/* An album group's art track, as offsets.inc's (1.6.3): V2.3's songtable has the same cd_num, track and fileurl. */
#define ALBUM_TRACK_KEY \
    "substr(10000+min(max(ifnull(cd_num,0),0),9999),2)||" \
    "substr(10000+min(max(ifnull(track,0),0),9999),2)||fileurl"
#define ALBUM_TRACK "substr(min(" ALBUM_TRACK_KEY "),9)"
/* An artist's albums. V2.3 loads them with this class too: loadAlbumList stores 0xff01 in classinfo_save,
 * then branches to loadLocalClassList (0x4eeff8, 0x4ef070), where V1.32 loads 0xff11 (ringnav_localclass's
 * artist_tab). */
#define CLASS_ARTIST_ALBUMS 0xff01
#define CLASS_ARTISTS 0xf004     /* the Artists list: a row opens album_page with {0xf004, record} (0x537904) */
/* Each page's own class word, which its init copies from classinfo_save (album_page 0x5264ac,
 * albuminfo_page 0x5284b4): as the page comes back it reloads with this class if cur_classtype
 * differs (0x526278, 0x528300). Go to puts both back as its page closes (m1plus_nav_goto.c). */
#define ALBUM_PAGE_CLASS 0x9812b0
#define ALBUMINFO_PAGE_CLASS 0x9812c0
/* The hold menu's Go to (m1plus_nav_goto.c): albuminfo_page is the album's, and an artist's albums are
 * album_page with classinfo CLASS_ARTIST_ALBUMS, the Albums list's own page too */
#define GOTO_ALBUM_PAGE "albuminfo_page"
/* dialog_scanmusic_dialog_init's: V2.3's Update Local Music, and Scan Folders' scan (on_startscan_onclick) */
#define SCAN_DIALOG "scanmusic_dialog"
#define VIEW_UPDATEMUSIC "updatemusic_scrollview" /* Update Local Music's rows (library_scan.c) */
#define VIEW_ALBUMS "album_scrollview" /* album_page's rows (0x52608c), a widget for each album */
#define GOTO_ARTIST_SHOWN (I(g_local_classinfo_save, 0) == CLASS_ARTIST_ALBUMS)
/* playlist_page_init's context >> 16 (0x54079c): Add to Playlist's mode, 0 when browsing; its row
 * click adds in a mode > 0 (0x53f070), as V1.32's 0xa27894 */
#define PLAYLIST_ADD_MODE 0xa0b6c0
/* The playlist editor's tick (ple_tick) at the end of a compact row, before the scroll bar */
#define PLE_TICK_X 284
#define PLE_ROW_H LIB_PITCH
/* ple_mutate's temporary id. Stock V2.3's libsqlite3, 3.19.3, refuses HAVING without GROUP BY ("a
 * GROUP BY clause is required before HAVING"); a CASE runs on it and on the build's rebuilt SQLite alike,
 * and gives NULL at the top id, which ple_number refuses as the Q2's empty result is */
#define PLE_TEMP_ID_SQL                                                                                \
    "select case when ifnull(max(id),100)<2147483647 then max(100,ifnull(max(id),100))+1 end "         \
    "from playlist"
#define QR_NO_WIFI "Connect the M1 Plus to Wi-Fi"
#define TOO_LONG_PLAY "Too long to play on the M1 Plus: split it into parts"
#define TOO_LONG_CHAPTERS "Too long to read chapters on the M1 Plus"
#define FORCE_REFRESH 0xa0a183 /* force_refreshflag: the stock queue row click sets it after start_playqueue (0x47a704) */
#define SCREENSAVER_REFRESH 0xa0a180 /* screensaver_refresh: the lock window's timer redraws its track on it; next_quick_click sets it with FORCE_REFRESH */
/* The albums row the album page opened: its init's context >> 16, which it keeps */
#define ALBUMINFO_ROW 0xa0adf0  /* albuminfo_page_init (0x5283d8) */
/* albumcover_finishflag: the cover thread raises it as a task ends (set_albumcover_flag); the album page's cover
 * timer (0x527d88) sets the art then, and clears it */
#define ALBUM_COVER_DONE 0xa0a17b
/* Static mcl queue state (mclLoadPlayList @0x5ac384, mclNextSong @0x5af66c). */
/* V2.3 keeps the same block, the words at the same offsets from MCL_POS: mclGetPlayPos (0x5d6034),
 * mclGetPlayType, mclGetPlayMode, mclGetLastPos, mclGetRandomNum (the pool), mclCheckMplayerSocket
 * and mclGetJumpFolder/mclGetGaplessMode (bytes) read them; mclSetPlayMode (0x5d5150) closes a
 * preload with MCL_PRELOAD and MCL_FD, and the preload pick (0x5d2a9c) sets MCL_PREPOS.
 * config_mplayer (0x4d8f08) re-applies speed and mode as V1.32's player_initconfig does. */
#define MCL_POOL 0xa0f258
#define MCL_LASTPOS 0xa0f338
#define MCL_PREPOS 0xa0f33c
#define MCL_PRELOAD 0xa0f340
#define MCL_TYPE 0xa0f348
#define MCL_POS 0xa0f34c
#define MCL_MODE 0xa0f350
#define MCL_JUMPFOLDER 0xa0f2fb
#define MCL_GAPLESS 0xa0f2fc
#define MCL_FD 0xa0f35c
#define INITCONFIG_SPEED_RET 0x4d8f30
#define INITCONFIG_MODE_RET 0x4d8fa4
/* tidal_worker_play's way on for a song that isn't to start: TIDAL_WORKER's epilogue, past its ending. */
#define TIDAL_ALL_RET 0x51e320
/* Where coverflow.c's PNG guards send a libpng error (1.8.8), at V2.3's twins: its embedded-PNG reader (0x5e0c5c)
 * and toolsGrayPngConvRgbPng (0x5e341c) are V1.36's instruction for instruction, each ending at the same offset. */
#define PNG_READ_FAIL 0x5e0e90 /* the embedded-PNG reader, out of memory: the read structs destroyed, the file closed, no picture */
#define PNG_GRAY_FAIL 0x5e35d4 /* toolsGrayPngConvRgbPng, a cover that isn't gray: lw $gp, the read structs destroyed, the file closed, -1 */
#define PNG_RGB_FAIL 0x5e3868  /* and its last steps after writing one: lw $gp, the rows freed from $s0 on, the write structs destroyed, the file closed */
/* config_init applies the saved play mode itself at boot, before memory play reads the queue: its
 * mclSetPlayMode call (jalr 0x4e5d9c) returns here. V1.32's goes through ringnav_bootmode. */
#define BOOT_MODE_RET 0x4e5da4
/* mclUsbAudioSetVol (0x5d6468): the USB DAC's volume control, -1 before the first set, -2 when it
 * has none and hciplayer's soft volume (mcl-softvolflag) applies instead (its snd_ctl_open at 0x5d669c opens hw:1). */
#define USB_MIXER 0xa0f314 /* mclUsbAudioSetVol (0x5d6468), MCL_POS - 0x38 as in V1.32 */
/* Stock sortselect_dialog callbacks the menu replaces: both set g_sort_changeflag, which makes
 * allmusic reload and scroll to the top on return. */
#define SORTSELECT_CLOSE 0x47d700
#define SORTSELECT_BACK "button_return"
#define SORTSELECT_VIEW "scrollview_sortselect"
/* The hold menu's rows as V2.3 builds its own (dialog_sortselect_dialog_init 0x47dc30): in its
 * 260 px popup (the asset's self_layout), 50 px rows, the label at 12, the check image at 224. */
#define VIEW_SORTSELECT_TITLE "hscroll_label"
#define STYLE_SORTSELECT_ROW "list_itemsort_style"
#define STYLE_SORTSELECT_LABEL "srlabel_leftwhite20_style"
#define ICON_SORTSELECT_CHECK "mulselected"
#define SORTSELECT_W 260
#define SORTSELECT_ROW 50
#define SORTSELECT_LABEL_X 12
#define SORTSELECT_CHOICE_W 184 /* a choice's label, beside its check */
#define SORTSELECT_LABEL_W 236  /* an action's, the row less its margins */
#define SORTSELECT_CHECK_X 224
#define SORTSELECT_CHECK_W 26

/* Coverflow (docs/internals.md). slide_menu dispatches EVT_VALUE_CHANGED after its
 * index moves (0x5f740c). The stock scan thread handle (dialog_updatemusic_dialog_init) and its
 * done flag (wait_scan sets it) have no symbols: a scan runs while the handle is set and the
 * flag is clear. */
#define EVT_VALUE_CHANGED 0x11c
#define EVT_VALUE_CHANGING 0x11d
/* playset_bootvol_page_init binds these, each with the window as context; Crossfade re-dresses the
 * page (crossfade.c) and unbinds them first. */
#define BOOTVOL_SWITCH 0x49dd88   /* btn_memory's click */
#define BOOTVOL_DEC 0x49ddfc      /* btn_dec's click */
#define BOOTVOL_ADD 0x49df28      /* btn_add's click */
#define BOOTVOL_CHANGING 0x49de78 /* vol_slider's EVT_VALUE_CHANGING; nothing binds EVT_VALUE_CHANGED */
#define VIEW_BOOTVOL_TITLE "label_title"
#define VIEW_BOOTVOL_SWITCH "btn_memory"
#define VIEW_BOOTVOL_SWITCH_LABEL "label_memory"
#define VIEW_BOOTVOL_SWITCH_ICON "img_switchmemory"
#define VIEW_BOOTVOL "bootvol_view"
#define VIEW_BOOTVOL_SLIDER "vol_slider"
#define VIEW_BOOTVOL_DEC "btn_dec"
#define VIEW_BOOTVOL_ADD "btn_add"
#define VIEW_BOOTVOL_VALUE "label_vol"
/* The T9 keyboard's pages (language.c language_keyboard, 1.9.2): V2.3's kb_default_t9 names them kb_t9cn, with the
 * Q2's number, symbols, lower, upper and chinese views and upper's page:lower key. */
#define VIEW_KB_PAGES "kb_t9cn"
#define ICON_SWITCH_ON "sset_on"
#define ICON_SWITCH_OFF "sset_off"
/* Playback's Gapless switch (crossfade.c GAP_SW): V2.3's list builder (0x4a16b0) names it img_gapless<i> by row, and
 * its 16 rows (0x980e60) put Gapless, id 9, at 9; an image on the row's button, as the Q2's */
#define GAPLESS_SW "img_gapless9"
#define SCAN_THREAD 0xa08154
#define SCAN_DONE 0xa08150
/* The tools* functions' shared connection (tools_db_open), and the scan's, as offsets.inc's: songs in
 * the open transaction, songs so far and the stop byte (toolsGetUserStop: 1 Back, 2 /mnt/data full) */
#define SHARED_DB 0xa0f3e4
#define SCAN_PENDING 0xa0f7f0
#define SCAN_SONGS 0xa0f7f4
#define SCAN_STOP 0xa0f7f8
#define SCAN_LISTING 0xa0f3e8 /* toolsLoadAllFile's deque of stSongInfo (made at 0x5e8f80) */
#define BT_PAIRLIST 0xa088e0 /* stock pdeq_btpairlist (a symbol in V2.3) */
#define BTLINKMAC 0xa088f0 /* readBtLinkMac's buffer (0x4d2b30: GOT page 0xa10000 - 0x7710) */
#define BT_STATUS_CB 0x4d4a68 /* openBluetooth's status callback (0x4d3020), V1.32's 0x4f1a50 */
#define BT_PROMPT_CB 0x4d2640 /* openBluetooth's prompt callback (0x4d3008), V1.32's 0x4ef600 */
/* Coverflow text: iPod keeps every label CF_EDGE from the sides, where the lowest track row's text
 * clears the bottom corners; both builds keep the captions there. Album names and artists scroll
 * within that. Under the covers (CF_TEXT_Y), the album name is CF_NAME_PX white and the artist
 * CF_ARTIST_PX in CF_GREY (stock secondary text) right under it. */
#define CF_EDGE 16
#define CF_NAME_PX 24
#define CF_NAME_H 32
#define CF_ARTIST_PX 20
#define CF_ARTIST_H 28
#define CF_GREY 0xffaaaaaa /* color_t #AAAAAA */
#define CF_VIEW_W 320
#define CF_VIEW_H 260
#define CF_CX 160
#define CF_TOP 16
#define CF_BRIGHT1 192
#define CF_BRIGHT2 128
#define CF_REFLECT 24
#define CF_REFLECT_TOP 48
#define CF_STRIDE 100
#define CF_TEXT_Y 268


#define PEQ_GRAPH_H 120
#define PEQ_GRAPH_X 12
#define PEQ_GRAPH_DB 15
#define PEQ_PLOT_TOP 8
#define PEQ_PLOT_BOTTOM 98

#define VIS_H (NP_DOTS_Y - NP_SLIDE_Y) /* the visualizer's page: the slide's height */
#define PRESS_GREY 0xff333333 /* color_t #333333: a pressed row's pill (navigation.c pressed_pill) */
/* iPod visualizer (patch/visualizer.c, docs/ipod.md#visualizer), Now Playing's fourth page. The
 * page shows the audio VIS_LATENCY_MS behind what hciplayer last handed the filter: its ao_alsa asks
 * for a 500 ms buffer in 16 periods (0x438ddc: buffer_time 500000 us) and refills it a period at a
 * time, so a block waits about 500 ms less half a period to a period; Bluetooth adds its own, so this
 * stays the knob for sync. VIS_FPS frames a second; spectrum bars
 * fall VIS_DECAY of full scale a second, their caps hold VIS_HOLD_MS then fall at VIS_GRAVITY full
 * scale a second squared. Levels span VIS_FLOOR_DB below full scale; the VU meters read 0 VU at
 * VIS_VU_REF_DB dBFS RMS and light their peak LED from VIS_LED_DB dBFS for VIS_HOLD_MS. A paint that
 * found the page unsettled (under a closing window, mid-slide) looks again VIS_RETRY_MS later. */
#define VIS_LATENCY_MS 480
#define VIS_RETRY_MS 250
#define VIS_FPS 25
#define VIS_BARS 32
#define VIS_DECAY 1.6f
#define VIS_HOLD_MS 400
#define VIS_GRAVITY 3.0f
#define VIS_FLOOR_DB 60
#define VIS_VU_REF_DB (-14)
#define VIS_LED_DB (-1)

/* The CUE parser's in-place charset converter, native to this firmware. */
#define CUE_CONVERT_ADDR 0x5e74bc

/* iPod UI (docs/m1plus-ipod-ui.md, Phase 1): the shared C is the iPod path alone, so the iPod code inside
 * routines the M1 already hooks (ringnav, ringnav_playing, the paint hooks, lyric_poll) is live. A name
 * it reads gets a value that can't fault; the Phase 4 item that ports the feature replaces it. */
/* Timing is behaviour, not device: Q2's values. */
#define MARQUEE_HOLD_MS 1500
#define MARQUEE_PASSES 3 /* the selected row's title: navigation.c marq_moved */
#define HSCROLL_ONLY_FOCUS 0x78 /* hscroll_label_t, a char: V2.3's hscroll_label_set_only_focus (0x60d49c) */
#define HSCROLL_TEXT_W 0x90 /* its measured text width: V2.3's get_range (0x60d5cc) reads it at 0x60d654; V1.32's 0x94 */
#define WHEEL_FRESH_MS 1000 /* tick_gate's: the touch wheel's, which runs on the Q2 only */
/* Classic's Home Library list (navigation.c library_rows, 1.6.7): Classic is unported */
#define LOCALMUSIC_BG M1_UNPORTED
/* The return addresses two live playback.c hooks compare (1.6.7): View Queue's pick of the playing file keeps it
 * playing (ringnav_start_queue), and the skip past an unplayable file is no press (ringnav_change). V2.3's View
 * Queue is its queue dialog, whose row click (0x47a570) reaches its one jalr start_playqueue (0x47a6d8) from both
 * paths. on_wm_timer_dialogresponse's skip (0x4d0044) goes to that dialog's jalr (0x4cfbbc) with next_music in
 * $t9, which tail-branches to change_music with ra restored. */
#define VIEW_QUEUE_RET 0x47a6e0
#define UNPLAYABLE_NEXT_RET 0x4cfbc4
/* ringnav_player_start's callers (1.6.7): playing_page_init's jalr start_player (0x53ee98), past its class 0xff
 * skip, and the album page's play (0x527a04), which stays on its page. V2.3 has no localmusic_albuminfo_page:
 * its other two callers are SyncLink's startPlayFolderSong and startPlayClassSong. */
#define PAGE_PICK_RET 0x53eea0
#define ALBUM_PLAY_RET 0x527a0c
#define ALBUMINFO_PLAY_RET M1_UNPORTED
#define LYRIC_PUSH_DETENTS 2
#define LYRIC_PUSH_MS 1000
#define DRIFT_ZOOM_PCT 110
#define DRIFT_X_MS 20000
#define DRIFT_Y_MS 26000
#define DRIFT_TICK_MS 200
#define DRIFT_MAX_STEP_MS 500
/* Split's pan (4.5): a cover whose zoomed fit passes four of the M1's panels (4 x 320 x 200, home_tex's calloc of
 * a megabyte) stays still, as the Q2's four of its own. */
#define DRIFT_TEXELS 256000
/* The screen glass is square (CORNER_R 0), so nothing keeps clear of a rounded corner. */
#define GLASS_R 0
#define GLASS_SLACK 4
#define BC_TITLE_PAD 12 /* the song name's inset from the art's sides */
#define HOME_FULL_CHEVRON_SHIFT 10
/* The confirm pop-up (4.7, tools/m1plus_ipod.py confirm_dialog): Cancel and OK rows from CONFIRM_TOP, under V2.3's
 * prompts and Delete File's check (all end by y 106); the prompt at CONFIRM_PROMPT_PX, the Q2's 24 at 375 px. */
#define CONFIRM_TOP 112
#define CONFIRM_PROMPT_PX 22
/* The default children layouter's vtable ("default", 8 words: the layout at [2]), which compact_set_row_layout
 * copies for the library rows (ipod-ui 4.4). */
#define DEFAULT_LAYOUT_VTABLE 0x908fb4
/* V2.3's list_view layouter (children_layouter_list_view_create, 0x60f99c): its vtable 0x908e30's layout slot,
 * which patch_code points at ipod_list_layout, and the layout it held (ipod-ui 4.3). */
#define LIST_VIEW_LAYOUT 0x60edb0
#define LIST_VIEW_LAYOUT_SLOT 0x908e38
/* style_get_color's bal style_get_gradient (0x65e248) returns here (4.1). */
#define STYLE_COLOR_GRADIENT_RET 0x65e250
/* V2.3 has no long Return (HOLD_RETURN is Q2 only): the latch is a byte of the payload's own, which Previous's hold
 * (hold_previous, ipod-ui 4.4) arms and its release clears (m1plus_nav_knob.inc). */
extern unsigned char m1_return_latch;
#define RETURN_RELEASE_LATCH ((unsigned)&m1_return_latch)
/* Enlarged Album Art's countdown (4.6): V2.3's big cover is unported, so ringnav_sleep's reset goes to a
 * byte of the payload's own that nothing reads. */
/* Enlarged Art's countdown: V2.3's word, which Now Playing's 500 ms timer takes down while a song plays there
 * (playing_choiceshowpage 0x53ecd4); at 0 it opens bigcover_page and sets it back to BC_IDLE_FULL (0x53ecf4), 10 s. */
#define BC_IDLE 0x981350
#define BC_IDLE_T int
#define BC_IDLE_FULL 20
/* V2.3's queue: Now Playing's More opens it (0x53cd4c); V1.32's playerqueue_page isn't V2.3's, so a hold menu's
 * View Queue off Shuffle opens this too. */
#define STOCK_QUEUE_DIALOG "dialog/playqueue_dialog"
/* Tidal's saved login, a string in theTidal (0xa44 bytes) that tidal_tidal_main_init (0x4ba564) tests before it builds
 * its page under its login page (m1_tidal_login, CALL_SITES TIDAL_LOGIN). */
#define TIDAL_SAVED_LOGIN 0x929
/* Night Shift (nightshift.c): the screen's lcd_mem, BGRA8888, laid out as V1.32's (V2.3's lcd_mem create @0x69d490
 * and lcd_begin_frame @0x65bd28 store the same fields at the same offsets; test/m1plus/build.py). demo's tk_init is
 * 320 x 480, the panel's own portrait, so the buffer is 320 x 480 (LCD_LINE_LENGTH = 4 x LCD_W). */
#define LCD_END_FRAME 0x7c   /* lcd_end_frame @0x65c3d8 calls it */
#define LCD_W 0xb0
#define LCD_H 0xb4
#define LCD_DRAW_MODE 0xcc   /* lcd_begin_frame @0x65bd28 */
#define LCD_DRAW_NORMAL 0    /* 1 a window animation's */
#define LCD_DIRTY 0xf8       /* the frame's rect, x y w h; lcd_begin_frame sets it */
#define LCD_OFFLINE_FB 0x110 /* the buffer drawn into */
#define LCD_LINE_LENGTH 0x124
#define LCD_GLOBAL_ALPHA 0xe4 /* a byte, lcd_mem_draw_glyph @0x69dab8 reads it */
#define LCD_FORMAT 0x128
/* AWTK's BITMAP_FMT_BGRA8888, V2.3's too (bitmap_t's format above): Cover Flow's frames since 1.8.1 (opaque_frame),
 * filled BGRA (bgra) for the Q2's screen, so the M1's must say so or they draw with no format */
#define LCD_BGRA8888 3
/* The state record and S90play's crash log (1.6.1) run on M1: /mnt/data is V2.3's writable UBIFS. The hardware
 * watchdog (1.6.2) runs on every M1 build (2.9; navigation.c wdt_poll): V2.3 ships the Q2's soc_watchdog.ko and
 * libhardware2.so byte for byte, and nothing of its own opens /dev/jz_watchdog. */
#define WDT_MS 60000
#define WDT_LONG_MS 900000
/* The stall record (1.7.1; navigation.c stall_step), upstream's tunables: its thread runs with the watchdog. */
#define STALL_POLL_MS 5000
#define STALL_MS 20000
#define STALL_AGAIN_MS 45000
/* ffmpeg's time (1.9.2; offsets.inc, docs/internals.md#coverflow), upstream's tunables: the M1 runs the same shared
 * ffmpeg callers (covers, the boot logo, Spotify's art). */
#define FF_WAIT_MS 10000
#define FF_GRACE_MS 1000
#define UI_FF_WAIT_MS 3000

#define W_ASTYLE 0x60 /* widget_update_style reads it at 0x66a994 */
#define ALIGN_H_LEFT 2 /* stock's align_h_t, in a style's text_align_h */
#define TABLE_LOAD_DATA M1_UNPORTED
#define SLANT_FAR 224
#define SLANT_REFLECT_A 84
#define SLANT_REFLECT_PCT 22
#define NP_BAR_IPOD M1_UNPORTED
#define SCRUB_REFLECT_A 38
#define SCRUB_REFLECT_ROWS 6
#define NP_IPOD_TIME_PX 21
#define NP_IPOD_TIME_H 21 /* the times' box over the bar's rows, as near centred as an odd box goes */
#define NP_IPOD_TIME_W1 35
#define NP_IPOD_TIME_W2 43
#define NP_IPOD_TIME_W 56
#define NP_IPOD_TIME_GAP 8
#define NP_SCRUB_MARK 8 /* the scrub's diamond: 17 rows, one in from the bar's top line, two from its foot */
#define NP_IPOD_ART M1_UNPORTED
#define NP_IPOD_ART_Y M1_UNPORTED
#define NP_IPOD_ART_DROP M1_UNPORTED
#define NP_IPOD_TEXT_X M1_UNPORTED
#define NP_IPOD_TEXT_Y M1_UNPORTED
#define NP_IPOD_FAV_X M1_UNPORTED
#define NP_IPOD_FAV_Y M1_UNPORTED
#define NP_IPOD_BAR_X M1_UNPORTED
#define NP_IPOD_BAR_Y M1_UNPORTED
/* Classic's swipe up from Quick Settings' slider (quick_swipe, classic_pages() only): Classic is unported */
#define QS_SWIPE_STOCK M1_UNPORTED
#define QS_SWIPE_Y M1_UNPORTED
/* 1.8.1: upstream's tunables, as offsets.inc's */
#define DARK_TURN_MS 500
#define QS_HOLD_MS 1000
#define VOL_PCT_PX 20 /* Classic's volume percentage: Classic is unported */
#define REC_YEAR REC_CUE_END /* a Year ranking row's year (coverflow.c), matched, never played */
/* 1.8.1: Shut Down?'s touch held below stock's pull band: V2.3's on_wm_tsmove_fun opens the pull-down for a touch
 * that began above y 81 (pressdown_y, 0x4cdad0; test/m1plus/build.py), QUICK_EDGE_PX's slti */
#define QS_PULL_Y 81
/* idle_info_t.ctx: dialog_modal's queued close (system.c dialog_close) reads its dialog there; V2.3's idle_info_create
 * keeps on_idle at 0x20 and ctx at 0x24 (test/m1plus/build.py DIALOG_CLOSE) */
#define IDLE_CTX 0x24
#define STREAM_BG M1_UNPORTED
#define GLIDE_MS 300 /* a remembered row's recall glide */
#define HOME_SLIDE_MS 200 /* Cover Flow's and the carousel's wheel step */
#define HOME_FAST_SLIDE_MS 120 /* ... and within HOME_FAST_WINDOW_MS of the last */
/* V2.3's hscroll_label_t (its setters and timer, 0x60d450 to 0x60dc28; test/m1plus/build.py): V1.32's layout, with no
 * delay of its own (m1plus_nav_marquee.inc holds the start) and the speed, offset and timer 4, 4 and 12 bytes lower */
#define HSCROLL_LOOP 0x7a  /* a char: a pass ends on its lull and starts again (0x60db54) */
#define HSCROLL_YOYO 0x7b  /* a char: it scrolls back instead of snapping (0x60db78) */
#define HSCROLL_DELAY M1_UNPORTED
#define HSCROLL_SPEED 0x88 /* a float, px per ms; 0 runs a pass in its duration (hscroll_label_set_speed) */
#define HSCROLL_XOFFSET 0x8c /* hscroll_label_set_xoffset (0x60d328): 0 before the first step */
#define HSCROLL_TIMER 0x98 /* its running timer's id; 0 stopped (hscroll_label_start) */
#define HSCROLL_PACE 0x3d4ccccd
#define TIMER_CTX 0x24 /* timer_info_t.ctx: V2.3's timer_info_create sets on_timer at 0x20, ctx at 0x24 */
#define IMAGE_DRAW_FILL M1_UNPORTED
#define BAR_MAX M1_UNPORTED
#define EASE_FOLLOW 24 /* past AWTK's 24: coverflow.c's follow, never handed to easing_get */
#define PL_RENAME_ROW M1_UNPORTED_ADDR
#define PLAYLIST_KEYUP_ADDR M1_UNPORTED_ADDR /* V2.3's playlist_page binds no key-up; Classic is unported */
#define ARTIST_TITLE M1_UNPORTED_ADDR
#define G_ALLSELECT_FLAG M1_UNPORTED_ADDR
#define PLAYMORE_INTO_FIRST M1_UNPORTED
#define PLAYMORE_INTO_LAST M1_UNPORTED
#define SCAN_WHOLE M1_UNPORTED_ADDR
#define CF_GREY_BOLD 0xff8a8a8a /* Classic Light's dark half */
#define CF_BOUNCE 5 /* an artist's last album: a step past kicks it 1/5 of a stride, then back */
#define CF_ANGLE 60   /* a side cover's turn, degrees */
#define CF_HORIZON 50 /* % down the cover its centre sits on the shared horizon */
#define CF_THIRD 1    /* 1: the third out stays, gone half a step past it */

/* 2.0.0's names the shared code the M1 builds uses */
#define SHUTDOWN_TIMES 10 /* system.c's tables' size: Auto-shutdown's added times are unported (setsavepower_time), and V2.3's Standby page keeps its own four */
#define PLAYMORE_QUEUE M1_UNPORTED
/* Centred Now Playing (np_centred.c) is unported: np_bar.c's tables name its boxes */
#define NP_CENT_TIME_W1 M1_UNPORTED
#define NP_CENT_TIME_W2 M1_UNPORTED
#define NP_CENT_TIME_W M1_UNPORTED
#define NP_CENT_BAR_X M1_UNPORTED
#define NP_CENT_TRACK M1_UNPORTED
#define NP_CENT_PCT_PX M1_UNPORTED
#define NP_CENT_ART 160 /* coverflow_render.c cf_pixels' largest square: Cover Flow's texture (ART_SIZE), the only one the M1 decodes */
#define NP_CENT_ART_Y M1_UNPORTED
#define STB_INFO M1_UNPORTED /* theme_fonts.c picked_face: a store theme's fonts, never loaded on the M1 */
#define DARK_PLAY_SLEEP_MS 1000
#define NP_ICON_PAD 0 /* Source and station Now Playing heart */

/* Now Playing's third page (theme_engine.c np_page) is Centred 1.x, V2.3's as stock lays it out, and
 * its setting Left, Centred or 1.x (NP_1X): the Q2's switches are unported */
#define M1_CD_RIP_DIR 0x530ec8u /* the rip thread's output folder helper (m1plus_cd_rip.c) */
#define M1_CD_DTITLE 0xa130d8u  /* gnudb's DTITLE of the disc parseCdInfo reads */
#define M1_CD_KEY_VALUE 0x4f1b40u /* extractKeyValue, a gnudb line's key and value */
#define NP_PAGE_BAR "playing_page_original"
#define NP_LAYOUTS 3
#define DLNA_START_GOT 0xa0780c  /* demo's GOT entry for startRenderer (m1plus_dlna.c) */
#define DLNA_START_STUB 0x747b20 /* and its lazy stub, the entry's value until the first call */
#define DLNA_LIB_START 0x102ee0  /* startRenderer in V2.3's libdmr_notqplay.so */
#define DLNA_LIB_STOP 0x3d0d68   /* and the byte its receiver thread stops on */
