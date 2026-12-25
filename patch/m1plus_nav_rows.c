/* M1 Plus: V2.3's settings rows for the payload's list_row. patch/navigation.c includes this where
 * it stood (docs/m1plus-roadmap.md U1c). */
#if M1PLUS
/* Whether w, or a widget under it, draws the image named image (a V2.3 row's icon). */
static int draws_image(void *w, const char *image, int depth) {
    const char *name = w ? widget_get_prop_str(w, "image", (void *)0) : 0;
    if (name && !tk_strcmp(name, image)) return 1;
    for (unsigned i = 0, n = depth < 4 && w ? widget_count_children(w) : 0; i < n; ++i)
        if (draws_image(widget_get_child(w, i), image, depth + 1)) return 1;
    return 0;
}
/* V2.3's row owns its icon directly; the Q2's button is not another level here. */
static void theme_mark(void *row, int selected) {
    for (unsigned i = 0; row && i < widget_count_children(row); ++i) {
        void *icon = widget_get_child(row, i);
        if (!tk_strcmp(widget_get_type(icon), "image")) {
            image_base_set_image(icon, selected ? CHOICE_CHECK : "unselect");
            return;
        }
    }
}

/* list_item_style paints an opaque four-pixel bottom border after the selection. Mapped iPod
 * rows keep the full pitch, and their pill must stay visible through its last scanline. */
void settings_row_border(void *row) {
    static const char *const widths[] = { "style:normal:border_width", "style:disable:border_width",
                                          "style:focused:border_width", "style:over:border_width",
                                          "style:pressed:border_width" };
    for (unsigned i = 0; i < sizeof widths / sizeof *widths; ++i)
        widget_set_prop_int(row, widths[i], 0);
}

/* A V2.3 settings row's own label (Digital Filters' long names) isn't only_focus: it scrolls once
 * as its page opens, every row at a time, and never on the selected row (marq_moved). It rests on
 * its start until then, as the payload's rows do. On a settings page (not Streaming, whose names
 * are the card apps') a name too long for its row, V2.3's or the payload's, ends in "..." while it
 * isn't scrolling, or shows both its ends with Show Both Ends on (marquee.c, from V2.3's paint):
 * the label's text and width are whole. */
void settings_row_rests(void *row, int settings) {
    void *label = row_scroller(row, 2);
    if (!label) return;
    if (settings) hscroll_label_set_ellipses(label, 1);
    if (B(label, HSCROLL_ONLY_FOCUS)) return;
    hscroll_label_set_only_focus(label, 1);
    hscroll_label_set_xoffset(label, 0);
}

/* A stock settings row as V2.3 builds them (playset's, 0x4a0fd8): a list_item_style list_item (64
 * high, the list's item height), a 40 px icon at 12,10, a 21 px srlabel_leftwhite21_style label at
 * 60,20 (no icon: at 12), and, opening a page, right_arrow at 295. With no arrow the label ends at
 * 308, where V2.3's trailing images end (a switch narrows it: list_toggle). The click is the row's.
 * Returns the label. */
widget_t *list_row_core(widget_t *view, const char *icon, int (*click)(void *, event_t *),
                        void *ctx, int w, int into) {
    (void)w;
    void *item = list_item_create(view, 0, 0, 0, 0);
    widget_use_style(item, ROW_STYLE);
    if (click) widget_on(item, EVT_CLICK, click, ctx);
    if (icon) image_base_set_image(image_create(item, 12, 10, 40, 40), icon);
    int x = icon ? 60 : 12;
    void *label = hscroll_label_create(item, x, 20, into ? 220 : SET_STOCK_TRAIL + 50 - x, 21);
    widget_use_style(label, ROW_LABEL_STYLE);
    /* The label rests on its start (only_focus, at offset 0), as Display's V2.3 rows
     * (m1plus_nav_display.c): a toggle's narrowed label or any long one stays put until its row is
     * selected, and the selected row's marquee (marq_moved) scrolls it. */
    hscroll_label_set_only_focus(label, 1);
    hscroll_label_set_xoffset(label, 0);
    if (into) image_base_set_image(image_create(item, 295, 21, 13, 22), ROW_CHEVRON);
    return label;
}

/* A row's switch as V2.3's settings rows draw theirs (powermanager_page's imgswitch_standby: 57x28
 * at x 251, centred in the row), the label narrowed clear of it and left at its height. A
 * list_row_core row is 0x0 until its list lays it out at the list's 64 px; a page_list row has its
 * own height. */
void list_toggle(widget_t *label, const char *title, int on) {
    if (!label) return; /* a theme option whose row this page doesn't show (m1plus_nav_display.c) */
    void *item = P(label, W_PARENT);
    void *image = widget_lookup(item, "_setting_switch", 0);
    if (!image) {
        int h = I(item, W_H) ? I(item, W_H) : LIB_PITCH;
        image = image_create(item, 251, (h - 28) / 2, 57, 28);
        widget_set_name(image, "_setting_switch");
        widget_move_resize(label, I(label, W_X), I(label, W_Y), 251 - 8 - I(label, W_X),
                           I(label, W_H));
    }
    widget_set_text_utf8(label, title);
    image_base_set_image(image, on ? ICON_SWITCH_ON : ICON_SWITCH_OFF);
}

/* A value row in the M1's form, as its other settings show values: the title and value in the label
 * ("Mono Audio: Left"). The Q2's (settings.c) right-aligns the value in a style V2.3 lacks. */
void list_value(widget_t *label, const char *title, const char *value) {
    if (!label) return;
    char text[192];
    tk_snprintf(text, sizeof text, "%s: %s", title, value);
    widget_set_text_utf8(label, text);
}

/* A V2.3 switch row (playset's builder, 0x4a0fd8: a 57 px switch at x 251, its label at x 60 190
 * wide, Folder Album Cover's 220, under the switch) with its label narrowed clear of the switch as
 * list_toggle's, resting on its start (only_focus, at offset 0) until its row is selected and the
 * marquee scrolls it. Other rows are left as they are. */
static void stock_toggle_label(void *row) {
    void *label = row_scroller(row, 0);
    for (unsigned i = 0, n = label ? widget_count_children(row) : 0; i < n; ++i) {
        void *c = widget_get_child(row, i);
        if (I(c, W_W) != 57 || I(c, W_X) < SET_RIGHT_SIDE || tk_strcmp(widget_get_type(c), "image"))
            continue;
        widget_resize(label, I(c, W_X) - 8 - I(label, W_X), I(label, W_H));
        hscroll_label_set_only_focus(label, 1);
        hscroll_label_set_xoffset(label, 0);
        return;
    }
}
#endif
