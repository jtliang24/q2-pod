/* M1 Plus: no Realistic Surround, so its convolver and room files stay out. demo never asks for it
 * here, and these stand in for the calls stereo.c and peq_player.c still hold. patch/peq_player.c
 * includes this. */
#if M1PLUS
unsigned surround_run(stereo_dsp *d, float *a, unsigned frames, int level, stereo_output *out) {
    return 0;
}
void room_setup(stereo_dsp *d, int continuing) {}
void room_cancel(stereo_dsp *d) {}
void room_retire(struct surround *s) {}
int room_controls(stereo_dsp *d, int on, float width, int automatic, int dynamics) { return 0; }
int room_preview(const stereo_dsp *d, float *a) { return 0; }
unsigned room_delay(const stereo_dsp *d, unsigned *tail) {
    *tail = 0;
    return 0;
}
#endif
