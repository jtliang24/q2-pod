/* The names the M1 Plus port adds to the shared C files, at the Q2's values: patch/offsets.inc
 * includes this after upstream's own names. Each is V1.39's, or an upstream literal the shared code
 * now names; patch/m1plus_offsets.inc gives V2.3's. */
#define UI_W 375
#define CHOICE_CHECK "select" /* a CHOICE picker's checked option's image */
#define TZ_ROW 1 /* Time zone's first zone row (timezone_row's i): row 0 is Automatic */
#define TICK_COLUMN 81 /* Scan Folders' row click's slti: a tap left of it ticks, past it opens */
#define UI_H 320
#define BOTTOM 290
#define STATUS_H 30 /* the status bar: BOTTOM is UI_H - STATUS_H */
#define CORNER_R 80
#define STATUS_MARGIN 52
#define BAR_CORNER_R 76
#define W_CHILDREN 0x5c
#define W_VT 0x74
#define EVT_POINTER_UP 0x103
/* A press as the input thread queues it for window_manager_dispatch_input_event (tslib_run: 0xff
 * on the first sample with pressure, then 0x101 moves, 0x103 on release; V2.3 0x63b834); the wm
 * turns it into EVT_POINTER_DOWN for widgets. */
#define EVT_INPUT_POINTER_DOWN 0xff
#define EVT_INPUT_POINTER_MOVE 0x101
/* The stock settings lists the payload adds rows to, and the icons its rows borrow (each in the
 * firmware's UI assets and images; tools/build.py checks them against the rootfs). V2.3 names its
 * lists <page>_scrollview, and its 40 px settings icons pset_ and sset_. */
#define VIEW_ABOUT "scroll_view_about"
#define VIEW_SYSSET "scroll_view_sysset"
#define VIEW_POWER "scroll_view_powermanager"
#define VIEW_DISPLAY "scroll_view_display"
#define VIEW_PLAYSET "scroll_view_playset"
#define VIEW_BLUETOOTH "scroll_view_bluetooth"
/* System Update (netupdate.c ringnav_fwupdate): stock's list of two rows, a row's button (its first
 * child, the label inside), and how stock's click passes the second by: renamed "2", which its atoi
 * of the name skips. */
#define VIEW_FWUPDATE "scroll_view_fwupdate"
#define FWUPDATE_BUTTON(row) widget_get_child(row, 0)
#define FWUPDATE_TAKE(button, win) widget_set_name(button, "2")
/* Network Update (netupdate.c): the release's asset, the card's file that TF card update flashes, and
 * the room a download of size bytes needs on the card beside SH_RESERVE: the tar, and stock's
 * unpacking of it beside it. */
#define NU_ASSET "update.tar"
#define NU_FILE "/mnt/mmc/update.tar"
#define NU_ROOM(size) (2ull * (size))
#define BT_ROW_H 78
#define ICON_CHARGE "usb_chargeswitch"
#define DAC_CHARGE_SECTION "PLAYSET" /* stock's USB DAC charging choice (usb_charge.c) */
#define DAC_CHARGE_KEY "USBDAC_CHARGE"
#define DAC_CHARGE_DEFAULT 0 /* turned Off once (usb_charge.c dac_default) */
#define ICON_POWER "system_powermanager"
#define BOOT_ICON ICON_POWER /* Boot to's row (navigation.c boot_row) */
#define STR_CARMODE "system_carmode" /* In-Vehicle Mode's label, stock's string */
#define ICON_KEYLOCK "system_keylock"
#define ICON_DISPLAY "system_display"
#define ICON_COVERMODE "playset_covermode"
#define ICON_KEYTONE "system_keytone" /* Click With Headphones' row (System settings, 1.6.3) */
#define ICON_FOLDERJUMP "playset_folderjump"
#define ICON_MEMPLAY "playset_memplay" /* Resume Songs' row */
#define ICON_BALANCE "playset_balance" /* Mono Audio's row */
#define ICON_GAPLESS "playset_gapless"
#define ICON_DSDOUTPUT "playset_dsdoutput" /* MQA's row */
/* The payload's own widgets' styles: V1.32's, or V2.3's nearest of the same widget type, colour,
 * size and alignment (V2.3 has no centred 18 px label, no right-aligned 20 px scrolling label: their
 * nearest are 20 px and 16 px). */
