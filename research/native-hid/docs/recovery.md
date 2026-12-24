# Getting back to stock and using recovery mode

Save untouched copies of both original packages before you flash. There's one for the controller and a different one for the receiver. The files here are for the G7 Pro 8K PC Aimlabs. Don't use them on a regular G7 Pro.

Using **Studio 0.5 or 0.5.1**? Start with [backup and restore](../studio/README.md). Standard installs controller 2.4.2 and receiver 1.4.2. Studio can't read the installed firmware off your device. If your version isn't in its catalog, Studio can't restore that exact version.

## Earlier 2.2.9 and 1.3.5 packages

The earlier patches require these exact stock sources.

- Controller: `GS_G7_Pro_CE_DV_V229_Key.ufw`, SHA-256 `4d2982df76d92f0ef7564a98005c8b01c25e0c9d1f995becbe1afe72e55882c4`.
- Receiver: `GS_G7_Pro_CE_DG_V135_Key.ufw`, SHA-256 `439e185b5e4dc3cf62e359aca82775a878bae9af7a05ce0c904588561c6d262a`.

I found these in `%LOCALAPPDATA%\Programs\GameSir Connect\resources\dfu\packages` with GameSir Connect 1.16.7. Your install may have different files. If the patcher rejects one, stop. Renaming it won't make it compatible.

## Rebuild the original file

The offline patcher can reconstruct the original stock package from the exact modified file:

```powershell
py -3 tools/patch_firmware.py apply controller controller-native-4k.ufw --reverse --output controller-stock-restored.ufw
py -3 tools/patch_firmware.py apply receiver receiver-native-4k.ufw --reverse --output receiver-stock-restored.ufw
```

I compared the files these commands produced with the originals. Every byte matched. **This only creates files on your PC.** Getting a stock file back doesn't guarantee you can recover a device.

## GameSir's recovery route

[GameSir's forced update instructions](https://gamesir.com/support/manuals/gamesir-g7-pro-aimlabs-edition) cover both devices. Connect normally installs the latest stock firmware. Don't count on getting a specific older version through that process.

Here's how I got each device into recovery on my setup.

- **Controller** — Hold **Home/Logo + Menu** as you connect the USB cable. Keep holding for about five seconds. GameSir also lists Mode + X + B. Home/Logo + Menu is what worked for me.
- **Receiver** — Hold its **pairing button** while plugging it into USB. Do this separately from the controller.

I kept Connect closed while using the helper so Connect couldn't start its own stock update. Windows showed a BR27 `UBOOT1.00` device. Before each write I checked which physical USB device the drive belonged to and queried the target with GameSir's DLL. I got `GS_G7_Pro_CE_DV` for the controller and `GS_G7_Pro_CE_DG` for the receiver.

The updater reported success once per candidate. Its receiver worker used dual-backup burning 0 and the controller used GameSir's G7-specific dual-backup setting. Neither setting guarantees automatic rollback or recovery after an interrupted write.

**Cancel any Windows prompt to format the drive.** Don't use it as storage. Someone else's drive letter, USB instance path or PID can't tell you which device you're about to flash.

## What I actually tried

I saved both stock packages, checked their hashes and ran GameSir's file checker on the stock receiver package. Both devices entered recovery, took the modified files and booted. The receiver reconnected without manual pairing, including after a second cold start.

On December 24, 2026 I used GameSir Connect 1.17.12's updater to go from stock 2.4.2 and 1.4.2 back to patched 2.2.9 and 1.3.5 on this pair. Both booted. All 1,070 bytes of profile 1 matched the backup. I counted 3,999.6 stick changes per second wired and 3,976.4 wireless in native HID. That's across 12 wired and 13 wireless one-second intervals with at least 3,500 changes each. Both triggers reached full scale and all four extras worked separately over both connections.

The [rollback steps](flashing.md#rollback-from-a-newer-version) cover that downgrade. I haven't used this helper to put factory stock back on the hardware, recover from an interrupted write or downgrade from other releases.

The patched files still report 2.2.9 and 1.3.5. Check the full file hashes when you pick a package to restore.

The October 21 research release includes the patch differences and offline tools. GameSir supplies the full firmware and updater DLLs. The helper uses the DLL in your own GameSir Connect install.
