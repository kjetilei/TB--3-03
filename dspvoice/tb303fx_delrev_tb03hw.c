/* tb303fx_delrev_tb03hw.c: Stage 2 Type 1 (dt=0) — ThreeB3 Delay + Reverb Combo with LIVE TIME + DEPTH controls!
 * Uses exact 10-entry dt=0 EDM table (88 B):
 *   Stereo 150 ms ping-pong delay ([4014]->[4015] L, [4016]->[4017] R)
 *   + 3-line damped Householder FDN reverb ([401a]->[401b], [401c]->[401d], [401e]->[401f])
 * Controls:
 *   DEPTH/FEEDBACK (C03e: 0..4.0) -> Wet Mix (exact 0.0 bypass at 0!)
 *   TIME ([0340] from ARM 0x23f0: 0..0.125) -> Space/Tail (sweeps Delay feedback 0.15..0.68 + Reverb decay 0.58..0.88!) */
#include <math.h>
#include "s1dsp.h"

S1_COMPILE("--no-derive --no-fused");

S1_PARAM(in_r, S1_OSC1_WAVE,          1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(lvl,  S1_FILTER_CUTOFF,      1) { out[0] = 4.0f * (knob / 255.0f); }   /* C03e: 0..4.0 */
S1_PARAM(tm,   S1_AMP_ATTACK,         1) { out[0] = 0.125f * (knob / 255.0f); } /* [0340]: 0..0.125 */
S1_PARAM(dl,   S1_FILTER_RESONANCE,   1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); } /* [4015] */
S1_PARAM(dr,   S1_FILTER_ENV_AMOUNT,  1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); } /* [4017] */
S1_PARAM(f0,   S1_AMP_RELEASE,        1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); } /* [401b] */
S1_PARAM(f1,   S1_LFO_RATE,           1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); } /* [401d] */
S1_PARAM(f2,   S1_OSC1_COLOR,         1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); } /* [401f] */

static float prof_ph;
static float dlp_l, dlp_r;
static float lp0, lp1, lp2;
static float out_r_st, wdl_st, wdr_st, wf0_st, wf1_st, wf2_st;

static inline float soft_clip(float x)
{
    const float u = s1_clamp(x * 0.6666667f);
    return u * (1.5f - 0.5f * u * u);
}

S1_INIT { }
S1_NOTE_RANGE(24, 81);

S1_DSP_A {
    prof_ph += s1_increment(); prof_ph -= s1_floor(prof_ph);
    return 0.25f * (1.0f - 2.0f * prof_ph) * s1_gate();
}

S1_DSP_B {
    const float keep = 1e-6f * (out_r_st + wdl_st + wdr_st + wf0_st + wf1_st + wf2_st);
    const float in_l = x;
    const float in_r = s1_param(in_r, 0);
    const float wet = fminf(fmaxf(s1_param(lvl, 0) * 0.25f, 0.0f), 1.0f);  /* C03e / 4 -> 0..1, exact bypass at 0 */
    const float spc = fminf(fmaxf(s1_param(tm, 0) * 8.0f, 0.0f), 1.0f);    /* [0340] * 8 -> 0..1 TIME/Space */
    const float del_lvl = fminf(1.0f, wet * 2.2f) * 0.58f;
    const float rev_lvl = wet * 0.68f;
    const float del_fb  = 0.15f + 0.53f * spc;
    const float rev_g   = 0.58f + 0.30f * spc;

    /* 1. Stereo Ping-Pong Delay (warm 3.2 kHz LPF + soft_clip) */
    dlp_l += (s1_param(dl, 0) - dlp_l) * 0.19f;
    dlp_r += (s1_param(dr, 0) - dlp_r) * 0.19f;
    const float send = 0.5f * (in_l + in_r);
    wdl_st = soft_clip(send + del_fb * dlp_r);
    wdr_st = soft_clip(del_fb * dlp_l);

    /* 2. Feed dry + ping-pong repeats into 3-line damped Householder FDN (10 EDM ops total!) */
    const float inj = 0.40f * (send + 0.35f * (dlp_l + dlp_r));
    lp0 += (s1_param(f0, 0) - lp0) * 0.22f;
    lp1 += (s1_param(f1, 0) - lp1) * 0.22f;
    lp2 += (s1_param(f2, 0) - lp2) * 0.22f;
    const float s0 = rev_g * lp0;
    const float s1 = rev_g * lp1;
    const float s2 = rev_g * lp2;
    const float h = 0.6666667f * (s0 + s1 + s2);
    wf0_st = s0 - h + inj;
    wf1_st = s1 - h + inj;
    wf2_st = s2 - h + inj;

    out_r_st = in_r + del_lvl * dlp_r + rev_lvl * (s1 - s2);
    return in_l + del_lvl * dlp_l + rev_lvl * (s0 - s1) + keep;
}
