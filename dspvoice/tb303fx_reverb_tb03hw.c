/* tb303fx_reverb_tb03hw.c: Stage 2 Type 2 — ThreeB3 Householder FDN Reverb for TB-03 chip-0 slot 2 (0x2a00).
 * Hardware EDM taps (shared 35-entry table @0x6015148c):
 *   4 Schroeder allpass diffusers (g = 0.6, exact ThreeB3 lengths @ 96 kHz):
 *     [401a]->[401b] (309 smp), [401c]->[401d] (233 smp), [401e]->[401f] (825 smp), [4020]->[4021] (603 smp)
 *   4 Householder FDN tank lines (exact ThreeB3 prime-scaled lengths @ 96 kHz):
 *     [402a]->[402d] (3120 smp), [402e]->[4031] (4064 smp), [4032]->[4035] (4900 smp), [4036]->[4039] (6088 smp)
 * Controls:
 *   DEPTH/FEEDBACK (C02d: 0.0 .. 1.0) -> wet level (exact 0.0 bypass at 0!)
 *   TIME (A090: 0.0 .. 3.0) -> reverb decay T60 (0.55 .. 0.90) */
#include <math.h>
#include "s1dsp.h"

S1_COMPILE("--no-derive --no-fused");

S1_PARAM(in_r, S1_OSC1_WAVE,          1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(lvl,  S1_FILTER_CUTOFF,      1) { out[0] = knob / 255.0f; } /* C02d: 0..1 */
S1_PARAM(tm,   S1_FILTER_RESONANCE,   1) { out[0] = 3.0f * (knob / 255.0f); } /* A090 */
S1_PARAM(d0,   S1_FILTER_ENV_AMOUNT,  1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(d1,   S1_FILTER_DECAY,       1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(d2,   S1_AMP_ATTACK,         1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(d3,   S1_AMP_DECAY,          1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(f0,   S1_AMP_SUSTAIN,        1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(f1,   S1_AMP_RELEASE,        1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(f2,   S1_LFO_RATE,           1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(f3,   S1_OSC1_COLOR,         1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }

static float prof_ph;
static float lp0, lp1, lp2, lp3;
/* Aux outputs remapped in placement script to [200e], [401a/1c/1e/20], [402a/2e/32/36] */
static float out_r_st, wd0_st, wd1_st, wd2_st, wd3_st, wf0_st, wf1_st, wf2_st, wf3_st;

S1_INIT { }
S1_NOTE_RANGE(24, 81);

S1_DSP_A {
    prof_ph += s1_increment(); prof_ph -= s1_floor(prof_ph);
    return 0.25f * (1.0f - 2.0f * prof_ph) * s1_gate();
}

S1_DSP_B {
    const float keep = 1e-6f * (out_r_st + wd0_st + wd1_st + wd2_st + wd3_st + wf0_st + wf1_st + wf2_st + wf3_st);
    const float in_l = x;
    const float in_r = s1_param(in_r, 0);
    const float wet_lvl = fminf(fmaxf(s1_param(lvl, 0), 0.0f), 1.0f) * 0.65f; /* exact 0 at C02d==0 */
    const float sz = fminf(fmaxf(s1_param(tm, 0) * 0.3333333f, 0.0f), 1.0f);
    const float g = 0.62f + 0.26f * sz; /* FDN feedback gain -> lush T60 0.7s .. 3.5s */

    /* Mono sum -> 4 cascaded Schroeder allpass diffusers (g = 0.6, ThreeB3 DIFFUSION) */
    float a = 0.5f * (in_l + in_r);
    const float y0 = s1_param(d0, 0) - 0.6f * a; wd0_st = a + 0.6f * y0; a = y0;
    const float y1 = s1_param(d1, 0) - 0.6f * a; wd1_st = a + 0.6f * y1; a = y1;
    const float y2 = s1_param(d2, 0) - 0.6f * a; wd2_st = a + 0.6f * y2; a = y2;
    const float y3 = s1_param(d3, 0) - 0.6f * a; wd3_st = a + 0.6f * y3; a = y3;

    /* 4-line damped Householder FDN (~3.8 kHz damping @ 96 kHz -> alpha = 0.22) */
    lp0 += (s1_param(f0, 0) - lp0) * 0.22f;
    lp1 += (s1_param(f1, 0) - lp1) * 0.22f;
    lp2 += (s1_param(f2, 0) - lp2) * 0.22f;
    lp3 += (s1_param(f3, 0) - lp3) * 0.22f;
    const float s0 = g * lp0;
    const float s1 = g * lp1;
    const float s2 = g * lp2;
    const float s3 = g * lp3;
    const float h = 0.5f * (s0 + s1 + s2 + s3); /* Householder reflection: 2/N = 0.5 for N=4 */
    const float inj = 0.35f * a;
    wf0_st = s0 - h + inj;
    wf1_st = s1 - h + inj;
    wf2_st = s2 - h + inj;
    wf3_st = s3 - h + inj;

    /* Decorrelated stereo out (ThreeB3 polarity pattern) */
    const float rev_l = s0 - s2;
    const float rev_r = s1 - s3;
    out_r_st = in_r + wet_lvl * rev_r;
    return in_l + wet_lvl * rev_l + keep;
}
