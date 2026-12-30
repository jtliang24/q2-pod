/* M1 Plus: Playback settings' rows again after V2.3's rebuild. patch/navigation.c includes this
 * where it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* Playback settings in upstream 2.0.7's pages (settings.c ringnav_audioset), by role: the main
 * list, then a page for each group, which opens stock's page again (playset_open) with only its own
 * of V2.3's rows. V2.3's rows go by their icons; its click reads a row's name, its index in
 * playsetMenu, so the rows left keep theirs. Digital Output is V2.3's alone and MQA the M1's: both
 * are on Audio Output. Enlarged Album Art is on no page here: it is Appearance's Now Playing
 * page's (m1plus_nav_display.c). */
void mqa_row(void *label); /* m1plus_mqa.c: upstream dropped MQA at 1.8.1 */
int mqa_click(void *ctx, event_t *event);
#define ICON_FOLDERCOVER                                                                           \
    "playset_foldercover" /* V2.3's Folder Album Cover row (foldercover_flag, PLAYSET FOLDERCOVER) \
                           */
/* V2.3's rows, each page's in its order */
static const struct {
    const char *icon;
    int page;
} playset_rows[] = {
    { "pset_playmode", PLAY_MAIN },   { "pset_eq", PLAY_MAIN },
    { ICON_GAPLESS, PLAY_MAIN },      { ICON_MEMPLAY, PLAY_RESUME },
    { ICON_FOLDERJUMP, PLAY_RESUME }, /* Folder Skip */
    { "pset_maxvol", PLAY_VOLUME },   { "pset_bootvol", PLAY_VOLUME },
    { "pset_gain", PLAY_VOLUME },     { "pset_replaygain", PLAY_VOLUME },
    { ICON_BALANCE, PLAY_CHANNELS },  { "pset_filter", PLAY_OUTPUT },
    { ICON_DSDOUTPUT, PLAY_OUTPUT },  { "pset_usbaudiovol", PLAY_OUTPUT },
    { "pset_digital", PLAY_OUTPUT },  { ICON_FOLDERCOVER, PLAY_LIBRARY },
};
static const struct {
    const char *title, *icon;
} playset_groups[] = {
    [PLAY_RESUME] = { N_("Resume & Skip"), ICON_MEMPLAY },
    [PLAY_VOLUME] = { N_("Volume"), "pset_maxvol" },
    [PLAY_CHANNELS] = { N_("Channels"), ICON_BALANCE },
    [PLAY_OUTPUT] = { N_("Audio Output"), "pset_dac" },
    [PLAY_LIBRARY] = { N_("Library & Folders"), ICON_FOLDERJUMP },
};
static void audioset_rows(void *win, int sub) {
    void *view = win ? widget_lookup(win, VIEW_PLAYSET, 1) : (void *)0;
    if (!view) return;
    unsigned n = widget_count_children(view), at = 0;
    for (unsigned k = 0; k < sizeof playset_rows / sizeof *playset_rows; ++k) {
        if (playset_rows[k].page != sub) continue;
        for (unsigned i = at; i < n; ++i) {
            void *row = widget_get_child(view, i);
            if (!draws_image(row, playset_rows[k].icon, 0)) continue;
            widget_restack(row, at++);
            break;
        }
    }
    while (n > at) widget_destroy(widget_get_child(view, --n));
    /* V2.3's switch rows' labels clear of their switch, as ours (Folder Album Cover's ran under it)
     */
    for (unsigned i = 0; i < n; ++i) stock_toggle_label(widget_get_child(view, i));
    void *title = sub ? widget_lookup(win, "label_title", 1) : (void *)0;
    if (title) widget_set_text_utf8(title, tr(playset_groups[sub].title));
    if (sub == PLAY_MAIN) {
        xfade_row(list_row_into(view, ICON_GAPLESS, xfade_open, (void *)0)); /* crossfade.c */
        xfade_gapless_row(view); /* crossfade.c: Gapless stays on while Crossfade is (1.8.9) */
        for (int i = PLAY_RESUME; i <= PLAY_LIBRARY; ++i)
            if (i != PLAY_DSE) /* unported; Channels has Smart Width and Dynamics */
                widget_set_text_utf8(
                    list_row_into(view, playset_groups[i].icon, playset_open, (void *)(long)i),
                    tr(playset_groups[i].title));
    } else if (sub == PLAY_RESUME) {
        resume_row(list_row_into(view, ICON_MEMPLAY, xfade_open, (void *)2)); /* crossfade.c */
        if (n) widget_restack(widget_get_child(view, n), 1); /* after Memory Playback */
        pod_row(view, POD_ALBUM_SKIP, ICON_FOLDERJUMP);      /* after Folder Skip */
    } else if (sub == PLAY_VOLUME) {
        pod_row(view, POD_NIGHT_LISTENING, "pset_replaygain");
    } else if (sub == PLAY_CHANNELS) {
        mono_row(list_row(view, ICON_BALANCE, mono_click, 0));
        pod_row(view, POD_CROSSFEED, ICON_BALANCE);
        pod_label(list_row_into(view, ICON_BALANCE, xfade_open, (void *)XFADE_WIDTH), POD_WIDTH);
        pod_row(view, POD_WIDTH_MODE, ICON_BALANCE);
        pod_row(view, POD_DYNAMICS, "pset_replaygain");
        swap_row(list_row(view, ICON_BALANCE, swap_click, 0));
    } else if (sub == PLAY_OUTPUT) {
        mqa_row(list_row(view, ICON_DSDOUTPUT, mqa_click, 0)); /* m1plus_mqa.c */
    } else if (sub == PLAY_LIBRARY) { /* no Album View (docs/m1plus-unported.md) */
        pod_row(view, POD_ARTIST_CF, ICON_COVERMODE);
        /* Playlist View (1.8.0): List or Cover Flow; Cover Flow opens the playlists as covers over
         * V2.3's Playlists page (playlists.c ringnav_playlist), their art playlist_art.c's */
        pod_row(view, POD_PL_CF, ICON_COVERMODE);
        pod_row(view, POD_ADDED_ALBUMS, ICON_COVERMODE);
        display_link(view, ICON_DISPLAY, DISPLAY_SHOW_LIBRARY);
        display_link(view, "pset_filter", DISPLAY_TAGS);
        char name[256];
        q2pod_read("FOLDERROOT", name);
        sg.root_label = list_row(view, ICON_FOLDERJUMP, root_click, 0);
        widget_on(sg.root_label, EVT_DESTROY, setting_gone, sg.root_label);
        root_text(name);
        if (n) /* Folder Album Cover last */
            widget_restack(widget_get_child(view, 0), widget_count_children(view) - 1);
    }
}
/* V2.3 rebuilds the list whole, stock's rows only, each time the page comes back to the front (from
 * EQ, Default Vol or Crossfade's page): its init binds EVT_WINDOW_FOREGROUND to the list's builder
 * (0x4a16b0), which destroys every row first. This adds ours again after it. AWTK runs a widget's
 * handlers newest first (emitter_on_with_tag puts each at the head, 0x6f8868), so it is bound
 * before stock's init binds its own. The window keeps its page (PLAYSET_PAGE): playset_sub holds
 * only while playset_open opens it. */
#define PLAYSET_PAGE "_playset_page"
static int audioset_again(void *win, event_t *event) {
    (void)event;
    audioset_rows(win, widget_get_prop_int(win, PLAYSET_PAGE, PLAY_MAIN));
    return 0;
}
int ringnav_audioset(void *win, void *ctx) {
    int sub = playset_sub;
    if (win) {
        widget_set_prop_int(win, PLAYSET_PAGE, sub);
        widget_on(win, EVT_WINDOW_FOREGROUND, audioset_again, win);
    }
    int result = stock_audioset_trampoline(win, ctx);
    audioset_rows(win, sub);
    return result;
}
/* V2.3's config_init reads stock's Gapless (PLAYSET GAPLESS) through this (m1plus.py
 * XFADE_BOOT_CALL), then sets it: Crossfade saved on saves Gapless on first (crossfade.c
 * xfade_boot), as the Q2's ringnav_bootmode does. Night Shift's setting is read here too, as the
 * Q2's ringnav_bootmode reads it, so no paint reads one (nightshift.c). */
int m1_gapless_read(const char *path, const char *section, const char *key, char *out,
                    const char *def) {
    night_on();
    xfade_boot();
    return toolsReadConfig(path, section, key, out, def);
}
#endif
