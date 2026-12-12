/* M1 Plus: Folder's roots. patch/navigation.c includes this where it stood (docs/m1plus-roadmap.md
 * U1c). */
#if M1PLUS
/* folder_load_top: V2.1's load_rootfolder (0x4db51c) lists SD, OTG and CD Library (/mnt/mmc/Ripper)
 * whatever is plugged in; without a drive (g_otg_status) OTG, the second, goes. A row owns its
 * strings (REC_SIZE), so OTG's bytes swap with CD Library's and the last row's erase frees OTG's.
 */
void ringnav_folder_top(void) {
    stock_folder_top_trampoline();
    void *roots = P(p_deque_showlist, 0);
    if (!g_otg_status && deque_size(roots) == 3) {
        char t[REC_SIZE], *otg = deque_at(roots, 1), *last = deque_at(roots, 2);
        memcpy(t, otg, REC_SIZE);
        memcpy(otg, last, REC_SIZE);
        memcpy(last, t, REC_SIZE);
        deque_pop_back(roots);
    }
}
#endif
