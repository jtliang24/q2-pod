/* M1 Plus: the Library and Streaming entry pages, Home's Library and Streaming rows. patch/home.c
 * includes this beside Home's Library and Streaming (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* The close of the pages below (page_open): navigation.c's page_closed is its own file's. */
static int m1_home_closed(void *ctx, event_t *event) {
    if (ctx == st.lib_page) st.lib_page = 0;
    if (ctx == st.stream_page) st.stream_page = 0;
    return 0;
}
/* V2.3 has neither page: its Home grid held the library's categories and its services as cards. The
 * iPod Home (docs/m1plus-ipod-ui.md 4.5) opens the Library, upstream's rows in its order with
 * V2.3's own categories and maintenance, and Streaming, V2.3's native services with the payload's.
 */
/* Tag a service row so Configuration updates the page beneath it immediately. */
static void m1_svc_row(void *row, int i, char *hide) {
    prop(row, SVC_PROP, i + 1);
    if (svc_find(hide, i)) widget_set_visible(row, 0, 0);
}
/* Bind the native dispatcher with the row as its context: its only widget read is the name
 * (0x5357a4), parsed as a native Home id. Albums builds its own {class, record} context. The ids
 * index V2.3's Home table (get_homemenu_showinfo, 0x980fd0): 1 tidal, 2 sset_updatemusic,
 * 3 mymusic, 5 album, 6 songer, 7 genre, 8 composer, 9 hr, 11 many, 12 recent, 13 recentadd,
 * 14 playlist, 15 cdripper. The dispatcher checks the network for 1. Id 0, HiFi Music, has no
 * row: upstream has none, and V2.3's Home dropped it (HOMEMENU's default starts at 1). */
static int m1_tidal_row(void *ctx, event_t *event);
static void m1_native_row(void *view, const char *icon, const char *name, const char *title) {
    void *row = library_row(view, icon, 0, 0, title, 1);
    image_set_draw_type(widget_get_child(row, 0), IMAGE_DRAW_SCALE_DOWN);
    widget_set_name(row, name);
    widget_on(row, EVT_CLICK, tk_strcmp(name, "1") ? m1_home_click : m1_tidal_row, row);
}

/* Tidal's main page with no session opens its login page from its init (tidal_tidal_main_init's
 * navigator_to, 0x4bb548, CALL_SITES TIDAL_LOGIN). With a saved login it builds itself under the
 * login and stays; without one it returns unbuilt, so the login takes its place: the login's Back
 * (navigator_back, LOGIN_BACK) then returns to Streaming, not to an empty page. */
int m1_tidal_login(const char *name) {
    return theTidal[TIDAL_SAVED_LOGIN] ? navigator_to(name) : navigator_replace(name);
}

/* The login page's timer starts its device-code request detached and polls the handle with
 * pthread_kill(t, 0) until ESRCH (CALL_SITES LOGIN_POLL). A detached thread's handle goes with the
 * thread, so the poll after a request that ended read freed memory. The request runs through
 * login_request, which marks its end; m1_login_alive answers from that mark, by generation, so an
 * older request that ends late never marks the newer one done. */
static struct {
    void *(*fn)(void *);
    unsigned long thread;
    int gen, ended;
} login;
static void *login_request(void *gen) {
    login.fn(0); /* userRequestUriThd, whose argument is 0 (pinned) */
    if ((int)(long)gen == __atomic_load_n(&login.gen, __ATOMIC_ACQUIRE))
        __atomic_store_n(&login.ended, (int)(long)gen, __ATOMIC_RELEASE);
    return 0;
}
int m1_login_request(unsigned long *t, const void *attr, void *(*fn)(void *), void *arg) {
    (void)arg;
    login.fn = fn;
    int gen = login.gen + 1;
    __atomic_store_n(&login.gen, gen, __ATOMIC_RELEASE);
    int err = pthread_create(t, attr, login_request, (void *)(long)gen);
    login.thread = err ? 0 : *t;
    return err;
}
int m1_login_alive(unsigned long t, int sig) {
    (void)sig;
    return t && t == login.thread && __atomic_load_n(&login.ended, __ATOMIC_ACQUIRE) != login.gen
               ? 0
               : 3; /* ESRCH */
}

/* Streaming's Tidal row. V2.3's dispatcher checks the link once, so with Smart Wi-Fi bringing the
 * radio back the press waits for it (smart_hold); the row is found again when it runs. */
