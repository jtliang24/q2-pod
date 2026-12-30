/* M1 Plus: the DLNA receiver's start and stop (DLNA_START and DLNA_STOP, dmr_serverstart's), which
 * netservice.c includes.
 * libdmr_notqplay.so's receiver thread clears the library's stop flag only as it leaves its loop. A
 * start that fails before the loop, as when the address goes as it begins, leaves its thread ended,
 * and the stop on the next lost link then sets the flag for nobody. The start after that would
 * build the receiver, see the flag and free it at once, with the library still marked ready: the
 * next play, pause or play mode notice calls through freed memory. dmr_serverstart starts only once
 * the last thread is joined, so the flag is never a live stop here. The library exports no name for
 * it: it is found from startRenderer's, in demo's GOT once a first call has bound it (before that
 * no stop has run either). */
int ringnav_dlna_start(const char *ip, int port) {
    unsigned start = *(volatile unsigned *)DLNA_START_GOT;
    if (start != DLNA_START_STUB)
        *(volatile unsigned char *)(start - DLNA_LIB_START + DLNA_LIB_STOP) = 0;
    return dmrStartService(ip, port);
}

/* V2.3's dmr_serverstart has one stop, for the DLNA switch off and for a lost link. The switch's
 * runs in place, as on the Q2, and a lost link's on netservice.c's worker. Until its join ends,
 * dlna.busy keeps ringnav_dmr_poll from stock's scheduler, so no start clears the library's stop
 * flag under it. */
void ringnav_dlna_stop(void) {
    if (g_dlnaflag)
        dlna_disconnect();
    else
        dmrStopService();
}
