/* tb303dsp_tb03hw.c: the voice as a replacement for the TB-03's own voice DSP program (set 0x6014E184): the TB-03 ARM writes the knob words (C019 cutoff, C01A resonance, C01B env mod, C00D decay,
 * C01C accent, C010 tune, C02A square level) and the note inputs (A104 pitch, A105 gate, A106 accent), the DSP computes everything else. --no-derive: no
 * knob-derived columns (the ARM cannot write them), every s1_param read is the ARM's word.
 *   Build with s1cc from https://github.com/enorrmann/roland-plugout-reveng (sdk/s1cc):
 *   s1cc build tb303dsp_tb03hw.c -I <path-to-roland-plugout-reveng>/sdk/s1cc/examples/tb03_ported */
#include <math.h>
#include "s1dsp.h"
#define TB303_S1OPS 1
#define LEAN 1   /* instruction-lean forms: polynomial softplus and resonance maps, min / max taper of the cutoff maps */
#define VCA_SMOOTH 1   /* physical BJT/diode turn-on for Q2 + RC gate smoothing + droop reset at zero (eliminates note-end click) */
#define CLIP_VOL07 1   /* ThreeB3 default VR8 volume (0.7) headroom before the J6 -2.6 V floor (eliminates accent hard-clipping) */
#define OSUB2_192K 1   /* 192 kHz (OSUB=2) RK2 diode ladder using division-free tanh_stage, cubic Q21 readout, Pade i0, and deduplicated blep */
#define OSUB 2
#define TANH_MODE 1
#define TB03_LEVEL 1   /* output level matching the TB-03 host bus */
#define TB03_OUTS 1    /* o_pitch / o_freq: the words the second DSP reads */
#include "tb303dsp_core.h"
#include "tb03_tables.h"   /* knob-table header from roland-plugout-reveng/sdk/s1cc/examples/tb03_ported/ (used only during s1cc offline profiling) */
#include "tb303dsp_maps.h"

S1_COMPILE("--no-derive");

S1_PARAM(cut, S1_FILTER_CUTOFF, 1) { out[0] = tb03_cutoff[knob]; }
S1_PARAM(res, S1_FILTER_RESONANCE, 1) { out[0] = tb03_resonance[knob]; }
S1_PARAM(env, S1_FILTER_ENV_AMOUNT, 1) { out[0] = tb03_envmod[knob]; }
S1_PARAM(dec, S1_FILTER_DECAY, 1) { out[0] = tb03_decay[knob >> 1]; }
S1_PARAM(acc, S1_AMP_SUSTAIN, 1) { out[0] = tb03_accent[knob]; }
S1_PARAM(wave, S1_OSC1_WAVE, 1) { out[0] = knob > 127 ? 1.0f : 0.0f; }
S1_PARAM(tune, S1_PITCH_ENV_AMOUNT, 1) { out[0] = tb03_tune[knob]; }

S1_INIT { }
S1_NOTE_RANGE(24, 81);

S1_DSP_A {
    Prm p;
    map_fill(&p, s1_param(cut, 0), s1_param(res, 0), s1_param(env, 0), s1_param(dec, 0), s1_param(acc, 0));
    p.sq = s1_param(wave, 0); p.tm3 = TM3_OCT_STOCK;
    return tb303_tick(&p, s1_gate(), s1_color(1), s1_pitch() - 2.75f + s1_param(tune, 0));
}
