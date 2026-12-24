# G7 Pro 8K Logo+A test log

The October update is up top. The rest follows the August tests in order, with the capture names so you can find the run behind each number.

## 2026-10-21: native HID firmware tests

With stock 2.2.9 on the controller and 1.3.5 on the receiver, I got about 100 stick changes a second in native HID. Changing a counter on the controller brought the old wireless path up to about 500 Hz. Removing a separate wait on the wired side got me about 4,000 changes a second over USB.

The receiver patch removes the extended native rate cap and gets the axes from the fast buffer XInput already uses. I turned the controller off, unplugged the receiver and plugged it back in. Over wireless I got 3,978.5 changes a second, with a median gap of 0.2498 ms. All four extras still worked separately. Wired and wireless XInput and the usual settings reads all passed.

I've put the package differences, offsets, before and after hashes, sanitized captures and offline tools in [research/native-hid](research/native-hid/README.md). These were short runs on one controller. I didn't measure sensor precision, battery life or in-game latency. I kept the stock packages but hadn't tried flashing them back at this point.

## 2026-08-24 — What does Logo+A send?

### Environment

- Windows controller mode: Logo/Home+A over 2.4 GHz dongle
- Live identity: `VID 3537 / PID 10B8`, `GameSir-G7 Pro 8K`
- HID collections: gamepad `0001:0005`; vendor `FFF0:0040`; consumer control, keyboard, mouse, and a second vendor collection

### Tools installed

- Python `hidapi 0.15.0`
- pygame `2.6.1` / SDL `2.28.4`
- Wireshark `4.6.8`, installed through winget
- USBPcap `1.5.4.0`, installed through winget

### Captures

- `capture-idle.json`: 1,977 report-ID `0x43` frames; 988.02 Hz; idle controller
- `capture-after-8k-setting.json`: 2,964 `0x43` frames; 987.83 Hz after user selected 8,000 Hz in GameSir Connect while in XInput/configuration mode and returned to Logo+A
- `capture-analog-motion.json`: 14,979 `0x43` frames; 998.58 Hz during requested stick/trigger activity

### Findings

- The directly readable Logo+A vendor stream is report ID `0x43`, 37 bytes, approximately 1,000 reports/s.
- Selecting 8,000 Hz through GameSir Connect did not alter the `0x43` cadence.
- pygame/SDL lists six axes, 15 buttons and one hat. Moving the sticks and squeezing the triggers didn't change the readings on screen.
- Only bytes 17–28 of `0x43` changed during the analog run. Just handling the pad changed those bytes, so my first guess was the IMU or other auxiliary inputs. I'd need to hold the pad still and move one axis at a time to check.
- Steam could read the Logo+A controls. I couldn't get the same readings from generic SDL or by opening the top-level gamepad collection directly.

### Software created

- `g7diag.py`: enumerate, timestamp, capture, save, and summarize GameSir HID reports
- `g7monitor.py` shows SDL and vendor bytes live. It was useful for `0x43`, though I couldn't rely on it for sticks or triggers yet.
- `TEST_RESULTS.md`: evidence-labelled findings
- `PROTOCOL.md`: confirmed and inferred report structure

### What I wanted to check after a restart

USBPcap installed, but none of the `\\.\USBPcapN` root hubs showed up right away. The filter needed a Windows restart. Here's the plan I had for the next run.

1. Confirm USBPcap root-hub interfaces.
2. Resolve the `3537:10B8` dongle to its USBPcap root hub and device address.
3. Capture while Steam is reading Logo+A.
4. Run separate idle, left-stick, right-stick, LT, RT, and rear-button phases.
5. Extract interrupt endpoint cadence and distinguish USB transactions, HID reports, and fresh values.
6. Compare Logo+A before/after polling configuration only after establishing the true gamepad endpoint.

### Safety

I hadn't sent any raw configuration writes in Logo+A. I'd only seen polling register `0x002E` in the source code. Any test would need a read first, a way to undo changes and captures before and after.

## 2026-08-24 — USBPcap after a restart

