/* tb303dsp_core.h: the DSP-sized form of the reduced ThreeB3 TB-303 voice (see tb303dsp.c for the double-precision reference and
 * the derivation of every constant). One call = one 96 kHz sample, float32, no loops over the control state: written so s1cc can compile it
 * (branches become blends; tanh / exp2 / log2 are fitted by the compiler) and so a native harness can run it on the Acidvoice take.
 *
 * Controls: the knob-only values (tapers, resonance gains, MEG time constants) are tables of ONE knob each, computed on the ARM side / PC
 * (S1_PARAM in the s1cc kernel, the harness computes the same functions): prm_*(u), u = knob position 0..1.
 * Per-sample inputs: trig (1 on the first sample of a note), accent (0/1, latched at the trigger), gate (0/1), inc (phase step f0/96000).
 */
#ifndef TB303DSP_CORE_H
#define TB303DSP_CORE_H
#include "tb303dsp_poly.h"
#include "tb303dsp_sq.h"

/* function layer: on the DSP the compiler's native ops (exp 10 ops, log2 9, recip 4, floor 1); natively libm */
#ifdef TB303_S1OPS
#define K_EXP(x) s1_exp(x)
#define K_EXP2(x) s1_exp2(x)
#define K_LOG2(x) s1_log2(x)
#define K_FLOOR(x) s1_floor(x)
#define K_CLAMP1(x) s1_clamp(x)
#define K_RANGE(x, lo, hi) s1_range((x), (lo), (hi))
#else
#define K_EXP(x) expf(x)
#define K_EXP2(x) exp2f(x)
#define K_LOG2(x) log2f(x)
#define K_FLOOR(x) floorf(x)
#define K_CLAMP1(x) ((x) > 1.0f ? 1.0f : ((x) < -1.0f ? -1.0f : (x)))
#define K_RANGE(x, lo, hi) (x)
#endif
/* tanh: libm (TANH_MODE 0), Pade [3/2] clamped (1: exact +-1 from |x| = 3, about 2 % error at the knee), or Lambert [7/6] clamped (2, < 1e-3 below |x| = 4.9) */
#ifndef TANH_MODE
#define TANH_MODE 3
#endif
#ifdef TB303_S1OPS
#define K_CLAMP4(x) (4.0f * s1_clamp(0.25f * (x)))
#else
#define K_CLAMP4(x) ((x) > 4.0f ? 4.0f : ((x) < -4.0f ? -4.0f : (x)))
#endif
static inline float tanh_k(float x)
{
#if TANH_MODE == 0
    return tanhf(x);
#elif TANH_MODE == 3
    /* Lambert [5/4] on |x| <= 4 (error < 4e-4, reaches 1 at 3.9): every intermediate stays below 12000, which the DSP's value ranges need */
    const float xc = K_CLAMP4(x), x2 = xc * xc;
    const float y = xc * (945.0f + x2 * (105.0f + x2)) / (945.0f + x2 * (420.0f + 15.0f * x2));
    return K_CLAMP1(y);
#elif TANH_MODE == 1
    const float x2 = x * x, y = x * (27.0f + x2) / (27.0f + 9.0f * x2);
    return K_CLAMP1(y);
#else
    const float x2 = x * x;
    const float y = x * (135135.0f + x2 * (17325.0f + x2 * (378.0f + x2))) / (135135.0f + x2 * (62370.0f + x2 * (3150.0f + 28.0f * x2)));
    return K_CLAMP1(y);
#endif
}
#ifdef OSUB2_192K
/* Division-free strictly monotonic odd polynomial on |x| <= 1.0 (max err < 5e-4 on |x| <= 0.5): ladder stage diffs never exceed ~0.5 */
static inline float tanh_stage(float x)
{
    const float xc = K_CLAMP1(x), x2 = xc * xc;
    return xc * (1.0f + x2 * (-0.3312f + 0.1030f * x2));
}
#endif

