# TB-(3)03 – For the Love of Acid

![TB-(3)03 — For the love of Acid](assets/banner-square-dark.svg)

## The sound of acid, captured in your TB-03

The TB-03 brought the unmistakable experience of the TB-303 to a new generation of musicians. **TB-(3)03** takes that instrument a step closer to the sound of the original: its lively 192 kHz diode ladder filter, distinctive waveforms, building accents, and optional upgraded analog overdrive, delay, and reverb effects.

**The change is the engine.** The sequencer, knobs, MIDI, USB audio, and display remain the same Roland originals. Your TB-(3)03 still works like a regular TB-03 — it just runs a leaner, higher-resolution sound engine built to capture the small circuit details that make the TB-303 so unique.

> **TB-(3)03 — The Boutique for connoisseurs.**

## Why it sounds different

![Square waveform illustration](assets/wave-square-dark.svg)

The magic of the TB-303 isn’t just a waveform through a resonant filter. Its sound comes from the behaviour of the components themselves and how they interact as you play:

- **A saw that curves.** In the original it is a capacitor charging, so it curves, and it doesn’t snap back instantly.
- **A square wave with character.** A transistor shapes the square from the saw, and its symmetry shifts with pitch.
- **A filter that bends — at 192 kHz.** Twice the filter rate of the stock TB-03, modeling all four interacting nonlinear diode-ladder stages for that rubbery, vocal squelch.
- **Accents that build.** The accent capacitor charges faster than it discharges, so rapid accented notes stack up and push the cutoff higher each time.
- **Slides that flow.** A 22 ms analog RC glide joins notes without restarting their envelopes.
- **Upgraded Effects (optional).** Three classic analog overdrive pedals (TS808, LM308 RAT, V3 NYC Big Muff Pi) plus Delay + Reverb (`d.rEv`), Stereo Delay (`dLy`), and Reverb (`rEv`) — leaner than stock and running natively on Chip 0.

These details are adapted from **ThreeB3**, our component-level desktop recreation of the original TB-303 circuit. By distilling the math for the TB-03’s dual ESC2 DSPs, TB-(3)03 uses **fewer instructions and less memory than Roland’s stock firmware** while doubling the filter rate to 192 kHz.

> **Tip before your first listen:** The upgraded voice is ~4–6 dB livelier with noticeably more top-end presence than stock. Turn your volume down slightly before your first test.

## Your instrument, your choice

| | |
| :--- | :--- |
| **192 kHz Voice** | Circuit-level diode ladder, curved saw, transistor square, stacking accents, and smooth BJT VCA release. |
| **Voice Only or Voice + Effects** | Choose the voice upgrade alone, or add the upgraded 3-pedal Overdrive and Delay/Reverb (`d.rEv / dLy / rEv`). |
| **Companion Studio** | Audition patterns in your browser, sync live with your TB-03 over USB MIDI (24 PPQN clock + bidirectional knobs + A/B monitor), transpose live, and upload patterns & chained Tracks. |
| **Safe & Reversible** | Checksums every image, backs up your patterns before writing, verifies read-back, and can return to Roland’s original 1.07 firmware anytime. |

## Quick start & installation

