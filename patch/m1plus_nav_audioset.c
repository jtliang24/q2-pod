/* M1 Plus: Playback settings' rows again after V2.3's rebuild. patch/navigation.c includes this
 * where it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* Playback settings as upstream 1.6.4's (navigation.c ringnav_audioset): V2.3's rows less Folder
 * skip, Folder Album Cover and Enlarged Album Art (Appearance's Now Playing page's), then
 * Crossfade, Resume Songs, Mono Audio, Swap L/R, MQA and Library & Folders. That row opens stock's
 * page again (playset_open) with only those two of V2.3's rows, after Artists, Artist Album Order,
 * Year Order and Folder Root (library_order). V2.3's rows go by their icons (pset_jumpfolder,
 * playset_foldercover); its click reads a row's name, its index in playsetMenu, so the rows left
 * keep theirs. The other rows keep V2.3's order. */
void mqa_row(void *label); /* m1plus_mqa.c: upstream dropped MQA at 1.8.1 */
int mqa_click(void *ctx, event_t *event);
#define ICON_FOLDERCOVER                                                                           \
    "playset_foldercover" /* V2.3's Folder Album Cover row (foldercover_flag, PLAYSET FOLDERCOVER) \
                           */
/* Library & Folders by id: V2.3's Folder skip (0) and Folder Album Cover (5), ours as built (1-4),
 * and Album View (6), not on the M1 (docs/m1plus-unported.md). The Q2's grouped Playback pages are
 * unported too, so the rows keep this order. */
static const unsigned char library_order[] = {
    2 /* Artists */,     6 /* Album View */,  3 /* Artist album order */, 1 /* Year order */,
    4 /* Folder Root */, 0 /* Folder skip */, 5 /* Folder art */,
};
static int library_row(void *row) {
    return draws_image(row, ICON_FOLDERJUMP, 0) || draws_image(row, ICON_FOLDERCOVER, 0);
}
static void audioset_rows(void *win, int sub) {
    static const char *const icons[] = { ICON_COVERMODE, ICON_FOLDERJUMP };
    void *view = win ? widget_lookup(win, VIEW_PLAYSET, 1) : (void *)0;
    if (!view) return;
    for (int i = (int)widget_count_children(view); i-- > 0;)
        if (library_row(widget_get_child(view, (unsigned)i)) != sub ||
            draws_image(widget_get_child(view, (unsigned)i), ICON_COVERMODE, 0))
            widget_destroy(widget_get_child(view, (unsigned)i));
    /* V2.3's switch rows' labels clear of their switch, as ours (Folder Album Cover's ran under it)
     */
    for (unsigned i = 0, n = widget_count_children(view); i < n; ++i)
        stock_toggle_label(widget_get_child(view, i));
    if (sub) {
        /* By library_order's ids */
        void *rows[7] = { 0 };
        _Static_assert(sizeof library_order == sizeof rows / sizeof *rows,
                       "a row per library_order id");
        unsigned stock = widget_count_children(view), at = 0;
        void *label = widget_lookup(win, "label_title", 1);
        if (label) widget_set_text_utf8(label, tr("Library & Folders"));
        pod_rows(win, VIEW_PLAYSET, POD_YEAR_OLD, 2, icons);
        pod_rows(win, VIEW_PLAYSET, POD_ARTIST_AZ, 1, icons);
        char name[256];
        q2pod_read("FOLDERROOT", name);
        sg.root_label = list_row(view, ICON_FOLDERJUMP, root_click, 0);
        root_text(name);
        for (unsigned i = 0, n = widget_count_children(view); i < n; ++i) {
            void *row = widget_get_child(view, i);
            if (i >= stock && i - stock < 4)
                rows[1 + i - stock] = row;
            else if (i < stock)
                rows[draws_image(row, ICON_FOLDERJUMP, 0) ? 0 : 5] = row;
        }
        for (unsigned k = 0; k < sizeof library_order; ++k)
            if (rows[library_order[k]]) widget_restack(rows[library_order[k]], at++);
        return;
    }
    xfade_row(list_row_into(view, ICON_GAPLESS, xfade_open, (void *)0)); /* crossfade.c */
    xfade_gapless_row(view); /* crossfade.c: Gapless stays on while Crossfade is (1.8.9) */
    resume_row(list_row_into(view, ICON_MEMPLAY, xfade_open, (void *)2)); /* crossfade.c */
    mono_row(list_row(view, ICON_BALANCE, mono_click, 0));
    swap_row(list_row(view, ICON_BALANCE, swap_click, 0));
    mqa_row(list_row(view, ICON_DSDOUTPUT, mqa_click, 0)); /* m1plus_mqa.c */
    widget_set_text_utf8(list_row_into(view, ICON_FOLDERJUMP, playset_open, (void *)PLAY_LIBRARY),
                         tr("Library & Folders"));
}
/* V2.3 rebuilds the list whole, stock's rows only, each time the page comes back to the front (from
 * EQ, Default Vol or Crossfade's page): its init binds EVT_WINDOW_FOREGROUND to the list's builder
 * (0x4a16b0), which destroys every row first. This adds ours again after it. AWTK runs a widget's
 * handlers newest first (emitter_on_with_tag puts each at the head, 0x6f8868), so it is bound
 * before stock's init binds its own. Its ctx is the window, its low bit set on Library & Folders:
 * playset_sub holds only while playset_open opens the page. */
static int audioset_again(void *ctx, event_t *event) {
    (void)event;
    audioset_rows((void *)((unsigned long)ctx & ~1ul), (int)((unsigned long)ctx & 1));
    return 0;
}
int ringnav_audioset(void *win, void *ctx) {
    int sub = playset_sub != 0;
    if (win)
        widget_on(win, EVT_WINDOW_FOREGROUND, audioset_again,
                  (void *)((unsigned long)win | (unsigned long)sub));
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
