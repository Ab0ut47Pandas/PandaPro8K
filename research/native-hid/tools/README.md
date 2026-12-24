# Native HID tools

For offline work you only need Python 3.10 or newer. The live reader and tester run on Windows. The visual tester also needs Tkinter, which comes with the regular Windows Python installer. You don't need any extra packages.

Open a terminal in `research/native-hid` before running these commands.

## Make a patched copy on your PC

```powershell
py -3 tools/patch_firmware.py list
py -3 tools/patch_firmware.py identify "C:\path\to\stock.ufw"
py -3 tools/patch_firmware.py apply controller "C:\path\to\GS_G7_Pro_CE_DV_V229_Key.ufw" --output controller-native-4k.ufw
py -3 tools/patch_firmware.py apply receiver "C:\path\to\GS_G7_Pro_CE_DG_V135_Key.ufw" --output receiver-native-4k.ufw
```

To get the original file back, run `apply` with `--reverse` on the exact patched file. This tool never opens your device, starts an updater or overwrites your input. It stops if it doesn't recognize a hash or the output file already exists. [More on recovery](../docs/recovery.md)

## Flash the older pair with the experimental helper

Start with the [flashing guide](../docs/flashing.md) so you have the right files and recovery drive. `flash_firmware.py` uses the updater in your local GameSir Connect install. By default it only runs preflight. A flash requires `--write`.

## Watch the controls live

```powershell
py -3 tools/live_test.py
```

Connect just one G7 Pro 8K and press **Home/Logo + A**. The tester reads the 37-byte `FFF0:0040` collection on `3537:10B8`. You'll see the sticks, triggers, four extras, report count and stick changes. Keep a stick moving when you check the rate. A centered stick should give you lots of identical reports.

If the tester stays on “waiting,” check the mode and open Steam. On my PC Steam/SDL started the native stream. The tester itself only listens.

`live-status.json` stays on your PC and leaves out the device path. Check the error log before sharing it because it can include your local Python paths.

## Motion-triggered capture

```powershell
py -3 tools/capture_native.py --connection receiver --seconds 30 --output my-wireless-test.json
py -3 tools/analyze_capture.py my-wireless-test.json --expected-rate 4000 --output my-wireless-summary.json
```

For USB, use `--connection wired`. Leave only one controller in native mode. The reader checks the device ID, collection and reported firmware version, then waits up to five minutes for an axis to pass 4096 codes. That starts the timer. Keep both sticks moving for most of the recording, then try the extra buttons and triggers.

The capture keeps every packet byte and relative timestamp and leaves out the unique HID path. You can run the analyzer offline on the public native recordings and the selected XInput runs too. It counts reports and changed stick positions separately and picks out active one-second intervals.

## Check the USB connection

```powershell
py -3 tools/query_usb_connection.py --pid 10b8 --output my-native-usb.json
```

This Windows helper finds the GameSir's parent hub and uses two read-only GET calls (connection and descriptor IOCTLs). It needs the device and hub paths to find the right port, but leaves them out of the output. You get the negotiated speed and endpoint descriptors. Drivers, registry settings and USB mode stay as they were.

## Offline firmware analysis

```powershell
py -3 tools/inspect_firmware.py --source "C:\path\to\stock-packages" --output "C:\path\to\analysis-output"
```

This reads the package headers, configuration, application and known CRCs without opening a device or writing to the input folder. **Don't flash the decoded binaries.** They're only pieces of the package. `repack_analysis.py` has the original offline reconstruction functions. If you just want to reproduce the release, use the patcher at the top of this page.

I've kept the original build and control-flow checks in `../analysis/original/`. They expect my old folder layout and external vendor assembler and disassembly files. The public patcher can reproduce the tested packages without those dependencies.

The tools don't measure physical sensor precision, effective sensor bits or button-to-screen latency.