- Logo+A identity reconfirmed as `3537:10B8` after initially restarting in `3537:0575` mode.
- Elevated USBPcap root-hub probe identified `\\.\USBPcap2` as the only valid capture interface. Hub 1 returned access error 5; hubs 3–12 did not exist.
- USBPcap split the project path at a space. For the next runs I saved the captures in `C:\USBPcapG7` and copied them over afterward.
- `idle-logo-a.pcap`: five-second passive USB capture; dongle resolved to USB address 9. Only input interrupt endpoint `0x82` carried recurring input, 37 bytes per completion at about 1 ms cadence.
- `guided-controls.pcap`: 49,673 completed 37-byte endpoint-`0x82` reports over 50.0688 seconds, **992.08 Hz** across the complete capture. No separate faster input endpoint existed.
- Two USBPcap processes (12384 and 14348) kept running after the wrappers exited. I stopped both as admin after the capture. Both files closed normally.
- Even after I picked 8,000 Hz in Connect, Windows saw about 1,000 USB reports a second in Logo+A.
- `capture-sticks-guided.json`: initial spoken multi-phase stick capture; located stick activity in bytes 7–14, but prompt duration made phase boundaries unsuitable for final axis assignment.
- `capture-left-stick.json`: isolated 10-second left-stick circles. Bytes 7–10 changed; bytes 11–14 stayed zero. 1,002 fresh vector transitions, 100.21 Hz, median interval 10.0001 ms, median 10 repeated reports per vector.
- `capture-right-stick.json`: isolated 10-second right-stick circles. Bytes 11–14 changed; bytes 7–10 stayed zero. 1,002 fresh vector transitions, 100.18 Hz, median interval 10.0000 ms, median 10 repeated reports per vector.
- Stick pairs decode as signed 16-bit little-endian with near-full signed range. Pair order is probably X then Y but needs a clean horizontal-only/vertical-only confirmation. Effective bit depth remains unknown because a scaled 16-bit representation and circular samples cannot establish ADC resolution.
- With the sticks moving, about nine out of ten reports still repeated the previous position. That works out to ~100 fresh stick updates a second in a ~1,000 Hz stream.

## 2026-08-24 — Can XInput pick up the extra buttons?

- User changed the Aimlabs 2.4 GHz controller to XInput/configuration mode: `3537:10C6`.
- Mode exposes an Xbox 360 controller plus a vendor HID collection `FFF0:0040`.
- Vendor collection is silent without initialization.
- Sending the documented nonpersistent heartbeat `0F F2`, padded to 64 bytes once per second, activated enhanced input report `0x12` without changing configuration.
- Eight-second probe received 1,777 64-byte `0x12` reports at 222.23 Hz, median inter-report interval 4.9939 ms.
- This gave me a way to try the bridge. Use regular XInput for the fast controls and `0x12` for the extras and IMU. I still had to find the buttons and gyro in the report.
- I threw out the button labels from the first recording. The spoken prompts used L4/R4/L5/R5 and it wasn't clear which physical buttons they meant.
- I recorded four more files, pressing one button repeatedly each time and labeling it by location.
  - `capture-rear-left-paddle.json`: byte 60 toggled `0x00/0x08`.
  - `capture-rear-right-paddle.json`: byte 60 toggled `0x00/0x10`.
  - `capture-top-left-extra.json`: byte 63 toggled `0x00/0x01`.
  - `capture-top-right-extra.json`: byte 63 toggled `0x00/0x02`.
- Each extra has its own bit in the XInput `0x12` report. I'll stick with physical locations until I can check the official names.
- `capture-gyro-yaw.json`, `capture-gyro-pitch.json`, and `capture-gyro-roll.json`: isolated repeated physical rotations with no buttons/sticks/triggers.
- Enhanced IMU angular-rate mapping is signed 16-bit big-endian: pitch bytes 14–15, yaw bytes 16–17, roll bytes 18–19, assigned by strongest response in the corresponding isolated motion test.
- Bytes 20–25 are three more signed 16-bit big-endian motion channels and behave like accelerometer/gravity data; exact axis order needs six stationary orientations.
- The 12-byte IMU vector changed in every consecutive `0x12` report in all three captures. Fresh rates: yaw 217.12 Hz, pitch 218.25 Hz, roll 218.33 Hz; median intervals 4.995–4.998 ms. Units, scale, and polarity remain unknown.

## 2026-08-24 — Panda Pro 8K native implementation

- Installed WDK 10.0.26100.6584 and the Visual Studio driver build components. Driver builds must use the x64 MSBuild executable; 32-bit MSBuild cannot load the WDK x86 verification tool on this machine.
- Captured the exact 166-byte Logo+A HID report descriptor from `descriptor-switch.pcap`. The standard gamepad collection uses report ID `0x01`; the vendor collection uses input `0x43` and output `0xA2`, each with a 36-byte payload.
- Created `src/bridge/panda_probe.cpp`, a native C++ reader for XInput plus the heartbeat-activated enhanced `0x12` stream. A ten-second run reconfirmed about 217–228 enhanced/IMU reports per second.
- Created `src/driver/kmdf/PandaVhid.vcxproj` from Microsoft's KMDF virtual HID sample and replaced its identity/descriptor with `Panda Pro 8K`, VID/PID/version `3537:10B8:0134`, and the captured descriptor.
- Added a private device-interface IOCTL for event-driven input submission. It is separate from HID output reports, so Steam rumble traffic cannot be interpreted as input. A submission completes the next pending HIDCLASS read immediately and intentionally does not queue stale intermediate states.
- `Debug|x64` builds, WDK signability validation, SYS signing, and catalog generation all complete with zero errors and zero warnings. Output: `src/driver/kmdf/x64/Debug/PandaVhid/`.
- The generated driver/catalog used a local WDK development certificate. The certificate chain was not trusted. No driver was installed, and no Secure Boot or Windows test-signing setting was changed.

