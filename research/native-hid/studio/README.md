# PandaPro8K Studio 0.5.1 · Controller 2.4.2 and receiver 1.4.2

**GameSir G7 Pro 8K PC Aimlabs Edition · Windows x64 · Experimental release**

> [!WARNING]
> Experimental firmware can disable a device if a write fails. Recovery after an interrupted write is unproven. Save your settings before proceeding. Cancel every Windows format prompt and never copy files onto a recovery drive.

Download the [Windows Ready ZIP](https://github.com/Ab0ut47Pandas/PandaPro8K/releases/tag/studio-v0.5.0) and extract everything. Keep the Firmware folder beside **PandaPro8K-Studio.exe**. Open the executable and select **Preview steps** to read the guide. To measure your current setup without flashing, choose **Test inputs only**. If your controller already works, you can leave it alone.

## Pick the right firmware

| Choice | Controller | Wireless receiver | When to choose it |
| --- | --- | --- | --- |
| Standard | 2.4.2 | 1.4.2 | Newer native HID pair. Also restores standard patched 1.4.2 after Queue3. |
| Queue3 | No controller write | 1.4.2 only | Optional queue experiment for a receiver already on 1.4.2 with a patched 2.4.2 controller. |

**Standard** accepts any valid older firmware or the same version on the exact matching component. The controller target is 2.4.2 and the receiver target is 1.4.2. The upgrades from controller 2.2.9 and receiver 1.3.5 were tested on one pair. Other older starting versions get a warning on the review screen and in the final confirmation. A missing, malformed, all-zero or newer version blocks the install. A model mismatch or failed recovery check always stops the update.

**Before accepting an untested upgrade**, read the backup result. If Studio could not verify an original for your starting version, choose **No** if you need to return to it. An untested upgrade warning still appears when the matching original was saved.

For Queue3 on an older receiver, install Standard 1.4.2 first and verify it before selecting Queue3. Both report receiver 1.4.2. The version alone cannot identify the installed patch. Check the selected filename and SHA-256 before writing.

The Ready ZIP retains the original filenames, including the UNTESTED suffix. Standard and Queue3 use the matching original and finished Key image in `Firmware/UNTESTED`. Choose **Locate files** to select another folder containing both exact files. Missing files block the install. Studio never substitutes an older build.

Controller 2.2.9 and receiver 1.3.5 are available only through **Backup & restore**. Choose the rollback version and **Save packages** to preserve the files from `Firmware`. If you have only the original Key file from Connect 1.16.7, use **Locate originals** and then **Build HID rollback copy** to prepare a verified fallback. All file checks happen locally.

## Back up and restore firmware

**Automatic search in 0.5.1.** After the read-only device query, Studio uses the exact model and starting version to look for the matching GameSir Key package. It checks saved and bundled files first. If needed it checks local GameSir Connect folders, the selected package folder, Downloads, Desktop and Documents. This is a limited search of common locations, up to five levels deep, with time and entry limits. The recursive search skips network and recovery drives, links and offline cloud files. Nothing is uploaded. For a verified original elsewhere, use **Locate originals** before the update.

| Backup result | What it means |
| --- | --- |
| Verified original saved | Studio matched the published package size and SHA-256 for that model and version. Use **Backups** on the review screen to open the folder. |
| Filename match only | For an unlisted version, Studio can preserve a plausible, exactly named Key file under `Backups/Unverified` with the suffix `.unverified`. This file cannot be flashed. |
| No verified original found | The review and default-No confirmation warn that Studio cannot restore this starting version. A saved destination package only covers that destination. |

**Additional original versions.** Studio recognizes controller 2.3.9 and receiver 1.3.9 stock Key files from Connect 1.17.7 when found on your PC. These two files are not bundled. They appear as **Stock only** under **Backup & restore**. No additional HID install destinations were added. Missing required bundled originals, a damaged saved backup or failed verification of a saved copy still blocks writing.

**What gets saved.** Studio saves verified GameSir Key packages and available known patches on the PC. The updater reports the model and version but provides no supported way to export the running firmware. Stock, Native HID and Queue3 can all report the same version. A saved package does not establish which one is installed. These backups exclude settings, calibration, pairing information and device-specific storage.

1. Open **Install HID → Backup & restore**. Choose **Controller** or **Wireless receiver** and the version to preserve. If Studio sees a live native HID connection, it marks the detected version. Otherwise check your original version record.
2. Choose **Save packages**. Studio checks the local catalog, bundled files and installed Connect packages. If the original is missing, use **Locate originals** to select the folder with the exact Key package in its original filename. Use **Open backups** to copy the saved folders to a second drive. Originals stay separate by component and version under `%LOCALAPPDATA%\PandaPro8K\Studio\Backups`.
3. For an automatic backup, **Check device** reads the starting version in recovery and searches as described above. Studio saves the destination and its original, plus the starting original and available patches when verified. It rechecks saved files before writing. Each successful check logs the version, whether a verified original was saved and the package hashes locally. Studio never overwrites an existing backup.
4. To remove the patch, return to **Backup & restore**, choose the component and its original version, then **Restore original** on the **GameSir original** row. To return to a saved custom image, select **Restore HID** or **Restore Queue3**. Only **Restore original** selects stock firmware.
5. Follow the preparation and recovery screens. Check the displayed version direction, variant, model, drive and file hash. Confirm only if they match the device you intend to change. Perform controller and receiver restores separately. After a successful stock restore, verify normal boot, reported version, controls, profiles and wireless pairing.

Stock restoration uses the same identity and safety checks as a guided install. The supported starting versions for stock restoration are 2.2.9 and 2.4.2 on the controller, or 1.3.5 and 1.4.2 on the receiver. Queue3 requires receiver 1.4.2. Restoration has been simulated. No physical stock restore or recovery from an interrupted write has been demonstrated.

## Follow the five screens

1. **Choose firmware.** Select one component and use **Preview steps** to read the whole sequence without entering recovery. Start with the controller if you need both. Studio checks the original and patched files against the catalog. Keep your rollback files available.
2. **Prepare.** Note your versions and save settings. Install the supported GameSir Connect runtime (tested with 1.17.12), then fully exit Connect from the system tray. Turn the controller off using the middle switch position. Disconnect its USB cable, the receiver and other GameSir devices. Check each item and select **Check setup**. The app checks files, the updater and USB connections.
3. **Enter recovery.** Follow only the row for your chosen device below. Cancel any format prompt. Studio watches for a BR27 drive. Select **Check device** for a read-only check of the recovery mapping, model, version and package. A drive letter by itself cannot establish identity.
4. **Review & write.** Check the component, drive, version direction, filename and hash. A check lasts two minutes and expires when you leave the review. Choose **Install** or **Roll back** and explicitly confirm to write only that component. Studio verifies the device and files again. The moving bar indicates activity without estimating a percentage. Leave Studio open, the device connected and the PC awake until the updater reports its result.
5. **Verify inputs.** After success, reconnect normally. Open Steam, hold **Home + A** until yellow and wait for live input. Follow the prompt under the eight boxes. Circle both sticks, fully press and release the long-travel triggers, then press each extra button separately. The guide shows the next missing control. Reconnecting resets this check. Once all eight are green, open **Steam → Settings → Controller → Test Device Inputs → Begin Test**. Confirm L4, R4, L5 and R5 register separately. Use **Open input monitor** to inspect exact values. Wired users can finish here. For wireless, choose **Set up receiver** after testing the controller. The receiver always has a separate check and confirmation.

| Device | Enter recovery | After a successful write |
| --- | --- | --- |
| Controller | Keep the receiver unplugged. Hold **Home (GameSir logo) + Menu** while connecting a USB data cable. Hold about five seconds, then release. | Reconnect by USB without holding buttons. Test wired HID first. |
| Receiver | Keep the controller off and its cable unplugged. Hold the **receiver pairing button** as you insert the receiver. Release when Windows detects it. | Keep the receiver plugged in. Select receiver mode on the controller and press Home. Check Steam paddle bindings and a cold reconnect. |

**If a check fails**, fix the reported problem before checking again. If the updater cannot confirm a write, stop and use **Open logs**. Keep the device connected while checking its state. Never force a version, format the drive or retry blindly. Logs are in `%LOCALAPPDATA%\PandaPro8K\Studio\Logs`.

The Key images were tried on one physical pair. The guided interface was tested with simulated updates. On that pair, the median close-range repeat rate was 0.667% on standard 1.4.2 and 0.642% on Queue3 across three runs each. Median gaps longer than 1 ms rose from 19 to 26 per ten seconds. The results do not establish a clear Queue3 improvement. Recovery and compatibility with other units remain uncertain.

**Research** is separate. Do not install No_Key research exports. Studio targets roughly 4,000 fresh stick changes per second during motion. It does not change the startup mode.

## Check the controller

1. Open **PandaPro8K-Studio.exe**. This is an unsigned community build.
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

**Identify file** hashes a single local file. The offline catalog includes the two stock Key variants from 2.2.9 and 1.3.5, their previously tested patches, the four stock variants from 2.4.2 and 1.4.2, two experimental No_Key copies, the two standard Key patches and Queue3. A renamed file still matches its original content. An unknown file remains unrecognized. No vendor DLL runs inside Studio.

## What we verified

Stock controller 2.4.2 and receiver 1.4.2 with Steam running in native HID mode

| Connection | Saved setting | USB speed | Input interval | Reports/s | Stick changes/s |
| --- | ---: | --- | ---: | ---: | ---: |
| USB cable | 4,000 Hz | High | 0.125 ms | 1,000.2 | 1,000.2 |
| USB cable | 8,000 Hz | High | 0.125 ms | 1,000.1 | 1,000.1 |
| Receiver | 4,000 Hz | Full | 1 ms | 1,000.1 | 100.0 |
| Receiver | 8,000 Hz | Full | 1 ms | 999.2 | 100.1 |

Profile 1 held the 4,000 Hz setting. For each 8,000 Hz run, Connect confirmed profile 2 in XInput before switching to yellow HID. The active profile was unverified in yellow mode. The saved profiles also differ in other settings. The previous patched pair (2.2.9 and 1.3.5) recorded 3,999.9 stick changes/s wired and 3,983.3 wireless.

These are ten-second motion windows on one PC/Aimlabs pair. Both stock connections exposed four extra buttons independently. Vibration was felt on each using SDL. Those results do not validate the port.

The controller edits lower the radio comparison threshold from 10 to 2 and remove the extra count check on wired native reports. The receiver edits change the rate clamp and copy four signed stick axes from the same buffer used by its XInput report builder.

## Run from source

For the repository checkout use Python 3.13 x64 with Tk on Windows. From this folder run `python studio.py` or `python -m unittest -v`. The base tests use no hardware. Set `PANDA_PACKAGES` to the local stock package directory and `PANDA_CAPTURES` to the private capture directory with `comparison-verified.json` to enable two additional checks.

Set `PANDA_REFERENCE_CAPTURES` to the folder containing the seven native HID JSON files from the [October 21 release](https://github.com/Ab0ut47Pandas/PandaPro8K/releases/tag/native-hid-research-2026-10-21) to replay the old measurements. The test accepts the original or published SHA-256 in the capture index and checks every one-second count against the corresponding summary. These tests never access controller hardware.

For packaging use a virtual environment with PyInstaller 6.22.3. Run `.\build.ps1 -Python .\.venv\Scripts\python.exe` from this folder. Use `-FolderOnly` to skip ZIP creation. The ZIP contains the app and notices. The base build bundles local delta manifests and the project helper. It excludes vendor firmware and updater DLLs.

Independent project. GameSir has not approved this release.
