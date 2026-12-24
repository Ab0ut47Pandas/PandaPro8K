# PandaPro8K Studio 0.4 Ready · Experimental

[Download Ready for Windows x64 with firmware](https://github.com/Ab0ut47Pandas/PandaPro8K/releases/download/studio-v0.4.0/PandaPro8K-Studio-v0.4-Ready-win-x64.zip)

Windows x64 • GameSir G7 Pro 8K PC Aimlabs • Independent, unsigned preview

## Install HID or roll back

**Experimental firmware. An incompatible or interrupted write can leave a controller or receiver unusable.** This has been tested on one pair. Save your settings before recovery. Cancel any Windows format prompt. Keep the PC powered and awake, and never disconnect during a write.

Extract the entire ZIP and open **PandaPro8K-Studio.exe**. The **Ready** edition includes both old stock packages and both tested patched images in the adjacent Firmware folder. Keep that folder next to the EXE. A locally built **preview** ZIP needs the originals from your own GameSir Connect 1.16.7 installation or backup. Neither edition requires a separate Python install.

| Component | Tested rollback | Exact original | Patched file |
| --- | --- | --- | --- |
| Controller | 2.4.2 → 2.2.9 | GS_G7_Pro_CE_DV_V229_Key.ufw | controller-native-4k.ufw |
| Wireless receiver | 1.4.2 → 1.3.5 | GS_G7_Pro_CE_DG_V135_Key.ufw | receiver-native-4k.ufw |

The older stock files stay on the PC for verification. Studio writes the patched destination directly. No intermediate stock flash is necessary. If the controller already works, choose **Test inputs** and skip installation. Version labels alone cannot distinguish patched from original firmware.

1. Use the standard Windows installation of GameSir Connect with the tested updater DLL (verified with 1.17.12). Close Connect completely. Studio uses its updater locally. No GameSir software is included beyond the four firmware images in the Ready edition.
2. In **Install HID**, select **Controller**. Look for **Original + patch verified**. If missing, use **Choose original** and **Build copy** before entering recovery. Building creates a new folder with an untouched original, verified patched file and hashes. It does not change the hardware.
3. Unplug the receiver and other GameSir devices. With the controller off, hold **GameSir logo + Menu** while connecting USB for five seconds. Release. Choose **Check device**. Studio reads the recovery drive and reported version, then checks the model, both images and updater. No write happens during this step.
4. Check the direction of the change. Only proceed if you accept the risk. Select **Roll back** or **Install HID** and explicitly confirm. A check expires after two minutes. Studio repeats the checks before writing. Leave everything connected and wait for the result. On any error, stop and choose **Open logs**. Never force a version or retry blindly.
5. After success, confirm normal boot, use **GameSir logo + A** until yellow, then **Test inputs**. Verify both sticks, triggers and all four extra buttons over USB before doing anything to the receiver. Wired-only users can stop here.
6. For wireless, disconnect the controller and turn it off. Select **Wireless receiver**. Verify its files, then hold the receiver pairing button while inserting it and release when detected. Repeat the check and confirmation. After success, wake the controller wirelessly and test yellow HID again.

The tested destinations are fixed. The tool also recognizes same-version installs and newer X.Y.Z source labels with single digits in the same family. Other starting versions, future bootloaders, returning to stock and interrupted-write recovery are unverified. A successful preflight cannot guarantee a successful flash.

The original rollback used the command-line helper. After reboot we measured 3,999.6 stick changes/s wired and 3,976.4 wireless during active motion. This GUI uses that helper with automatic version detection and a second identity check. Its write flow was tested in simulation. No additional physical flash was performed from this preview.

**Research** is separate. The 2.4.2 and 1.4.2 No_Key research files are untested and cannot be selected for installation. This release has one tested 4K preset. It does not enable 8K fresh stick updates or change the startup mode.

## Check the controller

1. Extract the ZIP and open **PandaPro8K-Studio.exe**. This is an unsigned preview.
2. Start Steam. Press **GameSir logo + A** until the logo is yellow. If Studio shows **Receiver idle**, wake the controller with the logo button.
3. In **Input monitor**, confirm the connection at the top. Unplug the receiver when testing USB. Use one controller at a time. The app waits for the native stream that Steam or SDL activates.
4. Choose **Start 10 s test**. You have a minute to pick up the controller. Circle both sticks at full travel. Studio waits for movement and allows one second to get going. Keep circling until the countdown ends. During the countdown press L4, R4, L5 and R5 individually and squeeze both triggers. Green buttons are held. Blue buttons have registered during this connection. The test counts a button press only if it starts during the run.
5. Switch connection and repeat. The two latest results appear in the window. **Save CSV** keeps all completed runs from this session. Interrupted runs are discarded.

USB reports count recognized 37-byte native reports received by Windows. Stick changes count reports where any of the four axes changed. The live counters cover the last second. The median measures time between changed reports. A still stick can read zero. A timed test uses actual elapsed time. Neither counter measures physical latency or the sensor sampling rate.

**USB speed** shows how the controller or receiver connected to the PC. Studio reads the USB hub and the native input endpoint once per connection using local Windows PowerShell and Windows USB queries. The interval describes how often the host can request input. For example, 0.125 ms gives 8,000 opportunities per second, even if there are only 1,000 reports. A receiver can send duplicate stick data across several reports. If Windows cannot verify the connection, Studio keeps counting input and leaves the USB details unknown. Both the CSV and the diagnostics report include the USB details for completed tests.

## Check firmware

**Research** finds the usual Connect installation or lets you pick its `resources\dfu\packages` folder. **Rescan** refreshes the local checks. The app compares the full file size and SHA-256 of each known package. A hash match only identifies that file. The log line is the last matching package Connect loaded on this PC. It can refer to different hardware or an incomplete update. The live identification uses USB revision values observed on one pair. It cannot distinguish patched firmware from stock.

**Check GameSir release** makes an optional request to GameSir's public Connect update feed. Studio checks the advertised version and SHA-512 against previously reviewed installer metadata. An unfamiliar build remains unverified. No package is downloaded or installed. No device IDs, logs or files are uploaded.

To inspect the experimental port, select one or both matching **No_Key** entries, choose **Export research copies**, read the warning and select a folder outside Connect. Studio checks each source again, applies the matching file delta, verifies the result and reverses it in memory. A new folder contains stock and modified copies ending in `.ufw.research`, a warning and `checksums.json`. These are copies of local package files. They do not back up the controller's contents or calibration. Do not rename, flash, or redistribute the files.

## Check update history and individual files

**Diagnostics** summarizes local file checks, the last recorded update attempt for each component and the current session’s input tests. **Save report** saves the displayed text. The report leaves out usernames, paths, timestamps, serial numbers, raw logs and packet contents. Nothing is submitted automatically.

**Success + readback** requires a matching package name and internal model/version, a successful device query, an update for the same model, return code zero and a matching firmware version in a new G7 session on the expected connection within 60 seconds. Partial logs can only show part of this sequence. A different unit could have been connected since the update. The app never forces recovery to check the variant.

**Identify file** hashes a single local file. The offline catalog includes the two stock Key variants from 2.2.9 and 1.3.5, their previously tested patches, the four stock variants from 2.4.2 and 1.4.2 and the two experimental No_Key copies. A renamed file still matches its original content. An unknown file remains unrecognized. No vendor DLL runs inside Studio.

## What we verified

Stock controller 2.4.2 and receiver 1.4.2 with Steam running in native HID mode

| Connection | Saved setting | USB speed | Input interval | Reports/s | Stick changes/s |
| --- | ---: | --- | ---: | ---: | ---: |
| USB cable | 4,000 Hz | High | 0.125 ms | 1,000.2 | 1,000.2 |
| USB cable | 8,000 Hz | High | 0.125 ms | 1,000.1 | 1,000.1 |
| Receiver | 4,000 Hz | Full | 1 ms | 1,000.1 | 100.0 |
| Receiver | 8,000 Hz | Full | 1 ms | 999.2 | 100.1 |

Profile 1 held the 4,000 Hz setting. For each 8,000 Hz run, Connect confirmed profile 2 in XInput before switching to yellow HID. The active profile was unverified in yellow mode. The saved profiles also differ in other settings. The previous patched pair (2.2.9 and 1.3.5) recorded 3,999.9 stick changes/s wired and 3,983.3 wireless. The new experimental port is untested on hardware.

These are ten-second motion windows on one PC/Aimlabs pair. Both stock connections exposed four extra buttons independently. Vibration was felt on each using SDL. Those results do not validate the port.

The controller edits lower the radio comparison threshold from 10 to 2 and remove the extra count check on wired native reports. The receiver edits change the rate clamp and copy four signed stick axes from the same buffer used by its XInput report builder. The newer experimental port still needs hardware testing.

## Run from source

For the repository checkout use Python 3.13 x64 with Tk on Windows. From this folder run `python studio.py` or `python -m unittest -v`. The base tests use no hardware. Set `PANDA_PACKAGES` to the local stock package directory and `PANDA_CAPTURES` to the private capture directory with `comparison-verified.json` to enable two additional checks.

Set `PANDA_REFERENCE_CAPTURES` to the folder containing the seven native HID JSON files from the [October 21 release](https://github.com/Ab0ut47Pandas/PandaPro8K/releases/tag/native-hid-research-2026-10-21) to replay the old measurements. The test accepts the original or published SHA-256 in the capture index and checks every one-second count against the corresponding summary. These tests never access controller hardware.

For packaging use a virtual environment with PyInstaller 6.22.3. Run `.\build.ps1 -Python .\.venv\Scripts\python.exe` from this folder. The ZIP contains the app and notices. The base build bundles local delta manifests and the project helper. It excludes vendor firmware and updater DLLs.

Independent project. GameSir has not approved this preview.
