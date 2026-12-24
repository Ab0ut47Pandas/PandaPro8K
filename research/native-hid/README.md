# How I got faster stick updates in GameSir's yellow mode

I could bind the four extra buttons in Steam or I could get fast stick updates in XInput. I wanted both. The first clue was a wireless capture where the receiver kept sending the same coordinates even though I was moving the sticks.

After the changes I saw about 4,000 fresh stick updates a second on my G7 Pro 8K PC Aimlabs, over both USB and wireless. I could still bind the four extra buttons separately and switch back to XInput.

I tested one controller and its matching receiver on October 21, 2026. If you spot something I missed in the traces or the patch, I'd love a second set of eyes.

> [!WARNING]
> Flashing can leave a device unusable. I tested the command-line rollback on one pair. The [Studio installer](../../README.md) went through simulated writes.

**Looking for the current firmware?** Use the [Studio guide](studio/README.md) for the 2.4.2 controller and 1.4.2 receiver Key packages. The measurements and commands below cover **2.2.9 and 1.3.5**. Never flash the exports from the separate [No_Key experiment](studio/PORT.md).

## What we measured

| Connection and firmware state | Fresh stick updates during movement | Median interval |
| --- | ---: | ---: |
| Wireless, stock controller 2.2.9 and receiver 1.3.5 | About 100/sec | About 10 ms |
| Wireless, first controller timing patch | About 500/sec | About 2 ms |
| Wired native HID, before the wired patch | About 1,000/sec | About 1 ms |
| Wired native HID, patched controller | About 4,000/sec | 0.2491 ms |
| Wireless native HID, patched controller and receiver, after reconnecting | About 3,979/sec | 0.2498 ms |

I counted a fresh position whenever any stick axis changed from the previous report. Windows saw a change roughly every 0.25 ms. That's the gap between updates. You'd need a different test to measure how long a movement takes to show up on screen.

I turned the controller off, pulled the receiver, plugged it back in and repeated the wireless test. The faster rate held. All four axes reached both ends of their signed range and the four extra buttons registered separately. The first run after flashing also caught A, B and full trigger travel. I checked wired and wireless XInput and could still read the GameSir settings.

## What changed

On the controller I kept the earlier radio timing change and took out a separate 1 ms wait in the wired native report code.

The receiver already had fast stick values for XInput. I used that same buffer for native HID and removed the native rate limit. The report layout, triggers and extra-button fields stayed where they were.

**Only the sticks use that fast buffer.** There's no 4 kHz claim here for the buttons, triggers or IMU.

The controller still reports **2.2.9**, the receiver **1.3.5**, and the USB ID for native mode is still **3537:10B8**. The model checks are intact. Compare file hashes to tell stock and patched packages apart.

Counting both flash copies and checksums, 32 bytes changed in the controller package and 66 in the receiver. [See the edits and hashes](docs/patches.md).

## Where to look

- [Results and how we counted them](docs/results.md)
- [Firmware changes, offsets and hashes](docs/patches.md)
- [Experimental flashing guide for Windows](docs/flashing.md)
- [Native packet layout and the two wireless paths](docs/protocol.md)
- [Restoring stock and what recovery actually does](docs/recovery.md)
- [8BitDo, Steam limits, polling and resolution](docs/other-findings.md)
- [Tools and commands](tools/README.md)
- [Earlier research notes](notes/README.md)
- [Capture index](evidence/capture-index.json)

## Rebuild the older pair offline

Use the matching GameSir originals from the Ready ZIP or Connect. The patcher checks the input, applies the small XOR delta to a copy and checks the result against the image I tested. It'll stop if the version is wrong or the output already exists.

Run these commands from this folder with Python 3.10 or newer.

```powershell
py -3 tools/patch_firmware.py list
py -3 tools/patch_firmware.py identify "C:\path\to\GS_G7_Pro_CE_DV_V229_Key.ufw"
py -3 tools/patch_firmware.py apply controller "C:\path\to\GS_G7_Pro_CE_DV_V229_Key.ufw" --output controller-native-4k.ufw
py -3 tools/patch_firmware.py apply receiver "C:\path\to\GS_G7_Pro_CE_DG_V135_Key.ufw" --output receiver-native-4k.ufw
```

**These commands only create files.** Read the [recovery notes](docs/recovery.md) before deciding whether to flash. I saved the stock packages and got both devices into recovery. I haven't tried flashing stock back after these changes. Don't count on automatic rollback.

If you decide to go ahead, start with the read-only checks in the [experimental flashing guide](docs/flashing.md). Check each device separately.

To replay the measurements, grab the recordings ZIP from the [October research release](https://github.com/Ab0ut47Pandas/PandaPro8K/releases/tag/native-hid-research-2026-10-21). I removed serial numbers, Windows device paths and USB topology. I left the timestamps and input bytes alone.

## What still needs testing

I'd like to see longer sessions, battery tests, interference, sleep and wake, rumble, IMU behavior and other hardware revisions checked. Reading the version and profile in Connect only tells me those two requests worked. Calibration, the rest of the app and future updaters still need testing.

I played a game with it and the controls felt right. I didn't measure Steam's output rate or end-to-end latency.

I counted tens of thousands of different values per axis. The native report already had room for 16-bit coordinates. The patch gets fresh values there faster. How many of those values represent useful sensor precision is still open.

Please review the changes before flashing. Don't use these packages on a regular G7 Pro, another edition with a different firmware target or a different controller.

The project's code uses the MIT license. The Ready ZIP includes GameSir firmware. Install Connect separately for the vendor updater. [Sources and credits](NOTICE.md)
