> October 21, 2026 · Receiver 1.3.5. [See the later results](../docs/results.md).

# Getting the faster stick readings over wireless

After I patched the receiver and tried a cold reconnect, I went from about 493 to 3,979 fresh stick changes a second while moving the sticks. The median gap went from 2.00 ms to 0.2498 ms. All four extras still worked independently. Wireless XInput and settings reads passed too.

I only changed the receiver for this run. The controller already had the gate-2 and wired native changes. I left those alone.

Before the flash I got about 999.3 reports/sec and 492.9 stick changes/sec while moving, with a 1.9996 ms median gap. All four axes reached -32768 and 32767. I saved `gate-2-receiver-native-motion-wireless4k-preflight.json` and `receiver-native-baseline-wireless4k-preflight.summary.json` in the capture and 4k-investigation folders. The hub reported full speed in native mode, endpoint 0x82 with bInterval 1. See `outputs/gamesir-4k-investigation/wireless4k-receiver-usb-before.json`.

## Before and after the cold reconnect

| Check | Before receiver patch | After patch and cold reconnection |
| --- | --- | --- |
| Fresh stick changes during moving span | 492.9/sec | 3,978.5/sec |
| Median fresh interval | 1.9996 ms | 0.2498 ms |
| Fresh interval p95 after reconnection | Not used for comparison | 0.2961 ms |
| Active one-second bins | About 500 changes/sec | 12 bins, 3,820–4,000 changes/sec; mean 3,966.7 |
| Receiver native negotiated USB speed | Full speed | High speed, confirmed before and after cold reconnection |
| Native endpoint 0x82 interval | 1 ms | 0.125 ms |
| Stick ranges | All four -32768 to 32767 | All four -32768 to 32767 |
| Observed distinct axis codes after reconnection, LX / LY / RX / RY | 8,766–8,993 per axis in baseline | 30,444 / 32,060 / 32,240 / 31,056 |
| A/B, full trigger travel, independent L4/R4/L5/R5 | Captured in baseline | All captured in first native post-flash test; A and all four extras recaptured after reconnection |
| Normal wireless XInput | Separate earlier sanity test, not a fresh stock A/B | 20 active bins, mean 3,962.4 changes/sec, 0.2499-ms median, full axes/triggers and A/B |
| Normal configuration protocol | Available before patch | Version, active profile and rate/resolution reads passed; still configured for 4,000 Hz |

In the first 45 seconds after flashing, I averaged 3,892.8 fresh changes/sec across 12 active seconds. The median gap was 0.2498 ms. Holding directions and pausing brought the overall average down. I kept all the per-second counts.

Then I turned the controller off, unplugged the receiver and plugged it back in normally. While I moved the sticks I counted 49,378 fresh states, or 3,978.5/sec. Across the whole 25 seconds the PC got 95,858 reports, averaging 3,824.7/sec. That includes the time I left the sticks still to test buttons.

The controls worked in game, but the tester drew up as down. Native Y goes positive when you push up. I fixed the sign in the display and kept a backup of the old source and status. The firmware, decoder and captured input stayed the same.

The native PID, report format and descriptor stayed the same too. The existing GameSir stream now carries faster stick readings. The browser Gamepad API still didn't pick it up, and I didn't measure how fast Steam processed it.

## The receiver file I tested

Based on the unchanged installed receiver package `GS_G7_Pro_CE_DG_V135_Key.ufw`, version 1.3.5. Package stock SHA-256: `439e185b5e4dc3cf62e359aca82775a878bae9af7a05ce0c904588561c6d262a`.

Two receiver changes:

1. At runtime 0x0600418C, set r0 to zero instead of one in the non-mode-C rate helper branch. This removes the forced minimum divisor 8 when extended native reports are active, retaining the advertised configured rate and the separate existing mode-C/global clamps.
2. Replace the 40-byte axis-copy block at 0x06004DDA. Read signed-16-bit axes from the existing XInput fast buffer at receiver context +0x50 and emit the same big-endian native axis bytes. Keep the original context +0x21F trigger pointer and all button/IMU encoding.

The existing high-speed USB mode whitelist already includes native mode 11 and was not edited. The candidate uses the existing speed-selection and re-enumeration logic after removing the rate clamp. Hardware queries now confirm high-speed native operation, including after cold reconnection. This is a short functional result, not extended reliability testing.