#ifndef OSUB
#define OSUB 1                    /* filter substeps per sample */
#endif
#ifndef WCAP
#define WCAP 0.45f                /* cap of the stage rate alpha tail dt (tail 135 uA at 96 kHz): above it the one-step RK2 is no longer a filter (stage rate near 1 per sample); against a fine-step run of the same kernel the cap leaves 0.5 dB band error where uncapped one step has 5.9 dB (step_cmp.py); the fit range of F_ALPHA ends at 125 uA, so the Acidvoice take is unaffected */
#endif
#ifndef STEP_MODE
#define STEP_MODE 0               /* 0: midpoint RK2 per substep with the F_WQ rate correction; 1: one Euler step with the exact per-stage decay (experiment) */
#endif
#define DT_S (1.0f / 96000.0f)
#define LN2F 0.69314718f

/* control network: MEG, accent wiper, C13, cutoff-tail law */
#define VPK 10.1703f
#define V0 -0.0304f
#define S_SP 0.0127f
#define IS_UA 5e-4f               /* diode saturation current in uA (units uA, MOhm, V keep every DSP value near 1) */
#define NVT_D 0.043421f           /* 1.69 * 25.692579 mV */
#define R46 47e3f
#define R72 100e3f
#define C13F 1e-6f
#define B10 3.27f
#define GAIN_C13 1.15f
#define TAIL_TRIM 0.052f          /* median octave bias of the reduced control against the probe (ctlstat.py: +0.05 saw, +0.055-0.063 square) */
#define KAPPA 0.992f
#define MEG_C 1.1669f
#ifndef MEG_R0
#define MEG_R0 76.8e3f            /* series resistance of the MEG discharge besides the decay pot, ohm; the engine's time to fall to 6 V is linear in the pot resistance (meg_decay.py: 0.0413 s + 5.38e-7 s/ohm), i.e. 76.8 k and a capacitor 0.876 of the older 68 k / 1.0 pair, which ran 7-13 % slow */
#define MEG_CK 0.876f
#endif
/* VCA envelope and OTA tail */
#ifndef HK
#define HK 16.08898f
#endif
#define HW0 1.21579f
#define HS 0.23866f
#define HL 26.31148f
#define TA 0.006108f
#define TR 0.006745f
#define X0 0.165426f
#define PW 0.470234f
#ifdef VCA_SMOOTH
/* physical BJT/diode turn-on for Q2 (fitted to ThreeB3 ControlCircuit q2_ic_A): replaces the infinite-slope z^PW power law and resets droop only after the VCA is closed */
#ifndef TA_VCA
#define TA_VCA 0.002483f
#endif
#ifndef TR_VCA
#define TR_VCA 0.008222f
#endif
#ifndef X0_VCA
#define X0_VCA 0.1664f
#endif
#ifndef S_VCA
#define S_VCA 0.015f
#endif
#ifndef TG_LP
#define TG_LP 0.0006f             /* 0.6 ms RC gate smoothing (R133/C42): removes the 1st-derivative corner at gate_d fall */
#endif
#define VCA_SP6 4.832e-5f         /* horner(sp_c, 6.0): exact floor of LEAN softplus at |a| >= 6 */
#define VCA_ZERO_X (X0_VCA - 6.0f * S_VCA)
#endif
#ifndef DROOP_A
#define Q0 49.2f                  /* uA at the start of a gate, before the droop (ThreeB3's engine; the older fit on 100 ms notes gave 46.4: -DQ0=46.4f -DDROOP_A=0 -DDROOP_B=0 restores it) */
#define DROOP_A 0.866f            /* q2 droops during a held gate as exp(-(DROOP_A t + DROOP_B t^2)) in log2 units, t in s: 0.600 / 0.0603 per s in ln units, rms 0.08 uA over 2.4 s (q2_droop_fit.py) */
#define DROOP_B 0.0870f
#endif
#define ACC_LAG 0.0148f           /* 1 - exp(-1/96000 / 0.7 ms) per pole */
#define GATE_DELAY 233            /* samples: the fit's 2.1 ms plus half a 64-sample chunk of quantisation */
/* pitch network (ThreeB3 pitch.cpp: C35 follows the pitch voltage through the ladder's Thevenin resistance when slide is on, tau 22.022 ms, through the 100 ohm buffer path otherwise, tau 22 us) */
#define SLIDE_A 4.7288e-4f        /* 1 - exp(-1 / (96000 * 22.022 ms)) */
#define FAST_A 0.37738f           /* 1 - exp(-1 / (96000 * 22 us)) */
#define LOG2_F0_FS -9.769387f     /* log2(110 Hz / 96000 Hz): phase increment = 2^(cv + this) */
/* filter */
#define F_A 0.5012975607880545f
#define F_ALPHA 320.36f           /* fit_filter.py gave 310.9; the large-signal oracle bands (lsig_fit.py, lsig_grid5.py: 24 cases, tail 25..125 uA) want exp(0.03) more at 96 kHz RK2 */
#ifndef F_WQ
#define F_WQ 0.4f                 /* stage rate x (1 + F_WQ wd^2), wd = alpha tail / fs: the explicit 96 kHz solver pulls the ring low at high tail */
#endif
#ifndef F_KQ
#define F_KQ 0.0f                 /* feedback gain x (1 + F_KQ wd^2): keeps the high-tail ring (8 kHz at 125 uA) alive as in the 29-node oracle */
#endif
#ifndef F_KMAX
#define F_KMAX 12.17190591837628f
#endif
#define F_PEXP 1.2111493585303283f
#define F_HPFB 1.8783830576302492f
#ifndef F_KAP
#define F_KAP 1.1912034332614099f
#endif
#define F_HPOUT 66.87347319979209f
#define F_LEAD 0.0f               /* feedback phase lead in samples: cancels part of the one-sample loop delay of the 96 kHz solver */
#define F_GAIN 3.6195f
#ifndef F_LGB
#define F_LGB 0.106f              /* pass-band gain falls at low tail: the 29-node oracle (lo_cmp.py, model minus oracle: +3.0 dB at 2.4 uA, +2.3 at 3.5, +1.3 at 6, +0.4 at 12) is 0.71, 0.77, 0.86, 0.95 of the model: linear in log2 tail, g = F_LGA + F_LGB log2(tail / A), clamped to 0.4..1; F_LGB 0 disables */
#endif
#ifndef F_LGA
#define F_LGA 2.687f
#endif
#define PERV_SQ 0.20f             /* pair units per volt of the square node: fit_filter.py sq gives 0.218 (edge aliasing in that fit raises it), the saw implies 0.194 */
#ifndef J_FC
/* J6 coupling high-pass corner (Hz) against the resonance pot: the best match to ThreeB3's engine on the C1 notes (fcfit.py) is 55-60 Hz at resonance 0, about 90 at 0.25-0.75, 135 and above at 1 */
#define J_FC_LO 57.0f
#define J_FC_MID 90.0f
#define J_FC_HI 140.0f
#endif
#ifdef TB03_LEVEL   /* the TB-03 build: ~1/9 output scaling matches the host bus level feeding Chip 0 */
#define OUT_SCALE 0.0344f
#else
#define OUT_SCALE 0.31f
#endif
#ifdef CLIP_VOL07
/* ThreeB3 default VR8 volume (0.7) scales s_lin by ~0.62 before the J6 -2.6 V floor; scaling (F, K, C) by 1/0.62 preserves OUT_SCALE and eliminates premature accent hard-clipping */
#define CLIP_F 4.1739f
#define CLIP_K 0.3574f
#define CLIP_C 0.0093f
#else
#define CLIP_F 2.6379f
#define CLIP_K 0.1435f
#define CLIP_C 0.045f
#endif

