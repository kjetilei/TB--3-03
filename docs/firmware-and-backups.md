# Firmware and backups

This guide covers the **Firmware** tab of the TB-(3)03 companion studio. Only macOS has been tested with a physical TB-03 unit so far.

> **Use entirely at your own risk:** Flashing unofficial firmware or writing pattern files to hardware always carries risk of data loss, a voided warranty, or an unusable instrument. This software is provided **“AS IS”** under Apache-2.0 with no warranty of any kind; **you alone accept full responsibility for using it on your unit** — neither the contributors nor Roland Corporation accept any liability. Keep power and USB steady during writing, retain independent copies of backups, and **never hold pattern button 2 while switching on** (it factory-resets the unit).

## Before starting

1. Download Roland’s official **TB-03 System Program v1.07** update (`boutique2_sys_107.zip`) from Roland’s support website.
2. Launch the companion studio from the repository root:

```sh
python3 tools/tb03_flash_gui.py
```

3. Open the **Firmware** tab at `http://127.0.0.1:3030/` and drop `boutique2_sys_107.zip` (or the extracted `BQ2_UPD.BIN`) onto the **First-Time Setup** card. The app verifies Roland’s exact v1.07 SHA-256 and automatically patches and verifies both **Voice only** and **Voice + Effects** images into `flash_state/patched/` (~2 seconds). Once ready, the setup card hides and the 6-step upgrade wizard takes over.

## Choosing your firmware

Before writing, choose either:
- **Voice Only** — installs the 192 kHz TB-(3)03 voice engine on Chip 1 while leaving Roland’s stock Chip 0 effects untouched.
- **Voice + Effects** — installs both the 192 kHz voice on Chip 1 and the upgraded 3-pedal Overdrive (TS808, LM308 RAT, V3 NYC Big Muff Pi) + Delay/Reverb (`d.rEv`, `dLy`, `rEv`) on Chip 0.

## Updating firmware (6-step wizard)

1. **Connect:** Connect the TB-03 over USB and turn it on. The utility verifies the unit and runs its pre-flight checks.
2. **Backup:** Turn the TB-03 off, then hold **RUN/STOP** while turning it on to enter backup mode. The utility copies and checks your existing patterns and tracks.

   ![Hold RUN/STOP while switching on to enter backup mode](../assets/instruction-enter-backup.svg)

3. **Update mode:** Turn it off, then hold **WRITE/NEXT** while turning it on until the display shows **S1**. Confirm your chosen image and click **Write firmware to the unit**. The utility stages the verified file, reads it back, and ejects the drive.

   ![Hold WRITE/NEXT while switching on to enter update mode](../assets/instruction-enter-update.svg)

4. **Flash:** Press **WRITE/NEXT** once. The display shows **S2**, counts from `01` to `100`, and finishes with **OK** and a steadily lit WRITE/NEXT button. Do not interrupt power or USB.

   ![Press WRITE/NEXT to start flashing](../assets/instruction-start-flash.svg)
   ![Wait for OK and a steadily lit WRITE/NEXT button](../assets/instruction-complete.svg)

5. **Restart & sound check:** Turn the TB-03 off, wait a moment, and turn it on normally. The utility runs an automated audio check to confirm the new voice is active.

   ![Restart the TB-03 normally](../assets/instruction-restart.svg)

You can return to Roland’s original v1.07 firmware anytime via **Downgrade to Roland 1.07** on the Firmware tab.

## Recovery: if the TB-03 won’t boot after flashing

TB-(3)03 never modifies the TB-03’s bootloader (`S1` update mode). If the display ever stays stuck on `tb03` for more than ~15 seconds and USB does not reconnect:

1. **Do a real power cut:** The TB-03’s rear power switch is a **soft switch** controlled by the CPU. **Unplug the USB cable (and remove batteries if installed)** for 3 seconds to fully cut power, reconnect USB, and switch it on normally.
2. **If it still won’t boot, restore Roland 1.07 directly via `S1`:** Click **Restore Roland 1.07 firmware** on Step 06, cut power again (unplug USB / remove batteries), then hold **WRITE/NEXT** while reconnecting power and switching on until the display shows **S1**. The studio detects the `S1` drive directly — even without a normal USB boot — and lets you flash Roland’s original 1.07 firmware straight back.

## Backup locations

- Firmware backups are saved under `flash_state/from_unit/`.
- Pattern upload backups are saved under `flash_state/pattern_backups/`.

Both folders are local and gitignored. Copy them somewhere safe if you have patterns you care about.