### What was left to try

1. Generalize the private submission packet to carry both the 10-byte standard report `0x01` and 37-byte enhanced report `0x43`.
2. Capture clean Logo+A mappings for every ordinary button, triggers, four extras, and IMU fields so XInput/enhanced `0x12` can be translated without guesses.
3. Pick a safe way to test driver signing before installing the development driver.
4. Add signed physical-device suppression only after virtual input is proven, with an obvious fail-open recovery switch.

## 2026-08-24 — Live 8 kHz XInput-mode check without reboot

- Registry reports `UEFISecureBootEnabled=1`; no boot/security setting was modified.
- Attempted a 12-second elevated USBPcap capture while the controller remained `3537:10C6` at the GameSir Connect 8,000 Hz setting. The file contained only 36 hub descriptor frames and no live interrupt transfers, so it is explicitly invalid as a rate measurement. The USBPcap filter is not attached to this re-enumerated interface in the current session.
- Updated `panda_probe.exe` to report XInput API calls separately from genuinely changed `XINPUT_GAMEPAD` states and to enumerate/select XInput users 0–3.
- XInput user 0 is the only connected slot. A one-second live run observed 5,511 distinct gamepad-state changes, alongside 211 enhanced/IMU reports. This confirms a multi-kilohertz standard-control state stream in the current 8,000 Hz configuration; it does not by itself prove exactly 8,000 fresh samples/s because unchanged/quantized samples are invisible through `XInputGetState`.
- The virtual driver now accepts the 10-byte `0x01` and 37-byte `0x43` reports independently. A shared timer would tie the two rates together. The rebuild and WDK checks passed again with zero errors and zero warnings.
- I circled both sticks and worked both triggers for 15 seconds. In that run I counted 98,203 distinct `XINPUT_GAMEPAD` states, averaging 6,546.9 changes/s (6,364–6,738 per second). In the same window the enhanced channel sent 3,110 reports, averaging 207.3/s (200–212 per second). Every one had a fresh IMU vector.
- That's several thousand changes a second at the 8,000 Hz setting. `XInputGetState` can't tell me when two samples in a row have the same values. The count gives me a lower bound while I'm moving the sticks. I'd need a USB trace to measure the actual polling rate.

## 2026-08-25 — Does Steam affect the Logo+A stick rate?

- An initial requested retest was invalid because the dongle was actually enumerated as `3537:0575`, emitting 64-byte report `0x12`; it was saved as `capture-both-sticks-retest.json` but excluded from Logo+A conclusions.
- After reconfirming `3537:10B8`, Python HID reads failed immediately while Steam's dedicated GameSir HIDAPI reader was active. Used USBPcap below Steam instead, preserving Steam's normal handling.
- `C:\USBPcapG7\logo-a-steam-both-sticks-retest.pcap`: 15.126623 seconds, 15,114 successful 37-byte endpoint `0x82` reports, 999.10 reports/s.
- Both sticks were circled continuously. Left bytes 7–10 changed 1,513 times at 100.02 Hz; right bytes 11–14 changed 1,513 times at 100.02 Hz.
- Both sides had a 10.000 ms median fresh-vector interval and a median of 10 identical HID reports per vector.
- With Steam using `SDL_JOYSTICK_HIDAPI_GAMESIR` I got the same result as the earlier 100.2 Hz run. Steam sees the 1 kHz report stream, repeats and all.
- Repeated with Steam and all `steamwebhelper` processes fully stopped. The first broad `g7diag.py` attempt failed because it tried to read every matching HID collection, including non-readable collections; this was initially but incorrectly suspected to be Steam handle ownership. Restricting capture to `FFF0:0040` fixed it.
- `capture-both-sticks-logo-a-steam-closed.json`: 15,000 report-ID `0x43` frames over 14.999537 seconds, 999.96 reports/s. During continuous circles, left bytes 7–10 changed 1,498 times at 99.87 Hz and right bytes 11–14 changed 1,499 times at 99.94 Hz. Both had 10.000 ms median intervals and 10 repeated reports per vector.
- Same result with Steam closed. About 1,000 reports and 100 new stick positions per second.

## 2026-08-25 — HIDMaestro bridge