/* ---- knob tables (one knob each) ---- */
static inline float prm_taper(float u) { return u < 0.5f ? 0.3f * u : 0.15f + 0.85f * (2.0f * u - 1.0f); }
static inline float prm_rb3(float res) { float r = 50e3f * (1.0f - res); return r > 1.0f ? r : 1.0f; }
static inline float prm_rleg(float res) { float r = 50e3f * res; return R46 + (r > 1.0f ? r : 1.0f); }
static inline float rth_ohm(float res) { return 1.0f / (1.0f / prm_rb3(res) + 1.0f / R72); }
static inline float prm_rth(float res) { return rth_ohm(res) * 1e-6f; }                          /* MOhm */
static inline float prm_w1(float res) { return rth_ohm(res) / prm_rb3(res); }                 /* aux = c13 w1 + w2 + i rth */
static inline float prm_w2(float res) { return rth_ohm(res) * (B10 / R72); }
static inline float prm_rtot(float res) { return (rth_ohm(res) + prm_rleg(res)) * 1e-6f; }      /* MOhm */
/* C13: dc13/dt = (i + (B10 - c13) / R72) / (C13 (1 + rb3 / R72)): the diode current charges it whatever rb3 is (uA in, per-sample steps) */
static inline float prm_ki(float res) { return 1e-6f * DT_S / (C13F * (1.0f + prm_rb3(res) / R72)); }
static inline float prm_kb(float res) { return DT_S / (R72 * C13F * (1.0f + prm_rb3(res) / R72)); }
static inline float prm_kfb(float res) { return F_KMAX * powf(res, F_PEXP); }
static inline float prm_gres(float r)
{
    static const float gx[5] = {0.0f, 0.4f, 0.7f, 0.9f, 1.0f}, gv[5] = {0.0209f, 0.03196f, 0.04121f, 0.05002f, 0.05626f};
    int i = 0;
    while (i < 3 && r > gx[i + 1]) i++;
    return gv[i] + (gv[i + 1] - gv[i]) * (r - gx[i]) / (gx[i + 1] - gx[i]);
}
static inline float prm_megrate(float dec) { float v = 1e6f * prm_taper(dec); v = (v < 0.8e6f ? v : 0.8e6f) + 1.0f; return 1.0f / ((MEG_R0 + v) * 1e-6f * MEG_C * MEG_CK); }
#define MEGRATE_ACC (1.0f / ((MEG_R0 + 200.0f) * 1e-6f * MEG_C * MEG_CK))
/* accent wiper: VR7 (50 k) is a divider from the MEG buffer, loaded by R119 into a node near Vd (wip_fit2.py fits ThreeB3's own wiper: a .9928, R119 63.6 k, Vd .886 V; rms .07 V against .17 V for the linear map) */
#define ACC_G 0.78609f           /* 50 k / 63.6 k */
#define ACC_VD 0.886f
static inline float prm_acck(float acc) { return KAPPA * acc / (1.0f + ACC_G * acc * (1.0f - acc)); }
static inline float prm_accb(float acc) { const float g = ACC_G * acc * (1.0f - acc); return g * ACC_VD / (1.0f + g); }