#define STYLE_LISTITEM_BLACK "s_listitem_black"
#define STYLE_BTN_LISTITEM "s_btn_listitem"
#define STYLE_LABEL_WHITE18C "s_label_white18c"
#define STYLE_LABEL_WHITE20C "s_label_white20c"
#define STYLE_LABEL_WHITE20L "s_label_white20l"
#define STYLE_SCRLABEL_WHITE16C "s_scrlabel_white16c" /* Now Playing's genre scroller (navigation.c genre_fill, 1.6.7) */
#define STYLE_SCRLABEL_WHITE20C "s_scrlabel_white20c"
#define STYLE_SCRLABEL_WHITE20L "s_scrlabel_white20l"
#define STYLE_SCRLABEL_WHITE20R "s_scrlabel_white20r"
#define STYLE_SCRLABEL_WHITE24L "s_scrlabel_white24l"
#define STYLE_SCRLABEL_WHITE24C "s_scrlabel_white24c" /* USB Storage's OK to Disconnect (usb_poll) */
#define EVT_WINDOW_FOREGROUND 0x12b
#define SPOT_TITLE_Y (SPOT_ART_Y + 41)
#define SPOT_ARTIST_Y (SPOT_ART_Y + 75)
#define SPOT_ALBUM_Y (SPOT_ART_Y + 103)
#define SPOT_HEART_X (UI_W - 72) /* local Now Playing's heart (tools/ipod.py img_fav) */
#define SPOT_HEART_Y (SPOT_ART_Y + SPOT_ART_PX - 50 + NP_ICON_PAD)
/* Now Playing's heart and its stock click, which toggles My Fav for the playing track (manage_myfav)
 * and the heart with it; playing_page_init binds it with the window. */
#define VIEW_FAV "img_fav"
/* Now Playing's, the big cover's and the volume dialog's other widgets, by the names the shared code looks up. */
#define NP_COLUMN_X 80 /* stock's column: its x and width, and its slide_view's height (Centred Now Playing's np_full) */
#define NP_COLUMN_W 225
#define NP_COLUMN_SLIDE_H 198
#define BC_IDLE_T signed char /* BC_IDLE's type */
#define VIEW_COVER "img_cover"
#define VIEW_BIGCOVER "img_bigcover"
#define VIEW_LYRIC "view_lyric"
#define VIEW_DOTS "slide_indicator1"
#define VIEW_MORE "img_more"
#define VIEW_VOL "slider_vol"
#define ICON_BIGCOVER "default_bigcover"
#define FAV_CLICK_ADDR 0x540488
#define ICON_FAV "play_fav"
#define ICON_UNFAV "play_unfav"
/* The playlist page's row click, which in add mode 2 (Now Playing's hold) adds the queue's selected
 * record, with the row as context. */
#define PLAYLIST_PICK_ADDR 0x4b49b0
/* playlist_page's Import button's click, in its toolbar or its tile row */
#define PLAYLIST_IMPORT_ADDR 0x4b5f88
#define PLAYLIST_REMOVE_TITLE Q2_PLAYLIST_REMOVE_TITLE
/* playlist_page's Return (bound with its window as context, 0x4b6194), which Classic's Playlists wraps (pl_keyup):
 * on_common_keyup, the shared one stock binds since V1.34 */
#define PLAYLIST_KEYUP_ADDR 0x4f2a24
/* Quick Settings' window (dialog_statusbar_dialog_init's), which navigation.c tells by name */
#define QUICK_NAME "statusbar_dialog"
/* Lock screen (lockscreen.c): the lock window's clock and battery, which Large lays out again. */
#define VIEW_LOCK_TIME "clock_time"
#define VIEW_LOCK_DATE "clock_date"
#define VIEW_LOCK_LEVEL "label_battery"
#define LOCK_CLOCK_Y 14
#define VIEW_LOCK_BATTERY "img_battery"
/* ... and its song's title and artist, which lockscreen.c lock_titles writes again on a song change */
#define VIEW_LOCK_TITLE "scrlabel_title"
#define VIEW_LOCK_ARTIST "scrlabel_artist"
/* The status bar's widgets by name, which navigation.c finds in system_bar (bar_state_sync) and whose layout tools/ipod.py
 * status_bar sets. No VIEW_ prefix: the M1's label_idle, label_eq and view_battery are added by its rewrite. */
