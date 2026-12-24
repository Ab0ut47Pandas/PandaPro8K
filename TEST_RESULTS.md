# GameSir G7 Pro 8K PC/Aimlabs results

## What I tested

I started with Logo+A, then tried the extra data GameSir sends alongside XInput. These are the August 2026 results, before the [native firmware changes](research/native-hid/docs/results.md). Unless I mention another source, the numbers come from my own controller.

## Device identity

- Windows enumerates `VID 3537 / PID 10B8`, product `GameSir-G7 Pro 8K`, release `0x0134`. The unit serial is intentionally omitted.
- Interface 0 exposes a standard game-controller collection (`usage page 0x0001`, usage `0x0005`) and a vendor collection (`0xFFF0:0x0040`). Interface 1 exposes consumer-control, keyboard, mouse, and vendor collections.
- **My read** — `10B8` appears to be specific to Logo+A. The reference project lists `10C5` for wired configuration and `10C6` for the dongle on the Aimlabs.

## Polling measurement (2026-08-24)

- The active vendor collection emitted 4,941 reports over about five seconds.
- Observed rate: **988.08 reports/s**.
- Median interval: **0.9997 ms**; mean 1.0121 ms; min 0.6300 ms; max 4.0127 ms; population standard deviation 0.1333 ms.
- Reports are 37 bytes long with report ID `0x43`.
- The stream continues while the controller is untouched. Bytes 18, 20, 22 and nearby values fluctuate, consistent with live sensor noise.
- I still needed a run with the sticks moving to see how often the positions changed.
- At this point I couldn't tell what set the 1 kHz rate. It could have been the firmware, the USB endpoint, or a separate rate for `0x43` while faster gamepad data went somewhere else.
- hidapi got nothing from the standard gamepad collection. Steam might have had it open, or Windows might have routed it through a different API. I couldn't measure that collection directly.

### After selecting 8,000 Hz in GameSir Connect

- I switched to XInput, picked 8,000 Hz in GameSir Connect, then switched back to Logo+A.
- A new three-second capture contained 2,964 `0x43` reports at **987.83 reports/s**, median interval **0.9998 ms**.
- The `0x43` stream stayed right around 1 kHz.
- I still needed to check the standard gamepad stream. SDL showed me the controls but didn't give me USB timestamps.

### USB bus capture beneath Steam

- USBPcap captured the Logo+A dongle at USB address 9 on root hub 2 while Steam was running.
- The only active input interrupt endpoint was `0x82`, returning 37-byte reports. No separate faster stick/gamepad input endpoint was present.
- A 50.069-second capture contained 49,673 completed 37-byte input reports: **992.08 reports/s** over the full span.
- That put the whole Logo+A USB stream at about **1,000 Hz**, even after I'd selected 8,000 Hz in Connect.
- Now I needed to see how often the stick values actually changed inside those 1,000 reports.

### Isolated stick captures

- In a 9,988-report capture where only the left stick was circled, bytes 7–10 changed while bytes 11–14 remained zero. The four-byte left-stick vector changed 1,002 times at **100.21 fresh vectors/s**.
- In a 9,980-report capture where only the right stick was circled, bytes 11–14 changed while bytes 7–10 remained zero. The four-byte right-stick vector changed 1,002 times at **100.18 fresh vectors/s**.
- Fresh-stick intervals had a median of **10.000 ms** for both sticks. Each fresh vector was repeated for a median of **10 HID reports**.
- Candidate axes are signed 16-bit little-endian values: left at byte pairs 7–8 and 9–10; right at 11–12 and 13–14. Observed ranges approached the complete signed range (`-32768..+32767`).
- **My read** — The first pair for each stick is X and the second is Y, following the isolated field grouping and conventional layout. A separately timed horizontal/vertical capture should confirm axis order and polarity.
- The report has 16 bits per axis. I couldn't tell how many of those bits were useful or verify 12-bit steps just by circling the sticks.
- Both sticks came out to about **100 fresh updates a second** in a **1,000 Hz HID stream**.

## What GameSir Connect can set

- **Source code** — `gamesir-linux-tools` documents the G7 Pro 8K PC polling ladder as 250/500/1000/2000/4000/8000 Hz and maps it to the Cyclone polling register at `0x002E`, codes 0 through 5.
- **Source code** — The reference project documents G7 Pro 8K configuration mode as a 64-byte GameSir vendor protocol using output report `0x0F`, but does not document Logo+A PID `10B8` or prove that register writes are accepted in this mode.
- I didn't know what value `0x002E` held in Logo+A.
- I couldn't tell whether a change in configuration mode carried over to Logo+A or affected its report timing.