/* ---- the voice ---- */
static float meg, c13, i_d, x_vca, ph, v0, v1, v2, v3, zh, zprev, hps, hps_p, yprev, jh, jprev, gate_last, gate_d, acc1, acc2, acc3, cvg, cvt_prev, slide_on, tg;
#ifdef VCA_SMOOTH
static float g_lp;
#endif
#ifdef TB03_OUTS
static float inc_s;   /* the phase step: Roland's voice hands the second DSP A000 = osc_pitch = cvg + 2.75 and A101 = A102 = A103 = saw_freq = 2^(osc_pitch - 4.75) = inc * 218.18 (tools/tb03_bq2.py on Roland's program) */
#endif
#ifdef TB303_DEBUG
static float dbg_tail, dbg_q2, dbg_vw, dbg_cv, dbg_tail_ovr;
#endif
static int gate_cnt;

#ifdef LEAN   /* s ln(1 + e^(x/s)) = s (max(a, 0) + g(|a|)); g(b) = ln(1 + e^-b) - g(SP_B) as a polynomial on [0, SP_B] (gen_lean.py, error 5e-5 s, 2.5e-3 s beyond), instead of an exp and a log2 */
#include "tb303dsp_lean.h"
static inline float softplus_s(float x, float s) {
    const float a = x * (1.0f / s), b = fminf(fmaxf(a, -a), SP_B);
    float g = sp_c[0];
    for (int i = 1; i < SP_N; i++) g = g * b + sp_c[i];
    return s * (fmaxf(a, 0.0f) + g);
}
#else
static inline float softplus_s(float x, float s) { /* s ln(1 + e^(x/s)) */
    float a = x / s, ab = a < 0 ? -a : a;
    return s * (LN2F * K_LOG2(1.0f + K_EXP(-ab)) + (a > 0 ? a : 0.0f));
}
#endif
static inline float blep(float t, float dt)
{
    if (t < dt) { t /= dt; return t + t - t * t - 1.0f; }
    if (t > 1.0f - dt) { t = (t - 1.0f) / dt; return t * t + t + t + 1.0f; }
    return 0.0f;
}

