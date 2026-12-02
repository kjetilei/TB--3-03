/* TB-03 knob words -> Prm, in the DSP. The TB-03's ARM writes mapped words (C019 cutoff, C01A resonance, C01B env mod, C00D decay, C01C accent level); this turns them back into the
 * variant's parameters (ThreeB3's pot law, full resonance range) with no compares: min / max, one reciprocal for the resonance network, two polynomial branches for the
 * cutoff and env mod taper (gen_maps.py, local data). Resistances in megohm to keep the numbers near 1. Needs tb303dsp_core.h first. */
#ifndef TB303DSP_MAPS_H
#define TB303DSP_MAPS_H
#include "gen/tb303dsp_cmaps.h"

static inline float map_horner(const float *c, int n, float x) { float y = c[0]; for (int i = 1; i < n; i++) y = y * x + c[i]; return y; }
/* C019 / C01B -> the tapered wiper c, e of the kernel */
static inline float map_taper(float C) { return map_horner(map_pa, MAP_NA, fminf(C, MAP_CK)) + map_horner(map_pb, MAP_NB, fmaxf(C, MAP_CK)) - MAP_PBK; }

#ifdef LEAN   /* instruction-lean forms (TB-03 hardware build): the panel position as one polynomial of C, the taper as min / max; the resonance network as polynomials of res (gen_lean.py) */
static inline float map_taper_lean(float C) { const float u = map_horner(map_pu, MAP_NU, C); return 0.3f * fminf(u, 0.5f) + 1.7f * fmaxf(u - 0.5f, 0.0f); }
static inline void map_fill(Prm *p, float c019, float c01a, float c01b, float c00d, float c01c)
{
    p->c = map_taper_lean(c019); p->e = map_taper_lean(c01b);
    const float res = fminf(fmaxf((c01a - 30.0f / 255.0f) * (255.0f / 225.0f), 0.0f), 1.0f);
    p->res = res; p->w1 = map_horner(rm_w1, RM_N_W1, res);
    p->w2 = B10 * (1.0f - p->w1); p->rth = 0.1f * (1.0f - p->w1); p->rtot = p->rth + 0.047f + 0.05f * res;   /* exact from w1 = R72 / (R72 + rb3): rth / R72 = 1 - w1 */
    p->ki = DT_S * p->w1; p->kb = 10.0f * DT_S * p->w1; p->kfb = map_horner(rm_kfb, RM_N_KFB, res); p->gres = map_horner(rm_gres, RM_N_GRES, res);
    const float u = c00d, tp = 0.3f * fminf(u, 0.5f) + 1.7f * fmaxf(u - 0.5f, 0.0f);
    const float v = fminf(tp, 0.8f) + 1e-6f;
    p->megrate = 1.0f / ((MEG_R0 * 1e-6f + v) * MEG_C * MEG_CK);
    const float a = c01c, g = ACC_G * a * (1.0f - a);
    p->acck = KAPPA * a / (1.0f + g); p->accb = g * ACC_VD / (1.0f + g);
}
#else
/* the resonance network of ThreeB3's control path as a function of res = pot position (0..1): the same values as prm_w1 ... prm_kb of tb303dsp_core.h */
static inline void map_fill(Prm *p, float c019, float c01a, float c01b, float c00d, float c01c)
{
    p->c = map_taper(c019); p->e = map_taper(c01b);
    const float res = fminf(fmaxf((c01a - 30.0f / 255.0f) * (255.0f / 225.0f), 0.0f), 1.0f);            /* C01A = 30/255 + 225/255 res */
    const float rb3 = fmaxf(0.05f * (1.0f - res), 1e-6f), inv = 1.0f / (rb3 + 0.1f), w1 = 0.1f * inv;     /* rb3 and R72 (0.1 MOhm) */
    p->res = res; p->w1 = w1; p->w2 = B10 * rb3 * inv; p->rth = rb3 * w1;
    p->rtot = p->rth + 0.047f + fmaxf(0.05f * res, 1e-6f);
    p->ki = DT_S * w1; p->kb = 10.0f * DT_S * w1;
    p->kfb = F_KMAX * K_EXP2(F_PEXP * K_LOG2(fmaxf(res, 0.001f)));
    /* gres: piecewise linear through (0, .0209) (.4, .03196) (.7, .04121) (.9, .05002) (1, .05626) */
    p->gres = 0.0209f + 0.02765f * fminf(res, 0.4f) + 0.030833f * fminf(fmaxf(res - 0.4f, 0.0f), 0.3f) + 0.04405f * fminf(fmaxf(res - 0.7f, 0.0f), 0.2f) + 0.0624f * fmaxf(res - 0.9f, 0.0f);
    const float u = c00d, tp = 0.3f * fminf(u, 0.5f) + 1.7f * fmaxf(u - 0.5f, 0.0f);                       /* prm_taper without a compare */
    const float v = fminf(tp, 0.8f) + 1e-6f;                                                               /* decay pot, MOhm (capped at 0.8) */
    p->megrate = 1.0f / ((MEG_R0 * 1e-6f + v) * MEG_C * MEG_CK);
    const float a = c01c, g = ACC_G * a * (1.0f - a);
    p->acck = KAPPA * a / (1.0f + g); p->accb = g * ACC_VD / (1.0f + g);
}
#endif
#endif
