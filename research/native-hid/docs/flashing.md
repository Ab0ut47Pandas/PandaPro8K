# Flashing 2.2.9 and 1.3.5 from PowerShell

Looking for the current Windows app? Follow the [Studio walkthrough](../studio/README.md). This page covers the older pair and the command-line helper.

> [!WARNING]
> **A failed flash can leave the controller or receiver unusable.** I tested this experimental firmware on one G7 Pro 8K PC Aimlabs and its matching receiver. I haven't tried flashing that hardware back to stock. Read the [recovery notes](recovery.md) first.
>
> I used the helper with GameSir Connect 1.17.12 to roll back from controller 2.4.2 and receiver 1.4.2. If you're starting from a newer version, read [how to roll back](#rollback-from-a-newer-version) before running anything.

## Prepare the files on Windows

1. Install Python 3.10 or newer. Clone this repo or use **Code → Download ZIP** on GitHub and extract it. Open PowerShell in `research/native-hid`. The helper uses GameSir Connect's 32-bit runtime and updater DLL. I used Connect **1.16.7** for the original flash. The helper checks your DLL against that one.
2. Save untouched copies of `GS_G7_Pro_CE_DV_V229_Key.ufw` (controller 2.2.9) and `GS_G7_Pro_CE_DG_V135_Key.ufw` (receiver 1.3.5) in a folder named `stock` under `research/native-hid`. The tested Connect installation had them in `%LOCALAPPDATA%\Programs\GameSir Connect\resources\dfu\packages`. The [recovery notes](recovery.md) list their SHA-256 hashes. If either file differs, stop for that component. These patches are specific to the listed targets and base versions.
3. Save the controller settings you want to keep. From `research/native-hid`, run these commands in PowerShell to make the patched copies.

```powershell
py -3 tools/patch_firmware.py apply controller stock/GS_G7_Pro_CE_DV_V229_Key.ufw --output controller-native-4k.ufw
py -3 tools/patch_firmware.py apply receiver stock/GS_G7_Pro_CE_DG_V135_Key.ufw --output receiver-native-4k.ufw
```

So far you've only created files. If you play wired, you can skip the receiver entirely. Just flash the controller and check it over USB.

## Rollback from a newer version

Write down the versions on both devices before you put either one in recovery. Use the same older packages and recovery steps shown here. Add the matching option to **both** commands for each device, first for preflight and again for the write.

| Component | Tested starting version | Additional option | Patched destination |
| --- | --- | --- | --- |
| Controller | 2.4.2 | `--rollback-from 2.4.2` | 2.2.9 |
| Receiver | 1.4.2 | `--rollback-from 1.4.2` | 1.3.5 |

On my setup the updater showed 2.42 → 2.29 and 1.42 → 1.35. The helper checks the version on the device separately from the version in the file. Without the option, both have to match. Enter the exact version you checked. Never round, shorten or substitute a version.

I haven't tested other starting versions. The option accepts a newer X.Y.Z in the same family with one digit per field. Even if preflight passes, the bootloader or settings could be incompatible. **Stop if anything doesn't match or the updater refuses the file.** Test the controller over USB before connecting the receiver.

## Flash the controller

1. Close GameSir Connect completely before entering recovery. Unplug the receiver and other GameSir devices.
2. Turn the controller off. Hold **Home/Logo + Menu** as you plug it in with a USB data cable. Release after about five seconds. Write down the recovery drive letter. **Cancel** if Windows asks to format the drive.
3. Run the preflight check. Replace `I` with your recovery drive letter. If you installed Connect somewhere else, add `--connect-dir "C:\path\to\GameSir Connect"` to both commands.

```powershell
py -3 tools/flash_firmware.py controller --drive I --patched controller-native-4k.ufw --stock stock/GS_G7_Pro_CE_DV_V229_Key.ufw
```

Look for `GS_G7_Pro_CE_DV` and `Preflight complete`. The updater calls 2.2.9 `2.29`. For a rollback, check the starting version you recorded as well. The helper checks the Windows recovery drive and the package hashes. **Stop if any check fails.**

> [!WARNING]
> **The next command writes experimental firmware to the controller.** A failed or interrupted write can leave it unusable. Leave it connected and keep the terminal open until the updater returns.

```powershell
py -3 tools/flash_firmware.py controller --drive I --patched controller-native-4k.ufw --stock stock/GS_G7_Pro_CE_DV_V229_Key.ufw --write
```

Wait for the updater to report success. Reconnect normally, test the sticks, triggers and buttons over USB, then press **Home/Logo + A** and try all four extras in native HID. If the updater reports an error or the controller won't start normally, stop here. Read the [recovery notes](recovery.md) and leave the receiver unplugged.

## Flash the receiver for wireless use

1. Finish testing the controller over USB. Then disconnect and turn it off. Keep GameSir Connect closed.
2. Hold the receiver's **pairing button** as you plug it in. Write down its recovery drive letter. **Cancel** if Windows asks to format it.
3. Run the preflight command, using the receiver's actual recovery drive letter.

```powershell
py -3 tools/flash_firmware.py receiver --drive I --patched receiver-native-4k.ufw --stock stock/GS_G7_Pro_CE_DG_V135_Key.ufw
```

Look for `GS_G7_Pro_CE_DG` and `Preflight complete`. The updater calls 1.3.5 `1.35`. If you're rolling back, check your recorded starting version too. **Stop if any check fails.**

> [!WARNING]
> **The next command writes experimental firmware to the receiver.** A failed or interrupted write can leave it unusable. Leave it connected and keep the terminal open until the updater returns.

```powershell
py -3 tools/flash_firmware.py receiver --drive I --patched receiver-native-4k.ufw --stock stock/GS_G7_Pro_CE_DG_V135_Key.ufw --write
```

Once the updater reports success, plug the receiver back in normally and turn on the controller. Try both normal wireless mode and native HID. The labels still say 2.2.9 and 1.3.5. Use the [capture tools](../tools/README.md#motion-triggered-capture) to compare what you're getting with [my results](results.md).

If the updater reports an error or the receiver won't reconnect, stop and read the [recovery notes](recovery.md) before trying again.