/* one sample. knob-derived values are passed in (the s1cc kernel reads them with s1_param). */
typedef struct { float c, e, res, w1, w2, rth, rtot, ki, kb, kfb, gres, megrate, acck, accb, sq, tm3; } Prm;   /* tm3: octaves added to log2(tail), the TM3 cutoff trim, 0 = 175 k */
/* ThreeB3's stock TM3 is 235 k (tail ~ 1 / (TM3 + 111.6 k), tm3_law.py): -0.2742 octave against 175 k, the Acidvoice unit's trim that the cutoff polynomials were fitted at */
#define TM3_OCT_STOCK (-0.2742f)

/* inputs per sample: gate 0 / 1, accent 0 / 1 (the level of the current note, as the sequencer sets it at every note start, slid notes included), cv_t = pitch in octaves re 110 Hz */
static float tb303_tick(const Prm *p, float gate, float accent, float cv_t)
{
    /* -- trigger and slide from the gate: a rising gate is a new note (MEG restarts, slide ends); a pitch change while the gate stays high is a slid note and the slide lasts until the next note starts (ThreeB3 releases it at the end of the receiver's step, the TB-03 ARM sets it per note-on) -- */
    /* gate, slide and accent are 0 / 1 arithmetic, not compares: s1cc folds a compare that its profiling never sees flip */
    const float rise = fmaxf(gate - gate_last, 0.0f);
    const float dcv = cv_t - cvt_prev, moved = gate_last * fminf(1.0f, fmaxf(dcv, -dcv) * 1000.0f);
    slide_on = (1.0f - rise) * fmaxf(slide_on, moved);   /* was min(1, slide_on + moved): s1cc folded that min (profiling never saw a second pitch move inside a slide), the sum reached 2 and cvg blew up on a chain of two slides (tb03_emu.py, 2026-11-23) */
    cvt_prev = cv_t;
    cvg += (cv_t - cvg) * (FAST_A + (SLIDE_A - FAST_A) * slide_on);
    const float inc_now = K_EXP2(cvg + LOG2_F0_FS), cv_in = cvg;
#ifdef TB03_OUTS
    const float inc = inc_s; inc_s = inc_now;   /* the oscillator uses last sample's step: its state word is the second DSP's saw_freq / 218.18 (tools/tb03_hw_build.py), a pitch lag of one sample */
#else
    const float inc = inc_now;
#endif
    /* -- MEG, accent wiper, diode node (one warm-started Newton step per sample), C13 -- */
    meg += rise * (VPK - meg);
    const float last_ac = accent;
    const float vw = last_ac > 0.5f ? p->acck * meg + p->accb : 0.0f;
    const float vth = c13 * p->w1 + p->w2;
    float di = 0.0f;
    if (vw > 0.2f) {
        const float x = vw - vth;
        const float f = x - i_d * p->rtot - NVT_D * LN2F * K_LOG2(1.0f + i_d * (1.0f / IS_UA));
        const float dd = IS_UA + i_d;   /* the log's slope is floored at 1/0.05 MOhm: no division by a tiny value on the DSP; Newton still converges (from i = 0 in two steps) */
        const float df = -p->rtot - NVT_D / K_RANGE(dd > 0.05f ? dd : 0.05f, 0.05f, 400.0f);
        di = i_d - f / df; di = di > 0.0f ? di : 0.0f;
    }
    i_d = di;
    const float aux = vth + di * p->rth;
    /* -- cutoff tail current (uA): log2 tail = a(c,e) + b(c,e) MEG + 1.15 (aux - C0(c,e)) -- */
    const float c = p->c, e = p->e;
    const float pa = ((CA_03 * e + CA_02) * e + CA_01) * e + CA_00 + c * (((CA_12 * e + CA_11) * e + CA_10) + c * ((CA_21 * e + CA_20) + c * CA_30)) + p->tm3;
    const float pb = ((CB_03 * e + CB_02) * e + CB_01) * e + CB_00 + c * (((CB_12 * e + CB_11) * e + CB_10) + c * ((CB_21 * e + CB_20) + c * CB_30));
    const float pc = ((CC_03 * e + CC_02) * e + CC_01) * e + CC_00 + c * (((CC_12 * e + CC_11) * e + CC_10) + c * ((CC_21 * e + CC_20) + c * CC_30));
    const float lt = pa + pb * meg + GAIN_C13 * (aux - pc) - TAIL_TRIM;   /* log2 of the tail current in A */
    float tail = 1e6f * K_EXP2(lt);
#ifdef TB303_DEBUG
    if (dbg_tail_ovr > 0.0f) tail = dbg_tail_ovr;   /* diagnostic: ThreeB3's own tail current (uA) replaces the control law */
#endif
    /* -- state advance: C13, MEG -- */
    c13 += di * p->ki + (B10 - c13) * p->kb;
    meg -= softplus_s(meg - V0, S_SP) * (last_ac > 0.5f ? MEGRATE_ACC : p->megrate) * DT_S;
    /* -- VCA: gate delayed by 2.1 ms, attack / release state, OTA tail current -- */
    if (gate != gate_last) { gate_last = gate; gate_cnt = 0; }
    if (gate_cnt < GATE_DELAY) gate_cnt++; else gate_d = gate_last;
    const float tgt = gate_d;
#ifdef VCA_SMOOTH
    g_lp += (tgt - g_lp) * (1.0f - expf(-DT_S / TG_LP));
    x_vca += (g_lp - x_vca) * (g_lp > x_vca ? (1.0f - expf(-DT_S / TA_VCA)) : (1.0f - expf(-DT_S / TR_VCA)));
    const float vca_open = x_vca > VCA_ZERO_X ? 1.0f : 0.0f;
    tg = fminf(vca_open * (tg + gate_d * DT_S), 10.0f);   /* hold droop during release; reset only once vca_g is 0 */
    const float vca_g = fmaxf(softplus_s(x_vca - X0_VCA, S_VCA) - S_VCA * VCA_SP6, 0.0f) * (1.0f / (1.0f - X0_VCA));
    const float u = softplus_s(vw - HW0, HS);
    const float acc_in = HK * u / (1.0f + u * (1.0f / HL));
    acc1 += (acc_in - acc1) * ACC_LAG; acc2 += (acc1 - acc2) * ACC_LAG; acc3 += (acc2 - acc3) * ACC_LAG;
    const float q2 = Q0 * K_EXP2(-(DROOP_A + DROOP_B * tg) * tg) * vca_g + acc3;
#else
    tg = fminf(gate_d * (tg + DT_S), 10.0f);   /* seconds since the delayed gate rose; the VCA's coupling recharges within a gate gap */
    x_vca += (tgt - x_vca) * (tgt > x_vca ? (1.0f - expf(-DT_S / TA)) : (1.0f - expf(-DT_S / TR)));
    float z = (x_vca - X0) * (1.0f / (1.0f - X0)); z = z < 6.1e-5f ? 6.1e-5f : (z > 1.0f ? 1.0f : z);   /* floor 2^-14: log2 stays in the DSP's range */
    const float u = softplus_s(vw - HW0, HS);
    const float acc_in = HK * u / (1.0f + u * (1.0f / HL));
    acc1 += (acc_in - acc1) * ACC_LAG; acc2 += (acc1 - acc2) * ACC_LAG; acc3 += (acc2 - acc3) * ACC_LAG;   /* the accent term reaches the OTA after a delay-like lag */
    const float q2 = Q0 * K_EXP2(-(DROOP_A + DROOP_B * tg) * tg) * (K_EXP2(PW * K_LOG2(z)) - 0.01046f) * 1.01057f + acc3;
#endif
#ifdef TB303_DEBUG
    dbg_tail = tail; dbg_q2 = q2; dbg_vw = vw; dbg_cv = cvg;
#endif
    /* -- oscillator (PolyBLEP of the reset step; square: both edges) -- */
    ph += inc; ph -= K_FLOOR(ph);
#ifdef OSUB2_192K
    const float bl = blep(ph, inc);
#endif
    float drive;
    if (p->sq < 0.5f) drive = F_A * (1.0f - 2.0f * ph +
#ifdef OSUB2_192K
        bl
#else
        blep(ph, inc)
#endif
    );
    else {   /* ThreeB3's q8 collector: low until the pitch-dependent step phase d, then a step to vs and a linear slope to ve at the reset (polys of cv = log2(f / 110 Hz)) */
        float cv = fminf(fmaxf(cv_in, -2.0f), 2.5f);   /* the node fit covers C1 (cv -1.75) to MIDI 81 (cv 2.5); min / max, not compares, so s1cc keeps them */
        const float d = ((SQ_D3 * cv + SQ_D2) * cv + SQ_D1) * cv + SQ_D0, vs = ((SQ_VS3 * cv + SQ_VS2) * cv + SQ_VS1) * cv + SQ_VS0, ve = ((SQ_VE3 * cv + SQ_VE2) * cv + SQ_VE1) * cv + SQ_VE0;
        const float mean = SQ_LO * d + 0.5f * (1.0f - d) * (vs + ve);
        float u = (ph - d + 0.015f) * (1.0f / 0.03f); u = u < 0.0f ? 0.0f : (u > 1.0f ? 1.0f : u);   /* the rising edge is a smooth S, about 1.1 % of the period for 10-90 %; the fall at the reset is hard */
        const float top = vs + (ve - vs) * (ph - d) / (1.0f - d);
        const float q = SQ_LO + (top - SQ_LO) * (u * u * (3.0f - 2.0f * u));
        drive = PERV_SQ * (q - mean - 0.5f * (ve - SQ_LO) *
#ifdef OSUB2_192K
            bl
#else
            blep(ph, inc)
#endif
        );
    }
    /* -- Q12 pair, balanced 4-stage ladder, Q21 readout, resonance return -- */
    const float dts = DT_S / (float)OSUB, wd0 = fminf(F_ALPHA * tail * dts, WCAP), wd = wd0 * (1.0f + F_WQ * wd0 * wd0), kfb = p->kfb * (1.0f + F_KQ * wd0 * wd0);
    const float w0 = wd * (33.0f / 18.0f), w1 = wd;
#if STEP_MODE == 1
    const float g0 = 1.0f - expf(-wd0 * (33.0f / 18.0f)), g1 = 1.0f - expf(-wd0);   /* exact decay of one stage per step */
#endif
    const float a_hp = expf(-6.2831853f * F_HPFB * dts), a_ho = expf(-6.2831853f * F_HPOUT * dts);
    float ysum = 0.0f;
    for (int n = 0; n < OSUB; n++) {
        zh = a_ho * (zh + v3 - zprev); zprev = v3;
#ifdef OSUB2_192K
        const float yz = K_CLAMP1(F_KAP * zh), y = yz * (1.0f - 0.3333333f * yz * yz);
        hps = a_hp * (hps + y - yprev); yprev = y;
        const float i0 = tanh_k(drive - kfb * hps);
        const float t01 = tanh_stage(v0 - v1), t12 = tanh_stage(v1 - v2), t23 = tanh_stage(v2 - v3), t3 = tanh_stage(v3);
        const float m0 = v0 + 0.5f * w0 * (i0 - t01), m1 = v1 + 0.5f * w1 * (t01 - t12), m2 = v2 + 0.5f * w1 * (t12 - t23), m3 = v3 + 0.5f * w1 * (t23 - t3);
        const float s01 = tanh_stage(m0 - m1), s12 = tanh_stage(m1 - m2), s23 = tanh_stage(m2 - m3), s3 = tanh_stage(m3);
        v0 += w0 * (i0 - s01); v1 += w1 * (s01 - s12); v2 += w1 * (s12 - s23); v3 += w1 * (s23 - s3);
#else
        const float y = tanh_k(F_KAP * zh);
        hps = a_hp * (hps + y - yprev); yprev = y;
        const float i0 = tanh_k(drive - kfb * (hps + F_LEAD * (hps - hps_p)));
        hps_p = hps;
        const float t01 = tanh_k(v0 - v1), t12 = tanh_k(v1 - v2), t23 = tanh_k(v2 - v3), t3 = tanh_k(v3);
#if STEP_MODE == 1
        v0 += g0 * (i0 - t01); v1 += g1 * (t01 - t12); v2 += g1 * (t12 - t23); v3 += g1 * (t23 - t3);
#else
        const float m0 = v0 + 0.5f * w0 * (i0 - t01), m1 = v1 + 0.5f * w1 * (t01 - t12), m2 = v2 + 0.5f * w1 * (t12 - t23), m3 = v3 + 0.5f * w1 * (t23 - t3);
        const float s01 = tanh_k(m0 - m1), s12 = tanh_k(m1 - m2), s23 = tanh_k(m2 - m3), s3 = tanh_k(m3);
        v0 += w0 * (i0 - s01); v1 += w1 * (s01 - s12); v2 += w1 * (s12 - s23); v3 += w1 * (s23 - s3);
#endif
#endif
        ysum += y;
    }
    /* -- J6: VCA input network = high-pass of the filter output, times the OTA tail and the resonance-dependent loading -- */
    const float c14 = F_GAIN * ysum * (1.0f / (float)OSUB) * fmaxf(0.4f, fminf(1.0f, F_LGA + F_LGB * lt));
#ifdef J_FC
    const float jfc = J_FC;
#else
    const float jfc = J_FC_LO + (J_FC_MID - J_FC_LO) * fminf(p->res * (1.0f / 0.3f), 1.0f) + (J_FC_HI - J_FC_MID) * fminf(fmaxf((p->res - 0.7f) * (1.0f / 0.3f), 0.0f), 1.0f);
#endif
    const float a1 = 1.0f - 6.2831853f * jfc * DT_S;   /* exp(-x) to second order: the corner is far below the sample rate */
    jh = a1 * (jh + c14 - jprev); jprev = c14;
    const float s_lin = -p->gres * q2 * jh;
    /* output limiter measured on ThreeB3 (clip_model.py): J6 floors at -2.64 with a soft knee, mild compression above zero */
    const float yl = -CLIP_F + softplus_s(s_lin + CLIP_F, CLIP_K);
    return (yl > 0.0f ? yl / (1.0f + CLIP_C * yl) : yl) * OUT_SCALE;
}
#endif