static int m1_tidal_row(void *ctx, event_t *event) {
    if (smart_hold(m1_tidal_row, 0, "streaming_page")) return 0;
    widget_t *row = st.stream_page ? widget_lookup(st.stream_page, "1", 1) : (void *)0;
    return row ? m1_home_click(row, event) : 0;
}

/* Smart Wi-Fi's radio comes back first, as the Q2's Streaming has it (home.c ringnav_stream). */
int streaming_open(void *ctx, event_t *event) {
    if (st.stream_page ||
        !(st.stream_page = page_open("streaming_page", m1_home_closed, page_keyup)))
        return 0;
    smart_wake();
    int apps = st.svc_n = addon_scan();
    char hide[SVC_HIDE];
    svc_hidden(hide);
    void *view = page_list(st.stream_page, st.stream_page, 0, tr("Streaming"), 4 + apps, LIB_PITCH);
    widget_set_name(view, "scroll_view_streamsset");
    /* Native Tidal had no visibility switch; retain that behavior and all existing service ids. */
    m1_native_row(view, "tidal", "1", "Tidal");
    for (int k = 0; k < apps;
         ++k) { /* the card apps on the card (addon.c), as Streaming lists them */
        /* each with its own icon (addon_icon): its 40 px icon-40.png 1:1, else its icon.png scaled
         * down to the row's 40 px, else stream_app; the row holds its app's slot (addon_slot), as
         * home.c ringnav_stream's */
        void *row = library_row(view, addon_icon(k), addon_open, (void *)(long)addon_slot(k),
                                addon_name(k), 1);
        image_set_draw_type(widget_get_child(row, 0), IMAGE_DRAW_SCALE_DOWN);
        m1_svc_row(row, k + 1, hide);
    }
    void *kept = library_row(view, "tidal", tidal_downloads, 0, tr("Tidal Downloads"), 1);
    image_set_draw_type(widget_get_child(kept, 0), IMAGE_DRAW_SCALE_DOWN);
    m1_svc_row(kept, st.svc_n + 1, hide);
    m1_svc_row(library_row(view, "stream_airplay", to_page, (void *)"systemset/netservice_page",
                           "AirPlay", 1),
               st.svc_n + SVC_FIXED - 1, hide);
    library_row(view, "row_stream_config", stream_config, 0, tr("Configuration"), 1);
    return 0;
}

/* The update row's name, and its scan dialog's title (status_bar.c bar_title_of): a pack's line
 * for this name, else for stock's Update Library, which upstream's row is. */
const char *m1_update_name(void) {
    const char *update = tr("Update Local Music"), *library = tr("Update Library");
    return strcmp(update, "Update Local Music") || !strcmp(library, "Update Library") ? update
                                                                                      : library;
}

