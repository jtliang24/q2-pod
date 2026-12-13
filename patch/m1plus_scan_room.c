/* M1 Plus: the library scan up to 65,000 songs. Upstream dropped this at 1.8.1, as stock Q2 V1.36
 * has no song limit; V2.1's toolsLoadAllFile still stops at 20,000, so the M1 keeps 1.7.6's
 * navigation.c and tags.c code here (docs/m1plus-sync.md: the M1's old behaviour stays in an M1
 * file). CALL_SITES['m1plus'] SCAN_LIMIT reaches ringnav_scan_room; tags.c's ringnav_scan_refresh
 * asks m1_scan_full. */
#include "offsets.inc"
#include "peq.h"

#define SCAN_SONGS 65000

/* Replaced V2.1 toolsLoadAllFile's 20,000-song check (SCAN_LIMIT): the scan goes on while it holds.
 * V2.3's has no song count check (every 100 songs it stops only if /mnt/data runs short), so no
 * site calls this one. A leaf: the scanner reuses its gp after the call without reloading it. */
int ringnav_scan_room(int songs) {
    int folder;
    /* This fixed call site keeps toolsLoadAllFile's third argument (folder scan) in $s5. */
    __asm__("move %0,$21" : "=r"(folder));
    return songs < SCAN_SONGS ||
           folder; /* at capacity, scan_refresh skips new rows but refreshes old */
}

/* A new song table row at capacity: ringnav_scan_refresh reports it as there, so the folder scan
 * skips it. */
int m1_scan_full(void) { return toolsGetMusicNum() >= SCAN_SONGS; }
