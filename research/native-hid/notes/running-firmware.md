> October 20, 2026 · Versions on my test pair. [See the later results](../docs/results.md).

# Which firmware was actually running?

I checked the wired controller directly and looked up the last receiver reading in the Connect log.

## What the controller reported

Windows showed the wired Aimlabs as `3537:10C5`. I asked for the version through its vendor HID collection and got **firmware 2.2.9**.

| Item | Result | Evidence |
|---|---|---|
| Controller firmware | **2.2.9** | Live `0F 09` version read, decoded using the installed GameSir Connect parser |
| Active profile | **Profile 1** | Live `0F 0B` current-profile read |
| Configured report rate | **4,000 Hz** | Live profile 1 byte `0x002E` = 4, interpreted with the app's polling selector |
| Stick-resolution selection | **Highest option, labeled `>12` in the app** | Live profile byte `0x0030` = 0; app converts this to slider value 4, with labels `[8,9,10,11,">12"]` |
| Receiver version | **1.3.5, last recorded earlier today** | GameSir Connect log at October 20, 18:45:29; the current wired version response leaves receiver version empty |

The controller was set to 4,000 Hz and the highest stick resolution. I still needed to measure how often it sent new values, what precision I actually got and whether those settings carried over to other modes.

## What I found on the PC

Connect lists `GS_G7_Pro_CE_DV_V229_Key.ufw` for 2.2.9. I found it next to the `_No_Key` variant on my PC. The decoded package targets `JL703N` and both the header and entry-table CRCs checked out.

The version matches. I didn't read the firmware back from the device, so I can't compare the installed bytes with this file.

Later I found a counter that could explain the 10 ms gap (about 100 Hz) and put together an [offline test](wireless-gate.md). I hadn't tried modified firmware on the controller yet, and I hadn't found a hidden factory button combo for faster input.

## Why I needed another recording

In my August 24–25, 2026 Logo+A runs I got about 1,000 reports and 100 new stick positions a second.

Connect logged 2.2.4 on October 14 and 2.2.9 later that day. The August recordings didn't tell me which version I had then. I needed to move the sticks through another run before I could say what 2.2.9 did.

## What I read

I used Connect's version, active-profile and register-read requests. The settings read covered four bytes starting at profile offset `0x002E`. I didn't write profiles, calibrate, send heartbeats, switch modes or start an update. I closed the handles afterward.

I saved the script and results in `work/gamesir_connect_inspection/firmware_info_probe.py` and `live_firmware_info.json`. I left serial numbers and Windows HID instance IDs out of the results.
