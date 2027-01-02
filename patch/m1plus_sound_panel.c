/* M1 Plus: the stand-in for patch/sound_panel.c, Centre + Return's DSP Panel. Unported with the
 * gesture that opens it and the Realistic Surround it switches. */
#include "navigation.h"

void sound_panel_open(widget_t *top) {}
int sound_panel_close(widget_t *wm) { return 0; }
int sound_panel_key(widget_t *top, unsigned key) { return 0; }
int sound_panel_page(widget_t *top) { return 0; }
int sound_panel_hold(void) { return 0; }
void sound_panel_poll(void) {}
void sound_panel_changed(void) {}
void sound_panel_paint(widget_t *w, canvas_t *canvas) {}
