> October 20, 2026 · Comparing the two 8BitDo modes. [See the later results](../docs/results.md).

# Ultimate 2 Wireless stick readings in DInput and XInput

I used the same Windows PC, controller and included 2.4 GHz receiver for both runs.

## How many different positions did I see?

The stick took much bigger steps in native DInput than in XInput on this controller.
DInput declares 8-bit fields with logical range 0–255 for all four stick axes. A movement capture exercised all 256 levels on the left vertical axis.

| Axis | DInput: distinct values captured | XInput: distinct values captured |
| --- | ---: | ---: |
| Left horizontal | 254 | 3,218 |
| Left vertical | 256 | 2,990 |
| Right horizontal | 255 | 2,441 |
| Right vertical | 255 | 2,468 |

I swept the sticks by hand. The passes differed in length and movement, so the XInput counts only tell you what I saw during those runs. I couldn't measure the sensor's accuracy or maximum resolution that way. The HID descriptor did confirm the 256-level DInput limit.

## How often did reports arrive?

In DInput I got 60,003 reports in 60.001 seconds. That's 1000.02 reports/second between the first and last report.
Median host read interval: 0.9994 ms. 95th percentile: 1.0311 ms.
So the dongle was still delivering about 1,000 reports a second in DInput. That doesn't tell me how long a button press takes to reach the game or show up on screen.

## How I told the modes apart

- Steam logs identified native 8BitDo DInput using HIDAPI, USB VID/PID 2DC8:6012, with four paddle mappings.
- Windows HID capability queries confirmed four 8-bit stick fields, logical range 0–255, and 34-byte input reports.
- A shared read-only HID handle captured incoming reports while Steam remained running.
- When I switched to XInput, Windows listed the same receiver as VID/PID 2DC8:310B. Steam logged the switch to XInput.
- I swept the sticks while `XInputGetState` sampled slot 0 for 50.000 seconds.
- Probe scripts did not write controller reports, inject input, modify Steam settings, install drivers, or update firmware.

## What I didn't measure

- I could see a difference in the size of the steps. I didn't measure sensor accuracy or how well anyone aimed.
- Physical latency, vibration behavior, game compatibility, and long-term stability were not tested.
- I didn't verify the triggers or independent paddle presses in these recordings.
- The controller was left in XInput mode after the comparison. To return to native DInput, turn it fully off, then hold B while pressing Home with the rear switch on 2.4G.
