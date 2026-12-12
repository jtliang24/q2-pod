/* M1 Plus: startup_pick.c's stand-in, compiled in its place (tools/m1plus.py
 * compile_payload). 2.0.0's Startup Screen is unported (docs/m1plus-unported.md): the M1's
 * Appearance has no Startup Screen row and its boot hook plays no GIF, so no frame job runs for USB
 * mode to end. */
#include "navigation.h"

void startup_card_away(void) {}
void startup_rows(widget_t *view) { (void)view; }