An earlier linear scan raised concern that r5 was clobbered at 0x06004C6A before native axes. Decoding the native hat jump table and tracing reachable branches resolved that concern: the clobber belongs to the separate PS4 builder, which exits independently. Every native hat case reaches the axis block with r5 still equal to context +0x528. The redundant r5 reload can therefore supply space for a separate fast-axis pointer. This control-flow check is recorded in `candidate-receiver-fast-native/validation.json`.

The vendor assembler generated the replacement block without paired instructions. A small interpreter executed its actual disassembly for 625 extreme-value combinations and 1,000 deterministic random vectors. It verified native byte order, the legacy trigger pointer, preserved registers, and every other report byte. Candidate length is unchanged. Package roundtrip, nested CRC checks and re-decoding passed; non-flash payloads and installed package files remain unchanged.

Candidate package SHA-256: `26e7e593fcfabc3c86f98e5888c61a3e6cac38e6d477c5b70b9abb9b61e55767`. Candidate application SHA-256: `8242f0737f45c50755f243d62eff008311ece6a9be0b863aab63d2cea60a9449`. The vendor file validator accepts both the candidate and stock restore as `GS_G7_Pro_CE_DG`, version 1.35. File acceptance was followed by the separate physical tests above. The preparation-time `UNTESTED` filename is retained to preserve exact audit references.

The verified stock restore is preserved in this folder. No firmware target/PID override, key fallback or installed GameSir app edits are used. The installed vendor worker sets dual-backup burning to zero for this receiver (its special dual-backup list contains the DV controller and XREAL only) and calls the updater with arguments `false, true, null`.

## What the updater reported

Receiver recovery was freshly mapped to BR27 UBOOT1.00 on I:, USB parent `4C4A:3442` at `<device-instance>`. The vendor query confirmed receiver model `GS_G7_Pro_CE_DG`, version 1.35 and description `br27uboot1.00`. The guarded updater set dual-backup mode to zero, used the installed vendor's `false, true, null` call pattern, and returned zero. See `receiver-native-recovery-identity.json`, `receiver-native-flash.jsonl`, and `receiver-native-flash-process-result.json`.

With the controller still powered off after the update, the receiver enumerated as `3537:0575` on the same physical USB instance/port. That post-update transition identifies it as this receiver's disconnected/default identity in this observation; do not assume a different device from an older diagnostic solely because of that PID. No input result is inferred until the controller reconnects and the expected native identity appears.

I didn't have to pair again. It reconnected from cold and passed the movement and extra-button checks. I left it in wireless native HID (`3537:10B8`, version label 1.3.5) with the corrected read-only tester running. I had no more updates planned.

I used the receiver button sequence in [GameSir's manual](https://gamesir.com/support/manuals/gamesir-g7-pro-aimlabs-edition). I kept Connect closed while using the DLL helper so Connect couldn't start an automatic stock update.

## Files from these runs

- `receiver-native-final-validation.json` has the combined results and nine matching file hashes. The target, regression and reconnection checks all passed. I checked both candidates, both stock restores, the earlier controller rollback and all four installed original firmware files. I didn't read the running flash back.
- First native comparison: `receiver-native-before-after.json`; its remaining-check note describes that earlier checkpoint and is superseded by the final validation.
- Native USB queries: `receiver-native-usb-after.json` and `receiver-native-usb-reconnect.json`. Both confirm high speed from the live USB hub independently of bcdUSB 0x0111.
- Configuration reads: `wireless-xinput-profile-info-after.json`. Controller label 2.2.9, receiver label 1.3.5, active profile 1 and 4,000 Hz. Full Connect GUI editing, calibration and updating were not exercised.
- Raw captures: `work/gamesir_firmware_inspection/preflight/gate-2-receiver-native-motion-wireless4k-{preflight,postflash,reconnect}.json` and `gate-2-wireless-xinput-receiver-native-postflash.json`. Native summaries are under `outputs/gamesir-4k-investigation/`; the XInput summary is under `outputs/gamesir-firmware-test/`.
- Stock receiver restore: `GS_G7_Pro_CE_DG_V135_Key-STOCK-RESTORE.ufw`, SHA-256 `439e185b5e4dc3cf62e359aca82775a878bae9af7a05ce0c904588561c6d262a`.

Observed distinct output codes do not establish effective sensor bits, accuracy, or physical input latency. The 0.25-ms figure is a median interval between host-observed changing axis states, not button-to-screen latency. Independent extra buttons and triggers still use their existing slower radio state path; the fast-buffer patch accelerates axes. Battery life, extended reliability, rumble, IMU behavior and end-to-end Steam/game timing were not measured. No full flash readback or pairing/NVM dump was made. The controller firmware, model checks, USB PID and installed GameSir application were not changed during this receiver experiment.
