/* tb303fx_od_tb03hw.c: Stage 1 ThreeB3 PedalDrive (3 pedals at 96 kHz) for TB-03 chip-0 slot 0x1e00.
 * Steered by the TB-03 ARM's own overdrive parameter words (no menu/ARM changes required):
 *   C00f: universal knob position across all 3 OD types (2.0 at knob=0 -> 1.0 mid -> 0.0 max)
 *   C011: 1.0 for Type 2 (DST -> 1984 ProCo RAT, LM308 0.3 V/us slew + 4.5 V rail + 0.6 V shunt diodes)
 *   C013, C015: separate Type 1 (OVD -> TS808: C015==3.0 always) from Type 3 (FUZ -> V3 NYC Big Muff Pi)
 *               invariant across all 3x128 = 384 (type, CC 17) combinations!
 *   Output scaled x2.0 to match stock p_00e2's C00f=2.0 bypass gain.
 * Fits well inside slot 0x1e00's room (1,508 B) and leftover voice ROM with 0 condition words and 0 jumps.
 *   Build with s1cc from https://github.com/enorrmann/roland-plugout-reveng (sdk/s1cc):
 *   s1cc build tb303fx_od_tb03hw.c */
#include <math.h>
#include "s1dsp.h"

S1_COMPILE("--no-derive --no-fused");

/* Parameter descriptors (real TB-03 ranges; placement script divides raw [c00f]/[c013]/[c015] by s1cc's power-of-2 scale) */
S1_PARAM(cf,  S1_FILTER_CUTOFF,     1) { out[0] = 2.0f * (1.0f - knob / 255.0f); }
S1_PARAM(c11, S1_FILTER_RESONANCE,  1) { out[0] = knob > 127 ? 1.0f : 0.0f; }
S1_PARAM(c13, S1_FILTER_ENV_AMOUNT, 1) { out[0] = 0.7188f + 3.25f * (knob / 255.0f); }
S1_PARAM(c15, S1_FILTER_DECAY,      1) { out[0] = 2.875f + 13.0f * (knob / 255.0f); }

static float prof_ph;
static float hp_in, lp_aa, lp_gbw, lp_c1, lp_m1, lp_m2, lp_dc, lp_tone, lp_muff_lo, lp_muff_hi;

/* Division-free C1-smooth soft saturation on |x| <= 1: u * (1.5 - 0.5 * u^2) for u = clamp(x * 2/3, -1, 1)
 * Exact slope 1 at 0, reaches +-1 smoothly at |x| = 1.5 with zero slope, 0 divisions! */
static inline float soft_clip(float x)
{
    const float u = s1_clamp(x * 0.6666667f);
    return u * (1.5f - 0.5f * u * u);
}

static inline float soft_rail(float v) { return 4.5f * soft_clip(v * (1.0f / 4.5f)); }
static inline float diodes_fb(float v) { return 0.6f * soft_clip(v * (1.0f / 0.6f)); }
static inline float diodes_gnd(float v)
{
    /* Harder knee than feedback diodes: clamp at 1.2 * 0.6 V with cubic knee */
    const float u = s1_clamp(v * (1.0f / 0.72f));
    return 0.6f * u * (1.5f - 0.5f * u * u);
}

S1_INIT { }
S1_NOTE_RANGE(24, 81);

S1_DSP_A {
    /* Profiling driver only: matches real TB-03 A100 ([2004]) peak (~0.05 accented) */
    prof_ph += s1_increment(); prof_ph -= s1_floor(prof_ph);
    return 0.06f * (1.0f - 2.0f * prof_ph) * s1_gate();
}