int library_page_open(void *ctx, event_t *event) {
    (void)ctx;
    (void)event;
    if (st.lib_page || !(st.lib_page = page_open("library_page", m1_home_closed, page_keyup)))
        return 0;
    static const char *const icons[] = { "local_podcasts", "local_audiobooks" };
    char path[sizeof st.media_root];
    /* Apps shows while it lists an app (addon_apps_sync, as the page comes back on top or an App
     * Store job ends) */
    int media[AUDIOBOOKS], scrobbles = !pod_value(POD_HIDE_SCROBBLES) && scrobble_ready(0),
                           apps = !pod_value(POD_HIDE_APPS), store = !pod_value(POD_HIDE_STORE),
                           games = !pod_value(POD_HIDE_GAMES);
    /* 9 rows are always there; these show unless Show in Library hides them */
    int libs = apps || games ? addon_libs() : 0,
        n = 9 + scrobbles + (apps && libs > 0) + (games && addon_games_last() > 0) + store;
    n += !pod_value(POD_HIDE_GENRES) + !pod_value(POD_HIDE_ERA) + !pod_value(POD_HIDE_FAV) +
         !pod_value(POD_HIDE_RATINGS) + !pod_value(POD_HIDE_ADDED) + !pod_value(POD_HIDE_RECENT) +
         !pod_value(POD_HIDE_PLAYED) + !pod_value(POD_HIDE_HIRES) + !pod_value(POD_HIDE_LONG);
    for (int k = 0; k < AUDIOBOOKS; k++)
        n += media[k] = !pod_value(POD_HIDE_PODCASTS + k) && media_find(k + 1, path);
    void *view = page_list(st.lib_page, st.lib_page, 0, tr("Library"), n, LIB_PITCH);
    /* what pulling the list down opens, for the knob (home.c ringnav_localmusic) */
    library_row(view, "navbar_search", stock_search, 0, tr("Search"), 1);
    library_row(view, "local_shuffle", shuffle_menu, 0, tr("Shuffle"), 1);
    m1_native_row(view, "songer", "6", tr("Artists"));
    m1_native_row(view, "album", "5", tr("Albums"));
    m1_native_row(view, "songsort", "3", tr("All Songs"));
    if (!pod_value(POD_HIDE_GENRES)) m1_native_row(view, "genre", "7", tr("Genres"));
    if (!pod_value(POD_HIDE_ERA)) library_row(view, "local_era", era_menu, 0, tr("Era"), 1);
    m1_native_row(view, "playlist", "14", tr("Playlists"));
    /* V2.3's My Fav list, as Home's Shortcut opens it */
    if (!pod_value(POD_HIDE_FAV)) m1_native_row(view, "local_fav", "10", tr("Favourites"));
    if (!pod_value(POD_HIDE_RATINGS))
        library_row(view, "local_fav", ratings_menu, 0, tr("Ratings"), 1);
    if (!pod_value(POD_HIDE_ADDED)) {
        if (pod_value(POD_ADDED_ALBUMS)) {
            void *row =
                library_row(view, "recentadd", added_albums_open, 0, tr("Recently Added"), 1);
            image_set_draw_type(widget_get_child(row, 0), IMAGE_DRAW_SCALE_DOWN);
        } else
            m1_native_row(view, "recentadd", "13", tr("Recently Added"));
    }
    if (!pod_value(POD_HIDE_RECENT)) m1_native_row(view, "recent", "12", tr("Recently Played"));
    if (!pod_value(POD_HIDE_PLAYED))
        library_row(view, "local_frequentplay", most_played, 0, tr("Most Played"), 1);
    /* no Frequent (V2.3's "many", 11): Most Played is its list, from every listen (upstream 1.7.3,
     * home.c) */
    if (!pod_value(POD_HIDE_HIRES)) { /* hires.c, in place of V2.3's list of songs (9) */
        void *row = library_row(view, "hr", hires_open, 0, tr("Hi-Res"), 1);
        image_set_draw_type(widget_get_child(row, 0), IMAGE_DRAW_SCALE_DOWN);
    }
    if (!pod_value(POD_HIDE_LONG))
        library_row(view, "local_longsongs", long_songs, 0, tr("Long Songs"), 1);
    for (int k = 0; k < AUDIOBOOKS; k++)
        if (media[k])
            library_row(view, icons[k], media_click, (void *)(long)(k + 1), tr(MEDIA[k]), 1);
    /* after the card's other media, as upstream's Library has them (1.8.9, home.c
     * ringnav_localmusic): Apps, the card apps whose q2app says row=library on a page of their own
     * (addon.c addon_apps), in local_apps (the card app's disc, at 40 px); Games opens the
     * card-game chooser. App Store, from System settings, uses local_store (V2.3's Update icon, as
     * it had there). Each unless Appearance hides it. */
    if (apps) {
        void *row = library_row(view, "local_apps", addon_apps, 0, tr("Apps"), 1);
        widget_set_name(row, "library_apps");
        widget_set_visible(row, libs > 0, 0);
    }
    if (games) {
        void *row = library_row(view, "local_games", games_open, 0, tr("Games"), 1);
        widget_set_name(row, "library_games");
        widget_set_visible(row, addon_games_last() > 0, 0);
    }
    if (apps || games) widget_on(st.lib_page, EVT_WINDOW_FOREGROUND, addon_apps_sync, st.lib_page);
    if (store) library_row(view, "local_store", shelf_open, 0, tr("App Store"), 1);
    m1_native_row(view, "composer", "8", tr("Composers"));
    if (scrobbles)
        library_row(view, "local_scrobble", upload_scrobbles, 0, tr("Upload Scrobbles"), 0);
    /* Maintenance last, as upstream's Update Local Music: V2.3's CD ripper card (the USB host for
     * the drive) first. */
    m1_native_row(view, "cdripper", "15", tr("CD Ripper"));
    m1_native_row(view, "sset_updatemusic", "2", m1_update_name());
    return 0;
}
/* No trailing dots on a playlist row (navigation.c more_image, the Q2's qm_hold, 1.3.8): they open
 * playlistsmore_page, which V2.3 doesn't have; the M1's hold opens the hold menu, whose More… is
 * the editor (m1plus_nav_playlist_hold.inc). */
#endif
