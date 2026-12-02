# Patterns & Live Sync

The **Patterns** tab is a browser-based TB-(3)03 studio running the exact same voice math as the hardware firmware, paired with live USB MIDI control and pattern/track uploading.

## Playing & auditioning in the browser

- **Synth cockpit:** Precision rotary knobs (`Tune`, `Cutoff`, `Resonance`, `Env Mod`, `Decay`, `Accent`), Saw/Square waveform switch, tempo fader, and LED-switched **Overdrive** and **Delay / Rev** stages.
- **Piano roll & Transpose:** View every step’s pitch, accent, slide, and tie. Use the vertical **13-key TB-303 Transpose strip** (`C..C+` plus `DN`/`UP` octave buttons) to transpose the running pattern live.
- **Pattern collection & Hardware Memory Grid:** Browse the built-in demo patterns (**AcidVoice** and **Magic**) alongside any patterns backed up from your own TB-03 (stored locally and never included in this repository), either as 2-column visual cards or in the **Memory** (`3×8`) slot grid. You can also drop personal patterns into a gitignored `tools/tb03_patterns_local.json` file.

## Live USB MIDI Sync & A/B Monitoring

When your TB-03 is connected over USB:
- **Sync TB-03** sends 24 PPQN MIDI Clock + Start/Stop (`0xFA`/`0xFC`) and bidirectional knob CCs (`Web ↔ TB-03`), including live transpose over `CC 104`.
- **A: Web | B: TB-03 | Both** lets you compare the browser engine and your physical TB-03 phase-locked in real time (with your TB-03 monitored via Mix In / audio interface).

## Uploading patterns & chained Tracks

1. Select one or more patterns, click **→ TB-03**, and pick destination slots (Group `I–IV`, Section `A–C`, Pattern `1–8`). When queuing multiple patterns in the same group, you can optionally check **Chain as TB-03 Track** to also write a `TB03_TRACKn.PRM` file.
2. Click **Start the upload**, then power the TB-03 on while holding **RUN/STOP** to enter backup mode.

   ![Hold RUN/STOP while switching on to enter backup mode](../assets/instruction-enter-backup.svg)

3. The utility backs up your current patterns, checks for slot conflicts, writes the queued `.PRM` files, reads them back, and ejects the drive.
4. Press **WRITE/NEXT** once and wait until the display shows **d0ne**. Do not interrupt power during storage.

   ![Press WRITE/NEXT](../assets/write-next-pressed.svg)
   ![Wait until the display shows d0ne](../assets/display-done.svg)

5. Restart the TB-03 normally and select your destination slot (or Track) to play it on hardware.
