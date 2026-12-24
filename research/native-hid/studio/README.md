# PandaPro8K Studio 0.5.1

**GameSir G7 Pro 8K PC Aimlabs Edition · Windows x64 · Experimental release**

[Download the Windows Ready ZIP](https://github.com/Ab0ut47Pandas/PandaPro8K/releases/tag/studio-v0.5.0). Extract the whole folder and run `PandaPro8K-Studio.exe`. Keep `Firmware` next to it. This is an unsigned community build.

If you're here to see how fast your sticks update, pick **Test inputs only**. You can do the whole test on the firmware you already have. If you're thinking about flashing, **Preview steps** shows you what's involved before you unplug anything.

> [!WARNING]
> **A failed write can leave your controller or receiver unusable.** I've tried the firmware on one Aimlabs pair. The guided write and stock restore in Studio have only been tested in simulation. I haven't tested recovery after an interrupted write.

## Check the controller

1. Open Steam. Hold **GameSir logo + A** until the logo turns yellow. If you see **Receiver idle**, press the logo button to wake the controller.
2. Look at the connection at the top of **Input monitor**. Use one controller at a time. Unplug the receiver for a wired test. If the screen stays blank, check that Steam or SDL has started the native input stream.
3. Click **Start 10 s test**. You've got a minute to pick up the controller. Circle both sticks all the way around the edges. Studio waits for movement, gives you a second to get going, then starts the clock.
4. Keep circling until the countdown ends. Squeeze both triggers and press L4, R4, L5 and R5 one at a time. Start each press during the countdown so it counts. Green means you're holding a button. Blue means you've pressed it since connecting.
5. Switch connections and try again. You can compare the last two runs on screen. **Save CSV** keeps every finished run from this session. If you disconnect halfway through a test, start it again.

### Why are the two numbers different?

**USB reports** counts the 37-byte native reports Windows recognized. **Stick changes** counts how many times at least one of the four axes moved to a different value. If you put the controller down, you might see thousands of reports and zero changes. That's fine.

The live counters cover the last second. A timed run uses the actual elapsed time. The median change interval tells you how long Windows typically waited between fresh positions. You can't use it to measure sensor speed or controller-to-screen latency.

**USB speed** tells you how the device connected. An endpoint interval of 0.125 ms gives the PC 8,000 chances per second to ask for input. You might still get only 1,000 reports, and some can repeat the same stick values.

Studio checks the hub and native input endpoint once per connection using local PowerShell and Windows USB queries. If those checks fail, the counters keep running and the USB details show as unknown. The CSV and diagnostics include the USB details for each completed test.

## Pick the right firmware

For a first install, I'd use **Standard**. Start with the controller. If you only play over USB you can skip the receiver entirely.

| Choice | Controller | Wireless receiver | When to choose it |
| --- | --- | --- | --- |
| Standard | 2.4.2 | 1.4.2 | Newer native HID pair. Also restores standard patched 1.4.2 after Queue3. |
| Queue3 | No controller write | 1.4.2 only | Optional queue experiment for a receiver already on 1.4.2 with a patched 2.4.2 controller. |

I tested the upgrade from controller **2.2.9 to 2.4.2** and receiver **1.3.5 to 1.4.2**. Standard also accepts the same version or an older one on the matching hardware. For other older versions you'll see a warning at review and again when you confirm. Studio stops on a wrong model, failed recovery check, newer version, or a missing, malformed or all-zero version.

For Queue3, get the receiver working on Standard 1.4.2 first. Both builds report **1.4.2**. Check the filename and SHA-256 to see which one you've selected. You can go back to Standard by selecting it again.

The ZIP keeps the original filenames, including the `UNTESTED` suffix. Standard and Queue3 need both the original Key package and the matching patched file in `Firmware/UNTESTED`. If you moved them, use **Locate files**. Studio stops if it can't find the exact pair.

## Back up and restore firmware

**Can I get back to what I have now?** Check the backup result before saying yes. Studio saves firmware packages it can find on your PC. The updater can tell us the model and version, but it can't export the firmware running on the device. Stock and patched versions can share a version number.

Save your settings separately. The packages don't contain your profiles, calibration, pairing information or other device-specific data.

### What Studio looks for

When you click **Check device**, Studio reads the model and starting version in recovery. It looks for the matching GameSir Key package in saved backups and the extracted Ready files first. If needed, it also checks GameSir Connect folders, the folder you picked, Downloads, Desktop and Documents.

The search runs locally. It goes up to five folders deep and limits both time and the number of entries it checks. It skips network and recovery drives, links and offline cloud files during the recursive search. If you keep your originals elsewhere, use **Locate originals** before starting the update.

| What the review says | What to do |
| --- | --- |
| Verified original saved | The file size and SHA-256 match the known package for your model and version. **Backups** opens the folder. |
| Filename match only | Look in `Backups/Unverified` for the copy ending in `.unverified`. Studio can't flash this file. |
| No verified original found | If you need to return to your starting version, choose **No**. An original for the new version won't get you back to the old one. |

You might see both a verified backup and an upgrade warning. Studio can recognize the original file even if I haven't tried upgrading from that version on hardware.

Studio saves the selected image and its original, along with the starting original and known patches it can verify. It logs the starting version, backup result and hashes locally. It leaves existing backups alone and checks the copies again before a write. Missing required files or a damaged backup will stop the install.

### Save an original or go back to stock

1. Open **Install HID → Backup & restore**. Pick **Controller** or **Wireless receiver** and the version you want. Studio marks a version it recognizes on a live native HID connection. If you don't see one, check the version you wrote down.
2. Click **Save packages**. If Studio can't find the original, use **Locate originals** and choose the folder containing the Key file with its original name. **Open backups** takes you to `%LOCALAPPDATA%\PandaPro8K\Studio\Backups`. Copy that folder to another drive if you want a spare.
3. To remove the patch, choose **Restore original** on the **GameSir original** row. To go back to a saved patch, use **Restore HID** or **Restore Queue3**.
4. Follow the same preparation and recovery steps as a regular install. Check the device, drive, versions, filename and hash. Each component gets a separate confirmation. After a stock restore, check normal startup, firmware version, controls, profiles and wireless pairing.

**Earlier versions.** Controller 2.2.9 and receiver 1.3.5 are under **Backup & restore**. If you have only the original Key file from Connect 1.16.7, choose **Locate originals** and then **Build HID rollback copy** to prepare the older patch.

**Stock only.** Studio can also save and restore controller 2.3.9 and receiver 1.3.9 originals from Connect 1.17.7 if they're on your PC. You'll need to supply those files. They aren't in the ZIP.

For a stock restore, the device must currently report controller 2.2.9 or 2.4.2, or receiver 1.3.5 or 1.4.2. Queue3 requires receiver 1.4.2.

## Follow the five screens

### 1. Choose firmware

Select one device. Use **Preview steps** to read ahead. Check that the original and patched files match the catalog and that you have the rollback files you need.

### 2. Prepare

Write down both firmware versions and save your settings. Studio needs GameSir Connect installed. I tested 1.17.12. Exit it completely from the system tray. Slide the controller's rear switch to the middle OFF position. Unplug its USB cable, the receiver and any other GameSir devices.

Check off each item as you go. **Check setup** checks the files, updater and USB connections.

### 3. Enter recovery

> [!CAUTION]
> **Cancel any Windows format prompt. Never copy files onto the recovery drive.** Follow just the row for the device you're updating.

| Device | Enter recovery | After a successful write |
| --- | --- | --- |
| Controller | Keep the receiver unplugged. Hold **Home (GameSir logo) + Menu** while connecting a USB data cable. Hold about five seconds, then release. | Reconnect by USB without holding buttons. Test wired HID first. |
| Receiver | Keep the controller off and its cable unplugged. Hold the **receiver pairing button** as you insert the receiver. Release when Windows detects it. | Keep the receiver plugged in. Select receiver mode on the controller and press Home. Check Steam paddle bindings and a cold reconnect. |

Once Studio sees a BR27 drive, choose **Check device**. A drive letter alone can't tell you what you've connected. Studio checks the drive mapping, device model, version and firmware package without writing to the device.

### 4. Review and write

Read the backup result and check which device and version you're about to change. The check expires after two minutes or as soon as you leave the review. If that happens, just run **Check device** again.

Choose the install or restore action and confirm only if everything matches. Studio repeats the checks before writing. **Leave Studio open, the PC awake and the device connected until the updater finishes.** The moving bar shows activity. It can't tell you how much time is left.

If a check fails, fix the reported problem before trying again. If you don't get a clear result after a write, **stop**. Keep the device connected and choose **Open logs**. Look in `%LOCALAPPDATA%\PandaPro8K\Studio\Logs`. Don't force a version, format the drive or start another write just to see what happens.

### 5. Verify inputs

After a successful update, reconnect normally. Open Steam, hold **Home + A** for yellow mode and wait for live input. Follow the hint under the eight boxes. Circle both sticks, squeeze and release the triggers at full travel, then press each extra button by itself. Reconnecting resets this check.

Once all eight are green, go to **Steam → Settings → Controller → Test Device Inputs → Begin Test**. Check that L4, R4, L5 and R5 register separately. Use **Open input monitor** for exact values.

If you're playing wired, you're done. For wireless, choose **Set up receiver** after the controller passes. You'll get a separate device check and confirmation.

## Check firmware

**Research** looks for Connect in its usual location. You can also pick its `resources\dfu\packages` folder and click **Rescan**. A size and SHA-256 match identifies a file on disk. Connect's last log entry could be from another unit or an unfinished update. A live USB revision alone can't tell you whether the device is patched.

**Check GameSir release** optionally checks GameSir's public Connect feed against the version and SHA-512 of an installer I've reviewed. New builds stay unverified. Studio doesn't download or install the package or send your device IDs, files or logs.

**Export research copies** is for the separate No_Key experiment. Select one or both matching entries, read the warning and choose a folder outside Connect. Studio checks each source, applies the delta, verifies the result and reverses it in memory. You'll get stock and modified `.ufw.research` copies, a warning and `checksums.json`. **Don't rename, flash or redistribute those files.** They can't restore the contents or calibration of your device.

## Check update history and individual files

**Diagnostics** shows local file checks, the last update attempt for each component and this session's input tests. **Save report** leaves out usernames, paths, timestamps, serial numbers, raw logs and packet contents. You decide whether to share it.

**Success + readback** means the log shows the right package name and internal model/version, a successful device query, a same-model update returning zero and a matching version in a new G7 session on the expected connection within 60 seconds. That's a version readback. It doesn't give Studio a copy of the firmware. Logs can be incomplete and a different unit could be plugged in now. Studio never forces recovery to check this.

**Identify file** hashes a local file. It recognizes the earlier stock and patched Key pairs, the four stock 2.4.2 and 1.4.2 variants, two experimental No_Key copies, both Standard patches and Queue3. Renaming a file won't change its hash. Unknown files stay unknown. This check doesn't load the vendor DLL.

## What we verified

Here's what I got on one pair with **stock** controller 2.4.2 and receiver 1.4.2, Steam open and native HID active. Each row covers ten seconds of movement.

| Connection | Saved setting | USB speed | Input interval | Reports/s | Stick changes/s |
| --- | ---: | --- | ---: | ---: | ---: |
| USB cable | 4,000 Hz | High | 0.125 ms | 1,000.2 | 1,000.2 |
| USB cable | 8,000 Hz | High | 0.125 ms | 1,000.1 | 1,000.1 |
| Receiver | 4,000 Hz | Full | 1 ms | 1,000.1 | 100.0 |
| Receiver | 8,000 Hz | Full | 1 ms | 999.2 | 100.1 |

I used profile 1 for 4,000 Hz. Before each 8,000 Hz run I checked profile 2 in Connect using XInput, then switched to yellow mode. I couldn't verify the active profile in yellow mode, and the profiles differ in other settings too. Both stock connections gave me four separate extra buttons and working rumble through SDL.

The older patched pair (2.2.9 and 1.3.5) gave me 3,999.9 stick changes/s wired and 3,983.3 wireless. The controller edits lower the radio threshold from 10 to 2 and remove an extra wired report check. The receiver changes the rate limit and gets all four signed axes from the fast XInput buffer. The target is roughly 4,000 fresh stick updates a second during motion. Startup mode stays the same.

**What about Queue3?** I ran each 1.4.2 receiver build three times at close range. The median repeat rate went from 0.667% on Standard to 0.642% on Queue3. The median number of gaps over 1 ms went from 19 to 26 per ten-second run. That's too mixed a result for me to recommend Queue3 over Standard.

## Run from source

I use Python 3.13 x64 with Tk on Windows. From this folder, run `python studio.py` to open the app or `python -m unittest -v` to run the offline tests.

- Set `PANDA_PACKAGES` to the local stock package folder and `PANDA_CAPTURES` to the folder containing `comparison-verified.json` for the extra checks.
- Set `PANDA_REFERENCE_CAPTURES` to the folder with the seven native HID JSON files from the [October 21 release](https://github.com/Ab0ut47Pandas/PandaPro8K/releases/tag/native-hid-research-2026-10-21). The replay accepts the original or published SHA-256 from the capture index and compares each one-second count with its summary.
- For the archived stock tests, point `PANDA_CANDIDATES` at the extracted Ready `Firmware` folder and `PANDA_ARCHIVED` at the Connect 1.17.7 package folder.

To build, use a virtual environment with PyInstaller 6.22.3 and run `.\build.ps1 -Python .\.venv\Scripts\python.exe`. Add `-FolderOnly` to skip the ZIP. The base build includes the app, notices, local delta manifests and project helper. You'll need to supply firmware separately. The updater DLL stays in Connect.

This is an independent project. GameSir hasn't approved this release.