## What I got in Logo+A

While I moved the sticks, **nine out of ten reports repeated the last position**. I got about **1,000 reports a second** and **100 stick changes a second**. Picking 8,000 Hz in GameSir Connect before switching back to Logo+A made no difference on this firmware.

## XInput enhanced side channel

- Aimlabs dongle XInput/configuration mode is `3537:10C6` and exposes a vendor collection in parallel with the Xbox controller.
- A nonpersistent `0F F2` heartbeat activates 64-byte enhanced report `0x12` at approximately 222 Hz.
- Four isolated repeated-press captures mapped the physical extras without relying on ambiguous L4/R4/L5/R5 names:
  - Rear-left paddle: byte 60 mask `0x08`
  - Rear-right paddle: byte 60 mask `0x10`
  - Top-left extra button: byte 63 mask `0x01`
  - Top-right extra button: byte 63 mask `0x02`
- Each extra control is a distinct binary field in the enhanced report.
- Each button has a separate bit, so combinations look possible. I hadn't tried pressing several at once yet.
- Three isolated motion captures mapped signed 16-bit big-endian angular-rate channels:
  - Bytes 14–15 respond most strongly to physical pitch.
  - Bytes 16–17 respond most strongly to physical yaw.
  - Bytes 18–19 respond most strongly to physical roll.
- Bytes 20–25 form three additional signed 16-bit big-endian motion channels whose gravity/orientation response is consistent with accelerometer data.
- Every captured `0x12` report had a different 12-byte IMU vector in all three motion tests—no duplicated IMU vectors.
- Observed fresh-vector rates were 217.12 Hz (yaw test), 218.25 Hz (pitch), and 218.33 Hz (roll), with median intervals of approximately 4.995–4.998 ms.
- I'd need to hold the controller still in six orientations to check units, scale factors, signs and accelerometer axis order.

## Battlefield fired with Panda closed (2026-08-26)

- **Processes and PnP** — Panda Pro 8K was not running and no virtual DualSense Edge was present.
- The controller was connected directly to Steam in Logo+A mode as `3537:10B8` while Battlefield was running.
- **In game** — Battlefield repeatedly fired without a physical trigger press, reproducing the symptom previously seen during 4,000 and 5,000 Hz bridge sessions.
- **Trace** — Battlefield remained foreground during the reported firing interval while SDL exposed LT and RT as exactly `0.000000`, all buttons released, and no trigger, button, or hat transitions.
- **Trace** — No GameSir keyboard or mouse raw-input event occurred during the reproduction.
- **Steam log** — Steam loaded its generic gamepad configuration for the Logo+A controller and mapped HID axes 4 and 5 to its left- and right-trigger groups.
- I saw the same firing with Panda, HIDMaestro and the virtual Edge out of the picture. The physical inputs were neutral at the time.
- Other players saw the same firing, sprint failures and changing button icons across several controller brands. EA acknowledged the reports and passed them on to the game team.
- I stopped using Battlefield 6 to judge whether a given rate worked. I'll use games where I haven't seen this bug.
- I couldn't pin it on Steam Input or the way Battlefield reads the controller. Some players suspected anti-cheat, but I haven't seen evidence for that.

## How often did the bridge send a report? (2026-08-26)

- **Source code** — v0.4.0 only submitted after a new XInput or enhanced packet, so the selected rate was a ceiling rather than an independent output cadence.
- **Local build** — v0.4.1 services input capture and virtual submission on independent schedules within one high-rate worker. The output clock repeats the latest complete state at the selected fixed rate without adding a second busy worker.
- **Bridge log** — With an 8,000 Hz target and the physical controller untouched, the final single-worker build measured 7,969, 8,011, 8,022, 8,024, and 8,020 virtual submissions per second in consecutive five-second windows.
- **Steam launch options** — Steam was launched with `+controller_rate 125` for the same run.
- **CPU and memory** — The 8,000 Hz bridge used 1.11 CPU-seconds per wall-clock second and 103.7 MB of working memory during a five-second idle sample on the development PC. That is roughly one logical CPU core and should be treated as a current cost of the high-rate mode.
- These numbers tell me how often Panda sent a report. They don't tell me how many different stick positions the controller produced, how many changes Steam saw or how often a browser checked the controller.