#define STATUSW_BT "img_bt"
#define STATUSW_WIFI "img_wifi"
#define STATUSW_PCT "label_battery"
#define STATUSW_SLOT "view_battery"
#define STATUSW_ICON "img_battery"
#define STATUSW_IDLE "label_idle"
#define STATUSW_STATE "img_state"
#define STATUSW_EQ "label_eq"
#define STATUS_LOWCHARGE "bar_lowcharge" /* the battery icon's low image */
/* M1 Plus: a press held still this long on a library row opens its hold menu (ringnav_input). */
#define LONG_PRESS_MS 500
#define KEY_VOLUMEDOWN 221
#define KEY_VOLUMEUP 220
#define KEY_POWER 210
#define WM_KEY_SLEEP KEY_CENTER
#define ANIM_X_FROM 0x68
#define slide_stride(w) (slide_menu_item_width(w) + I(w, SLIDE_SPACER))
#define INITCONFIG_SPEED_RET 0x521b0c /* player_initconfig's mclSetPlaySpeed call returns here */
#define SORTSELECT_BACK "img_return"
#define SORTSELECT_VIEW "scroll_view"
#define VIEW_SORTSELECT_TITLE "scrlabel_title"
#define STYLE_SORTSELECT_ROW STYLE_LISTITEM_BLACK
#define STYLE_SORTSELECT_LABEL STYLE_SCRLABEL_WHITE24L
#define ICON_SORTSELECT_CHECK "select"
#define SORTSELECT_W UI_W
#define SORTSELECT_ROW 66
#define SORTSELECT_LABEL_X 30
#define SORTSELECT_CHOICE_W (UI_W - 65)
#define SORTSELECT_LABEL_W (UI_W - 109)
#define SORTSELECT_CHECK_X (UI_W - 35)
#define SORTSELECT_CHECK_W 24
#define VIEW_BOOTVOL_SWITCH "img_bootswitch" /* in view_navbar, after the title */
#define VIEW_BOOTVOL_SWITCH_ICON "img_bootswitch"
#define VIEW_BOOTVOL "view_bootvol"
#define VIEW_BOOTVOL_SLIDER "slider_bootvol"
#define VIEW_BOOTVOL_DEC "img_dec"
#define VIEW_BOOTVOL_ADD "img_add"
#define VIEW_BOOTVOL_VALUE "label_vol"
#define VIEW_KB_PAGES "panel" /* the T9 keyboard's pages (language.c language_keyboard) */
#define ICON_SWITCH_ON "switch_on"
#define ICON_SWITCH_OFF "switch_off"
#define GAPLESS_SW "img_gapless7" /* Playback's Gapless switch (crossfade.c GAP_SW): row 7's */
#define BT_PAIRLIST 0xa51cc0 /* stock pdeq_btpairlist */
#define BTLINKMAC 0xa51d18 /* readBtLinkMac's buffer: the saved device a link thread connects (headset.c) */
#define BT_STATUS_CB 0x4ffb80 /* openBluetooth's btctl_device_status_callback */
#define BT_PROMPT_CB 0x4fd720 /* openBluetooth's btctl_set_prompt_callback */
#define LYRIC_ROW_BUILDER 0x53f19c /* Now Playing's lyric rows, from the page's refresh (LYRIC_ROWS) */
/* The hold menu's Go to: Album's page (hidden while one is open) and whether Go to Artist's is open */
#define GOTO_ALBUM_PAGE "playerjumpinfo_page"
/* Update Local Music's dialog (durations.c), and Scan Folders' scan's (scan_folders.c) */
#define SCAN_DIALOG "updatemusic_dialog"
#define VIEW_UPDATEMUSIC "scroll_view" /* Update Library's rows (library_scan.c) */
#define VIEW_ALBUMS "table_client" /* album_page's rows (album_sort.c) */
#define GOTO_ARTIST_SHOWN navigator_window_is_exist("artistinfo_page")
#define PLE_TICK_X 340 /* the playlist editor's tick on an Add Songs row (ple_tick), PLE_ROW_H tall */
#define PLE_ROW_H 48
/* ple_mutate's temporary id, above every playlist id; no row at the top id */
#define PLE_TEMP_ID_SQL                                                                                \
    "select max(100,ifnull(max(id),100))+1 from playlist "                                             \
    "having max(100,ifnull(max(id),100))<2147483647"
#define QR_NO_WIFI "Connect the Q2 to Wi-Fi" /* a card app's QR page, without an address (addon.c) */
/* The byte a queue start sets so Now Playing redraws (V2.3's stock row click does); 0: upstream sets none */
#define FORCE_REFRESH 0
#define SCREENSAVER_REFRESH 0 /* and the lock window's, which a skip sets with it */
#define TOO_LONG_PLAY "Too long to play on the Q2: split it into parts" /* an MP4 over the player's limit (playback.c) */
#define TOO_LONG_CHAPTERS "Too long to read chapters on the Q2" /* a book's chapter list (navigation.c) */
#define VIS_H 186
/* tidal_start: the register mcl_tidalStartPlayer's caller keeps its song id in (patch/tidal.c) */
#define TIDAL_ID_REG "$s2"

/* The CUE parser's in-place charset converter, native to this firmware. */
#define CUE_CONVERT_ADDR 0x5d37ec
/* playback.c's return addresses (1.6.7): View Queue's row, past its bounds checks (ringnav_start_queue), and
 * on_wm_timer_dialog's skip past a file it can't play (ringnav_change) */
#define VIEW_QUEUE_RET 0x53e818 /* playerqueue_row_on_click: View Queue's row, past its checks */
#define UNPLAYABLE_NEXT_RET 0x4f5564
/* ringnav_player_start's (1.6.7): picks of the playing file from these play on, or open Now Playing */
#define PAGE_PICK_RET 0x542034  /* playing_page_init, which opens Now Playing itself */
#define ALBUM_PLAY_RET 0x4a9930 /* the album page's play (0x4a9830), which stays on its page */
#define ALBUMINFO_PLAY_RET 0x4ac178 /* a song list's Play All (localmusic_songs_play_all) */

#define NP_KEY_LONG 0xa544c0 /* stock: Now Playing's side-button long press (0x53eff0) */

#define M1_BACK_W 48 /* M1-only page title clearance, unused on Q2 */

/* Now Playing's third page (theme_engine.c np_page) and its setting's values */
#define NP_PAGE_BAR "playing_page_bar"
#define NP_LAYOUTS NP_CHOICES
