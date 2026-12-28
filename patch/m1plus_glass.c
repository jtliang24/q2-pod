/* M1 Plus: the stand-ins for patch/glass.c, patch/cover_blur.c and patch/album_header.c (2.1.2):
 * the translucent controls, the blurred cover backgrounds and Compact's album header, all drawn for
 * the Q2's 375 x 320 screen. No setting or theme turns them on here (theme_blur_load, peq.h's
 * card_theme_glass). */
#include "navigation.h"

int glass_contact(widget_t *w) { return 0; }
void glass_hit(widget_t *win, widget_t *hit) {}
void glass_mute(canvas_t *canvas, const rect_t *r, int radius) {}
int popup_blur(widget_t *w, canvas_t *canvas, const rect_t *r, int radius) { return 0; }
int cover_blur(void **out, const unsigned char *data, const unsigned char *o, unsigned w,
               unsigned h, unsigned stride, int kind) {
    return 0;
}
void blur_draw(canvas_t *canvas, void *image, int x, int sy, int w, int h) {}
int blur_circle(canvas_t *canvas, void *image, int x, int y, int size) { return 0; }
unsigned cover_tone(unsigned avg) { return avg; } /* At a Glance's ground, which isn't offered */
int album_header(widget_t *win, widget_t *action) { return 0; }
