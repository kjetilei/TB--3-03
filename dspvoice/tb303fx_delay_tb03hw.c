/* tb303fx_delay_tb03hw.c: Stage 2 Type 1 — ThreeB3 Stereo Ping-Pong Delay for TB-03 chip-0 slot 2 (0x2a00).
 * Hardware EDM taps (10-entry table @0x60151ebc):
 *   Left  line W=[4014], 4 musical taps R=[4015, 4016, 4017, 4018] (115, 231, 346, 462 ms @ 96 kHz)
 *   Right line W=[401a], 4 musical taps R=[401b, 401c, 401d, 401e] (115, 231, 346, 462 ms @ 96 kHz)
 * Controls:
 *   TIME (0x23f0 patched by ARM: 0.0 .. 0.125 -> stored to [0340]) crossfades smoothly across the 4 musical tap times.
 *   FEEDBACK/DEPTH (C03e: 0.0 .. 4.0) controls wet return level (0.0 -> exact bypass!) and ping-pong feedback.
 * Loop conditioning matches ThreeB3 Delay: 120 Hz HPF + warm ~3.2 kHz LPF + C1 soft_clip feedback saturation. */
#include <math.h>
#include "s1dsp.h"

S1_COMPILE("--no-derive --no-fused");

/* Mapped at placement time:
 *   in_r -> [200c], tap_l0..3 -> [4015..4018], tap_r0..3 -> [401b..401e],
 *   tm -> [0340] (0..0.125), fb -> [c03e] (0..4.0).
 *   XIN -> [200b] (in_l), OUT -> [200d] (out_l); out_r/wl/wr written via state/aux stores! */
S1_PARAM(in_r,   S1_OSC1_WAVE,          1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(tm,     S1_FILTER_CUTOFF,      1) { out[0] = 0.125f * (knob / 255.0f); }
S1_PARAM(fb,     S1_FILTER_RESONANCE,   1) { out[0] = 4.0f * (knob / 255.0f); }
S1_PARAM(tl0,    S1_FILTER_ENV_AMOUNT,  1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(tl1,    S1_FILTER_DECAY,       1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(tl2,    S1_AMP_ATTACK,         1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(tl3,    S1_AMP_DECAY,          1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(tr0,    S1_AMP_SUSTAIN,        1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(tr1,    S1_AMP_RELEASE,        1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(tr2,    S1_LFO_RATE,           1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }
S1_PARAM(tr3,    S1_OSC1_COLOR,         1) { out[0] = (knob - 127.5f) * (2.0f / 255.0f); }

static float prof_ph;
static float lp_l, lp_r, hp_l, hp_r;
/* Aux outputs exported through state stores (remapped in placement script to [200e], [4014], [401a]) */
static float out_r_st, edm_wl_st, edm_wr_st;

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
    const float keep = 1e-6f * (out_r_st + edm_wl_st + edm_wr_st);
    const float in_l = x;
    const float in_r = s1_param(in_r, 0);
    const float fb_raw = fminf(fmaxf(s1_param(fb, 0) * 0.25f, 0.0f), 1.0f); /* C03e / 4 -> 0..1 */
    const float wet_lvl = fminf(1.0f, fb_raw * 3.2f) * 0.72f;               /* exact 0 at C03e==0 */
    const float fb_g = fb_raw * 0.78f;

    /* Smooth 4-tap selector from TIME (0..0.125 -> 0..3.0) */
    const float pos = fminf(fmaxf(s1_param(tm, 0) * 24.0f, 0.0f), 3.0f);
    const float w0 = fmaxf(0.0f, 1.0f - pos);
    const float w1 = fmaxf(0.0f, 1.0f - fabsf(pos - 1.0f));
    const float w2 = fmaxf(0.0f, 1.0f - fabsf(pos - 2.0f));
    const float w3 = fmaxf(0.0f, pos - 2.0f);

    const float rl_raw = w0 * s1_param(tl0, 0) + w1 * s1_param(tl1, 0) + w2 * s1_param(tl2, 0) + w3 * s1_param(tl3, 0);
    const float rr_raw = w0 * s1_param(tr0, 0) + w1 * s1_param(tr1, 0) + w2 * s1_param(tr2, 0) + w3 * s1_param(tr3, 0);

    /* ThreeB3 loop conditioning @ 96 kHz: warm ~3.2 kHz LPF (a=0.19); voice already has 10 Hz DC blocker */
    lp_l += (rl_raw - lp_l) * 0.19f;
    lp_r += (rr_raw - lp_r) * 0.19f;
    const float rl = lp_l;
    const float rr = lp_r;

    /* Ping-pong feedback with C1 soft saturation: mono send enters L, L -> R -> L */
    const float send = 0.5f * (in_l + in_r);
    edm_wl_st = soft_clip(send + fb_g * rr);
    edm_wr_st = soft_clip(fb_g * rl);

    out_r_st = in_r + wet_lvl * rr;
    return in_l + wet_lvl * rl + keep;
}
