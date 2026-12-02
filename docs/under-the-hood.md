# Under the Hood — Inside TB-(3)03

*How TB-(3)03 upgrades both the synthesizer voice (doubling the filter rate from 96 to 192 kHz) and the built-in effects (classic analog overdrive pedals plus richer delay and reverb) while using **fewer instructions and less memory** than Roland’s original TB-03 v1.07 firmware.*

---

## 1. The Starting Point: Roland’s Dual-DSP Architecture

Inside every Boutique TB-03 sits an ARM host CPU feeding two Roland **ESC2** 24-bit floating-point audio DSPs running at **96 kHz**. There are no hardware loops and no dynamic branches in the voice path — each DSP executes its entire microprogram straight through from top to bottom on every single audio sample, 96,000 times a second.

- **Chip 1** synthesizes the 303 voice.
- **Chip 0** runs the effects chain (Overdrive followed by Delay/Reverb) and mixes the output.

Every custom program in TB-(3)03 stays strictly inside Roland’s stock instruction and byte ceilings, with **zero conditional jumps**:

| DSP Slot | Roland Stock v1.07 | TB-(3)03 Engine | Savings / Budget |
|---|---:|---:|---:|
| **Voice Synth (Chip 1)** | `751` insns · `7,242 B` | **`742` insns · `6,100 B`** | **`−9` insns · `−1,142 B`** |
| **Overdrive (Chip 0, Slot 1)** | `184` insns · `2,914 B` | **`126` insns · `1,080 B`** | **`−58` insns · `−1,834 B`** |
| **Delay + Reverb (Chip 0, Slot 2)** | `1,208 B` (Tape Echo) | **`69` insns · `1,208 B`** | **100% within stock slot** |
| **Stereo Delay / Reverb (Slot 2)** | `596 B` / `1,208 B` | **`596 B` / `1,208 B`** | **100% within stock slots** |

Keeping zero condition words and zero jumps inside every DSP kernel guarantees deterministic sample timing and full hardware safety across the TB-03’s BQ2 silicon.

---

## 2. The Reference Model: From ThreeB3 to Hardware Silicon

Before writing a single DSP instruction for the TB-03, we built **ThreeB3** — a full component-level desktop recreation of the original Roland TB-303 circuit. Instead of approximating a generic subtractive synth, ThreeB3 models the actual schematic:

- the charging-capacitor sawtooth and transistor square shaper (`Q8`),
- the 4-stage coupled nonlinear diode ladder and `Q21` readout,
- the asymmetric accent capacitor (`C13` + `D24`),
- the 22 ms analog slide RC (`C35`), and
- the `Q2` BJT VCA and `J6` output stage.

Every constant was calibrated against recordings of real TB-303 hardware across labelled knob sweeps and rapid-accent tests. The challenge for TB-(3)03 was to distill that desktop accuracy into straight-line ESC2 microcode without losing the nonlinear feel that makes a 303 come alive.

---

## 3. Why 96 kHz Isn’t Enough — and How We Hit 192 kHz

A real TB-303 diode ladder is a strongly nonlinear, four-stage coupled circuit. At 96 kHz, pushing cutoff, resonance, and accent simultaneously causes digital filter warping and forces steep stability limits that dull the top end.

TB-(3)03 runs **two full midpoint RK2 integration sub-steps per 96 kHz sample (192 kHz effective filter rate)** inside Chip 1’s budget. Rather than spending dozens of cycles on generic divisions and transcendentals, we measured the real physical voltage swing across every diode pair inside the ladder:

- **Division-free monotonic polynomial** for all 16 internal ladder stage calls (`< 5×10⁻⁴` error across the physical operating range, eliminating 16 expensive ESC2 divisions per sample).
- **Cubic `Q21` readout** (`< 10⁻⁶` error, zero divisions).
- **Deduplicated PolyBLEP** anti-aliasing and precomputed knob-only coefficients.

**Result:** a **+0.2 dB match to the full desktop ThreeB3 reference all the way out to 24 kHz**, even under full cutoff, envelope mod, and stacked accents — in fewer instructions than Roland’s stock 96 kHz voice.

---

## 4. Real Analog Behavior, Not Generic DSP

Every stage in the voice path mirrors the actual TB-303 schematic:

- **Curved capacitor saw & transistor square** — band-limited with pitch-dependent pulse asymmetry.
- **Asymmetric accent capacitor** — charges faster than it discharges, so rapid accented steps genuinely stack cutoff and punch.
- **Physical `Q2` BJT VCA** — models the transistor’s smooth `softplus` turn-on and 0.6 ms RC gate response, eliminating harsh digital note-end step clicks (`−82.8 dB` above 4 kHz).
- **Calibrated `J6` headroom** — matched to real TB-303 hardware so accented notes stay punchy and open instead of brittle.

---

## 5. Upgraded Effects on Chip 0 — Leaner Than Stock

The optional *Voice + Effects* firmware upgrades Chip 0 with richer, circuit-modeled effects adapted from our desktop engine — all without touching Roland’s ARM control code:

- **Slot 1 · 3 Classic Analog Pedals (`126` insns, `1,080 B`):** Roland’s stock overdrive has 131 hardcoded ARM runtime immediate-patch sites. We leave it safely in RAM and jump cleanly into a zero-patch slot hosting **TS808**, **LM308 RAT** (0.3 V/µs slew-rate limiting), and **V3 NYC Big Muff Pi** (dual 470 pF Miller feedback caps + V3 mid-scoop) — 58 instructions leaner than stock, with exact `0.0` bypass and an authentic Alpha-10A drive taper.
- **Slot 2 · Delay & Reverb (`d.rEv · dLy · rEv`):** Upgrades the three delay modes to combined **Delay + Reverb** (Type 1, live `TIME` + `DEPTH`), **Stereo Delay** (Type 2), and **Reverb** (Type 3) using custom hardware EDM delay-line tables and matching 7-segment LED mode names.
- **Verification:** Every firmware image is validated in a full two-CPU ARM + DSP emulator before release, and the browser engine in the **Patterns** tab matches the compiled C/DSP voice to **−86.7 to −104.6 dB**.
