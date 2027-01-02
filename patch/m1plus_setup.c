/* M1 Plus: setup.c's stand-in, compiled in its place (tools/m1plus.py compile_payload). 2.0.0's
 * first-run Setup is unported (docs/m1plus-unported.md): it never opens on the M1, so its calls
 * from the shared code (power_poll, the language pack's install, restart_into) find no Setup page,
 * as setup.c's do with none open, and System settings has no Tips row. */
#include "navigation.h"

void setup_languages(int failed) {}
int setup_restart(int language) { return 1; }
void setup_tips(void) {}
void setup_poll(void) {}
