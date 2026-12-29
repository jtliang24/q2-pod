/* M1PLUS is 1 in the M1 Plus build (tools/m1plus.py passes -DM1PLUS=1) and 0 in the Q2's, which
 * defines nothing. Upstream's build.py takes -Wundef since 1.8.5, so each file that tests M1PLUS
 * includes this before its first #if M1PLUS: peq.h, offsets.inc, and the standalone boot.c,
 * remote.c and video.c. */
#ifndef M1PLUS
#define M1PLUS 0
#endif