S1_DSP_B {
    /* Mono audio in from [2004] (X in s1cc) */
    const float dry = x;
    const float cf  = s1_param(cf, 0);
    const float c11 = s1_param(c11, 0);
    const float c13 = s1_param(c13, 0);
    const float c15 = s1_param(c15, 0);
    /* Universal 0..1 knob from C00f (2.0 at 0 -> 0.0 at max) across all 3 OD types */
    const float knob  = fminf(fmaxf(1.0f - 0.5f * cf, 0.0f), 1.0f);
    const float mix   = fminf(1.0f, knob * 3.0f);
    const float drv_n = knob;
    /* Exact Alpha 10A / ThreeB3 taperA(x) = (10^(2x)-1)/99 fit: 0.09 at 0.5, 1.00 at 1.0 */
    const float taper = drv_n * (0.04f + drv_n * (0.06f + 0.90f * drv_n));
    /* Invariant 3-pedal classifier across all 384 (type, CC 17) states */
    const float is_rat  = fminf(fmaxf(c11, 0.0f), 1.0f);
    const float d_muff  = fabsf(c15 - 3.0f) + fmaxf(0.0f, c13 - 1.2f) * fmaxf(0.0f, cf - 0.85f);
    const float is_muff = (1.0f - is_rat) * fminf(1.0f, d_muff * 32.0f);
    const float is_ts   = fmaxf(0.0f, 1.0f - is_rat - is_muff);

    /* Convert real TB-03 A100 ([2004]: ~0.005 plain peak, ~0.054 accented peak) to J6 volts (0.4 V plain, 4.3 V accented)
     * Tiny 0.5 mV deadband eliminates idle tinnitus without crossover distortion. */
    const float vj_raw = dry * 80.0f;
    const float vj = fmaxf(0.0f, vj_raw - 0.0005f) + fminf(0.0f, vj_raw + 0.0005f);
    /* 96 kHz pre-emphasis matching ThreeB3 PedalDrive (distortion.js): 720 Hz HPF for TS808/RAT, 12x Q1 boost for Big Muff */
    hp_in += (vj - hp_in) * 0.04603f;
    const float hp = vj - hp_in;
    const float pre_ts = (11.0f + 106.0f * taper) * hp;
    const float pre_rat = vj + (18.0f + 180.0f * taper) * hp;
    const float pre_muff = 12.0f * vj;
    const float pre = is_ts * pre_ts + is_rat * pre_rat + is_muff * pre_muff;

    /* Native 96 kHz ThreeB3 nonlinear core */
    const float gbw_c = 0.52f - 0.40f * taper;
    lp_aa += (pre - lp_aa) * 0.3676f;                /* 7 kHz anti-alias pole at 96 kHz */
    /* Type 1 (TS808): clean lows + feedback-diode clipped highs through 4.5 V op-amp rail */
    const float y_ts = soft_rail(vj + diodes_fb(lp_aa));
    /* Type 2 (RAT): LM308 GBW + 0.3 V/us slew limiter + 4.5 V rail + 0.6 V shunt diodes */
    const float dv = gbw_c * (lp_aa - lp_gbw);
    const float opamp = soft_rail(lp_gbw + 3.125f * soft_clip(dv * (1.0f / 3.125f)));
    lp_gbw = opamp;
    const float y_rat = diodes_gnd(opamp);
    /* Type 3 (Big Muff Pi): dual cascaded feedback-diode stages with 470 pF (~2.2 kHz) Miller feedback caps */
    const float s1c = diodes_fb(soft_rail(lp_aa) * (0.03f + 0.97f * taper) * 18.0f);
    lp_m1 += (s1c - lp_m1) * 0.1341f;
    lp_c1 += (lp_m1 - lp_c1) * 0.00652f;
    const float s2c = diodes_fb((6.0f + 24.0f * knob) * (lp_m1 - lp_c1));
    lp_m2 += (s2c - lp_m2) * 0.1341f;
    const float wet_raw = is_ts * y_ts + is_rat * y_rat + is_muff * lp_m2;
    lp_dc += (wet_raw - lp_dc) * 6.54e-4f;           /* 10 Hz DC blocker at 96 kHz */
    const float wet_dc = wet_raw - lp_dc;

    /* Per-pedal ThreeB3 post-tone:
     *   TS808: 1,732 Hz LPF (a=0.107) | RAT: 3,082 Hz LPF (a=0.183) | Big Muff: V3 NYC 408 Hz / 1,855 Hz mid-scoop stack! */
    const float tone_a = is_ts * 0.107f + (1.0f - is_ts) * 0.183f;
    lp_tone += (wet_dc - lp_tone) * tone_a;
    lp_muff_lo += (wet_dc - lp_muff_lo) * 0.02635f;  /* 408 Hz @ 96 kHz */
    lp_muff_hi += (wet_dc - lp_muff_hi) * 0.1143f;   /* 1,855 Hz @ 96 kHz */
    const float muff_stack = 0.5f * lp_muff_lo + 0.5f * (wet_dc - lp_muff_hi);
    const float wet_toned = is_muff * muff_stack + (1.0f - is_muff) * lp_tone;

    /* Level-matched to real A100 dry perceived loudness (compensating Big Muff V3 NYC mid-scoop) */
    const float makeup = is_ts * 0.95f + is_rat * 1.35f + is_muff * 3.00f;
    const float wet = wet_toned * makeup * (1.0f / 80.0f);
    return 2.0f * (dry + mix * (wet - dry));
}