- Replaced the unsigned custom-driver plan with HIDMaestro's existing virtual HID layer so Secure Boot could remain enabled and the project would not require a separately signed kernel driver.
- Combined standard XInput state with the heartbeat-activated enhanced stream and exposed it as a virtual DualSense Edge. The Edge identity gives Steam four independent extra controls and motion data that XInput cannot represent.
- Added HidHide isolation for the physical GameSir and virtual Edge. Steam is allowlisted and launched with an SDL ignore list for GameSir `10C5`/`10C6`, leaving other controllers alone.
- Corrected the face-button translation so Xbox A/B/X/Y semantics arrive at Steam in the expected positions.
- Added trigger normalization, disconnect cleanup, enhanced-reader restart, XInput reacquisition, and a virtual-device refresh after controller reconnect.
- Built a dark Windows control panel showing live buttons, axes, triggers, motion data, observed rates, raw enhanced reports, logs, and Windows-startup state.

## 2026-08-26 — Virtual-rate stability tests

- A 1,000 Hz virtual-output target completed the initial Battlefield test without phantom trigger input.
- Separate 5,000 Hz and 4,000 Hz targets produced intermittent stuck or repeated firing through Steam Input.
- During the high-rate failures, simultaneous XInput, virtual Edge, and auxiliary traces showed the physical right trigger neutral, the virtual Edge analog R2 value at zero, the digital R2 bit clear, and no matching mouse event.
- Bypassing Steam Input and allowing the game to read the virtual Edge directly avoided the phantom firing, but the game did not consume the Edge-only controls. The evidence therefore points to the Steam conversion path rather than the GameSir decoder or Edge report builder.
- Steam was launched without an explicit `controller_rate` argument during those tests. Matched Steam/virtual-output rate testing remains open; the distributable build keeps 1,000 Hz as its default.
- The public control panel now exposes 250, 500, 1,000, 2,000, 4,000, 5,000, and 8,000 Hz virtual-output targets plus an uncapped mode. The setting persists in local app data, updates the bridge live, appears in diagnostics, and is translated into a matching Steam `controller_rate` argument on the next launcher restart. Rates above 1,000 Hz remain explicitly marked experimental.

## 2026-08-26 — Phantom firing reproduced without Panda

- Stopped Panda completely and switched the physical controller to Logo+A (`3537:10B8`) for direct Steam Input handling.
- Process and PnP inspection confirmed no Panda process and no virtual DualSense Edge device.
- Battlefield reproduced the same uncontrolled firing while the controller was untouched.
- A synchronized SDL monitor reported LT and RT at exactly zero, no held buttons, and no trigger/button transitions throughout the reported firing interval.
- A raw keyboard/mouse monitor saw no events from any GameSir collection. Recorded clicks belonged to the physical Logitech mouse used for alt-tab interaction.
- Steam's controller log showed the Logo+A device using the generic gamepad profile with axes 4 and 5 mapped as LT and RT.
- I could reproduce the firing with Panda completely out of the picture. I still couldn't tell if it came from Steam translating the triggers or from Battlefield reading Steam's controller output.

## 2026-08-26 — Other Battlefield players saw it too

- Located multiple Battlefield 6 reports matching the local symptom: untouched weapons firing, sprint failing, keyboard/controller glyphs alternating, and firing stopping when the controller is disconnected.
- Reports cover Steam, PlayStation, Xbox, Nacon, 8BitDo, ROG Ally, and GameSir controllers rather than one bridge or virtual-device implementation.
- An EA community manager stated that the reports were forwarded to the game team.
- The commonly suggested Steam Input analog-trigger workaround was reported to work briefly and then fail again, matching the local right-trigger-disabled layout test.
- Some players report success after installing Steam's Xbox Extended Feature Support driver, while others report the opposite. It is an optional Battlefield workaround, not a Panda dependency or a confirmed fix.
- I dropped Battlefield 6 from the rate tests and picked Insurgency: Sandstorm for the next 8,000 Hz run. I hadn't seen the firing bug there.

## 2026-08-26 — Fixed-rate output clock

- ControllerMeta showed about 1,200 Hz while Panda was configured for an 8,000 Hz target.
- Live logs showed the physical XInput packet counter reaching 7,559 changes/s under motion, while v0.4.0 virtual submissions varied with source activity and peaked at 5,088/s in the sampled windows.
- I found the reason in the output loop. Panda only tried to send a report when an XInput or enhanced packet came in. The rate setting just capped how often it could do that.
- Gave virtual output an independent schedule inside the physical capture worker. It now repeats the latest complete state at the selected fixed cadence without adding a second busy worker.
- The final single-worker 8,000 Hz build held 7,969, 8,011, 8,022, 8,024, and 8,020 submissions/s in consecutive five-second idle windows. Steam was running with `+controller_rate 125`.
- A five-second process sample measured 1.11 CPU-seconds per wall-clock second and 103.7 MB working memory. The high-rate mode currently costs about one logical CPU core on the development PC.
- ControllerMeta counts the changes it sees at the other end. It can't tell me how many reports Panda submitted or how many samples came from the hardware.
