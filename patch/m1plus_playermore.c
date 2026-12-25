void settings_row_border(void *row); /* m1plus_nav_rows.c */

/* V2.3 uses playmore_dialog, whose seven rows live in its UI asset, rather than a
 * PLAYMORE_ROWS kind table. Keep the native 50 px rows, 28 px icons and 20 px labels, with
 * an unnamed new row at position at. Returns its label. */
widget_t *m1_more_row(widget_t *view, const char *icon, int (*click)(void *, event_t *), void *ctx,
                      int at) {
    void *item = list_item_create(view, 0, 0, 310, 50);
    widget_use_style(item, ROW_STYLE);
    widget_on(item, EVT_CLICK, click, ctx);
    settings_row_border(item); /* or the style's bottom border cuts the selection pill */
    image_base_set_image(image_create(item, 12, 11, 28, 28), icon);
    void *label = hscroll_label_create(item, 48, 15, 250, 20);
    widget_use_style(label, "srlabel_item_white_style");
    set_hscroll_label_attribute(label);
    widget_restack(item, at);
    return label;
}
/* ⋯'s speed values are images in 36x50 targets, each drawn as a 36x20 box 8 px down, over the row's
 * note. The knob's mark is a frame 2 px out from the box: r, e's target, becomes the frame's. */
int m1_speed_frame(widget_t *e, rect_t *r) {
    const char *name = widget_get_prop_str(e, "name", "");
    if (tk_strcmp(name, "img_1x") && tk_strcmp(name, "img_1_25x") && tk_strcmp(name, "img_1_5x") &&
        tk_strcmp(name, "img_2x"))
        return 0;
    r->x -= 2;
    r->y += 6;
    r->w += 4;
    r->h = 24;
    return 1;
}
/* As upstream's ⋯ page: a local queue's Song Options goes first and hides the rows its menu
 * has (Add to Playlist, Album info, Artist info), and Delete when a playlist's cover played the
 * queue, as it would delete from the library. Download Album Lyrics goes under Download Cover
 * & Lyrics. Another queue's rows are left as V2.3 built them. */
int ringnav_playermore(void *win, void *ctx) {
    int result = stock_playermore_trampoline(win, ctx);
    void *view = win ? widget_lookup(win, "playmore_scrollview", 1) : 0;
    if (!view || widget_count_children(view) != PLAYMORE_COUNT) return result;
    int local = qm_local_queue();
    if (local) {
        static const unsigned char hide[] = { PLAYMORE_PLAYLIST, PLAYMORE_ALBUM, PLAYMORE_ARTIST,
                                              PLAYMORE_DELETE };
        unsigned hides = sizeof hide - !coverflow_playlist_queue();
        for (unsigned i = 0; i < hides; ++i) {
            void *row = widget_get_child(view, hide[i]);
            widget_set_visible(row, 0, 0);
            widget_set_sensitive(row, 0); /* or it takes its old place's taps */
        }
        qm_more_row(win, view, 0);
    }
    if (al_playing()) {
        void *label = m1_more_row(view, "p_onlinesearch", al_click, 0, PLAYMORE_SEARCH + 1 + local);
        widget_on(label, EVT_DESTROY, al_gone, label);
        al.label = label;
        al_show();
    }
    widget_layout(view);
    return result;
}

/* Preserve the cover accept's native thumbnail refresh and return. Its generated JPEG also
 * goes beside the song. Resolve the search's keyword filename against the queue, so changing
 * tracks cannot give the new song the old search's cover. CUE songs keep stock's behavior. */
int m1plus_cover_save(const char *src, const char *dst, int w, int h) {
    int result = toolsThumbSpecCover(src, dst, w, h);
    char key[0x600], name[0x200], path[0x200 + 8];
    online_getkeyword_info(key);
    void *r = lrc_name(name, sizeof name, key) ? lrc_song(name) : 0;
    if (result == 1 && r && lrc_path(path, sizeof path, P(r, REC_PATH), ".jpg"))
        lrc_copy(dst, path);
    return result;
}