### Prerequisites
- **Python 3.10+** — **zero third-party Python packages, zero npm packages, and zero C compiler required.** The companion studio, USB MIDI/audio sync, firmware patcher (pure-Python Okumura LZSS, auto-accelerated if `cc` is present), and safe flasher all run on Python’s standard library alone.
- **macOS** has been tested with a physical TB-03 unit; Windows and Linux are untested on hardware.
- **No DSP compiler needed for normal use:** the 5 pre-compiled TB-(3)03 DSP kernels (`dspvoice/hw/*.hex`) are included in this repository. *(Developers modifying C DSP sources can rebuild with `sdk/s1cc` from [`enorrmann/roland-plugout-reveng`](https://github.com/enorrmann/roland-plugout-reveng) + LLVM 19, and run tests via `uv run --with pytest pytest tests/` and `node tools/flash_ui/preview/tests/run.js`.)*

### 1. Clone and launch the Companion Studio

```sh
git clone https://github.com/kjetilei/TB--3-03.git
cd TB--3-03
python3 tools/tb03_flash_gui.py
```

The companion opens automatically at `http://127.0.0.1:3030/`:
- **Try the synth immediately:** open the **Patterns** tab to play the exact TB-(3)03 voice and effects in your browser — no hardware required.

### 2. Prepare your local firmware (first time only)

**This repository does not redistribute Roland’s firmware.** To flash your TB-03:
1. Download Roland’s official **TB-03 System Program v1.07** update (`boutique2_sys_107.zip`) from Roland’s official support website.
2. Open the **Firmware** tab in the companion app and drop `boutique2_sys_107.zip` (or the extracted `BQ2_UPD.BIN`) onto the setup card — no unzipping needed. The app verifies the exact v1.07 SHA-256 and builds both **Voice only** and **Voice + Effects** images locally in ~2 seconds.
3. Once prepared, the setup card hides automatically and the 6-step upgrade wizard (`Connect → Backup → Update → Write → Flash → Verify`) guides you through the rest.

### Repository layout

| Path | What’s inside |
| :--- | :--- |
| `dspvoice/` | C source for the 192 kHz voice (`tb303dsp_tb03hw.c`), Chip-0 overdrive & delay/reverb (`tb303fx_*_tb03hw.c`), and the 5 pre-compiled DSP kernels (`dspvoice/hw/`). |
| `tools/` | Companion studio server (`tb03_flash_gui.py`), safe USB flasher (`tb03_flash.py`), firmware patcher (`tb03_pack.py`), MIDI sync & pattern uploader (`tb03_pattern_flow.py`), and the browser UI & JS synth (`tools/flash_ui/`). |
| `tests/` | Python unit tests (`pytest tests/`) and browser/DSP parity tests (`node tools/flash_ui/preview/tests/run.js`). |
| `originals/` | *(gitignored)* Place your own copy of Roland’s `BQ2_UPD_107.BIN` here. |
| `flash_state/` | *(gitignored)* Local patched images, pattern backups, and session state. |

## Documentation

- **[Firmware & backups →](docs/firmware-and-backups.md)** — Step-by-step flashing guide, Voice vs. Voice + Effects, backups, and returning to stock 1.07.
- **[Patterns & live sync →](docs/patterns.md)** — Browser studio, USB MIDI clock & knob sync, A/B monitoring, transpose, and uploading patterns/tracks.
- **[Under the Hood →](docs/under-the-hood.md)** — How TB-(3)03 beats the stock TB-03 in both filter rate and instruction count on Roland’s dual ESC2 DSPs.

## Credits, disclaimer & license

- Built using the ESC2 DSP compiler (`s1cc`) and reverse-engineering research from Emilio Norrmann’s [`roland-plugout-reveng`](https://github.com/enorrmann/roland-plugout-reveng) project.
- **Use entirely at your own risk.** Modifying firmware or writing files to hardware always carries risk — including data loss, an unusable instrument, or a voided warranty. This project is provided **“AS IS”** under the [Apache License 2.0](LICENSE) without warranty of any kind. **By downloading, building, flashing, or running any part of this software, you accept sole responsibility for your instrument, your data, and any outcomes.** Neither the project contributors nor Roland Corporation are liable for any damage or loss.
- Keep independent backups, keep power and USB steady while flashing, and **never hold pattern button 2 while powering on** (it factory-resets the TB-03).

---

*For the Love of Acid. TB-(3)03 is an independent, free, non-commercial fan project and is not affiliated with, endorsed, or supported by Roland. Roland, TB-03, TB-303, and Boutique are trademarks of Roland Corporation. TS808, ProCo RAT, and Big Muff Pi are trademarks of their respective owners, named only to describe circuit topology inspiration.*
