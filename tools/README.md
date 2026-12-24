# Tools I used to test the G7

If you're just here to play, you can skip this folder. I used these tools to see what the physical G7 Pro 8K sent, what the bridge passed along and why Battlefield kept firing when I wasn't touching the triggers.

Look for `PandaPro8K-tools-v*-win-x64.zip` on the bridge releases. To build the same bundle yourself, run this from the repo root.

```powershell
.\scripts\build-tools.ps1
```

The examples below also start at the repo root. In the prebuilt ZIP you'll find Python scripts in `python`, PowerShell helpers in `powershell` and compiled programs in `bin`.

## PandaPort (`pandaport/`)

Offline builder for native HID firmware candidates. Given stock `_Key`
packages (and optionally the matching `_No_Key` packages) plus an edits
file, it validates the containers, locates the HID edit sites by exact
context pattern, repacks both flash copies, and writes candidate
packages with delta manifests and a validation report. It refuses
missing or ambiguous edit sites and never touches hardware. See
[`pandaport/README.md`](pandaport/README.md).

## Before you share a recording

Controller captures can contain identifiers that should not be posted publicly without review:

- HID enumeration can expose a controller serial number and unique Windows device-instance path.
- Raw Input device names can contain per-machine instance IDs.
- Foreground-window titles can contain document names, browser tab titles, or private conversations.
- USBPcap records every USB transfer on the selected host controller or hub, which can include unrelated keyboards, mice, storage devices, audio devices, or security tokens.

The maintained JSON and CSV tools hide unique IDs by default. If you use `--include-identifiers`, `--include-device-path`, `--include-device-paths` or `--include-context`, expect private details in the output.

Keep full PCAPs private. Pull out just the controller traffic before you post anything, or share the file privately with someone you trust. I've left raw captures and local logs out of Git.

## Original Python tools

Install their dependencies with:

```powershell
py -3 -m pip install -r requirements.txt
```

### `g7diag.py`

This is where I started. It lists the GameSir HID collections, captures reports with QueryPerformanceCounter timestamps and shows how far apart they arrived.

```powershell
py -3 g7diag.py list
py -3 g7diag.py capture --seconds 30 --output capture.json
py -3 g7diag.py summarize capture.json
```

Serial numbers and Windows HID instance paths are redacted by default. To sanitize a capture produced by an older build:

```powershell
py -3 g7diag.py sanitize private-capture.json public-capture.json
```

`--include-identifiers` exists for local debugging. Do not use it for a file you intend to upload publicly.

### `g7monitor.py`

The first Pygame window I used for Logo+A. You can watch buttons, sticks, triggers, report activity and the vendor report side by side.

```powershell
py -3 g7monitor.py
```

It targets Logo+A identity `3537:10B8`; it is not the current bridge.

### `g7enhanced.py`

Sends the nonpersistent `0F F2` heartbeat and captures GameSir enhanced report `0x12` from the `FFF0:0040` vendor collection.

```powershell
py -3 g7enhanced.py --pid 0x10C6 --seconds 10 --output enhanced-capture.json
```

### `logo_a_state_capture.py`

Passive SDL/Pygame logger for Logo+A controls. It writes changed axes, buttons, hats, and trigger events to standard output.

```powershell
py -3 tools\logo_a_state_capture.py --seconds 60 > logo-a-state.csv
```

### `live_input_trace.py`

Logs the XInput buttons and triggers a game can see, along with mouse-button state. I used it to check whether a phantom shot in game lined up with a press coming from the bridge.

```powershell
py -3 tools\live_input_trace.py --seconds 90 --output logs\input-trace.csv
```

### `trigger_probe.py`

Compares the active XInput triggers with the trigger values on the hidden virtual DualSense Edge. Allow this program through HidHide first so it can open the Edge.

```powershell
py -3 tools\trigger_probe.py --seconds 25
```

## Native and .NET capture tools

All positional durations below are seconds.

### `panda_probe.exe`

Early native XInput-plus-enhanced-HID proof. It finds GameSir report `0x12`, decodes the four extras and motion fields, and samples the XInput path. Source: `src/bridge/panda_probe.cpp`.

### `PandaMappingCheck.exe`

Checks that the bridge gets the face buttons right in both the printed-label and raw XInput modes. It also checks button combinations and makes sure the other bits stay put.

### `XInputChangeCapture.exe`

Logs every observable XInput packet/state change across slots 0 through 3, with a one-second heartbeat while idle.

```powershell
XInputChangeCapture.exe 60 > xinput.csv
```

### `PhysicalXInputChangeCapture.exe`

This is the same capture program under another name. That lets you allowlist just this copy in HidHide when you're comparing physical and virtual input.

### `GamepadRawCapture.exe`

Receives GameSir gamepad Raw Input and logs report bytes plus changed byte offsets. Unique device-instance components are removed by default.

```powershell
GamepadRawCapture.exe 60 > gamepad-raw.csv
```

Use `--include-device-path` only for a private local trace.

### `EdgeWireCapture.exe`

Reads the virtual DualSense Edge `054C:0DF2` report and logs control changes. The path is redacted by default.

```powershell
EdgeWireCapture.exe 60 > edge.csv
```

Use `--include-device-path` only for a private local trace.

### `AuxInputChangeCapture.exe`

Logs Raw Input mouse/keyboard transitions and asynchronous mouse-button state. Foreground process/title and unique device-instance paths are redacted by default.

```powershell
AuxInputChangeCapture.exe 60 > auxiliary-input.csv
```

`--include-context` and `--include-device-paths` are private diagnostic options. Their output may reveal personal information.

### `run-live-capture.ps1`

Runs one of the console capture programs for a fixed duration and writes its combined output to a chosen file.

## USBPcap helpers

I used `probe-usbpcap.ps1`, `capture-usbpcap.ps1` and `capture-descriptor-switch.ps1` in the repo root for short [USBPcap](https://desowin.org/usbpcap/) runs. You can open the PCAPs in Wireshark or read them with `tshark`.

You'll usually need admin rights. Check which USBPcap hub you're recording before starting a long run. Unplug unrelated USB devices that might send private data if you can. The scripts save to local folders Git ignores. Keep raw PCAP files out of public issues.

## Other tools I used

I used these for reference and comparison. You can get them from their publishers. Each has its own license.

- [ControllerMeta](https://github.com/HK560/ControllerMeta) for downstream controller visualization and polling observations. Its public repository states that only the frontend is currently open source.
- [Gamepadla Polling Rate Tester](https://github.com/cakama3a/Gamepadla) for change-driven XInput comparisons.
- [GameSir Connect](https://www.gamesir.hk/pages/gamesir-connect-software) for controller firmware, profile, and hardware report-rate configuration.
- [HidHide](https://github.com/nefarius/HidHide) for physical/virtual device isolation.
- [HIDMaestro](https://github.com/hifihedgehog/HIDMaestro) for the virtual HID layer. Panda builds against the repository submodule and its small project-specific fork.
- [USBPcap](https://desowin.org/usbpcap/) and [Wireshark](https://www.wireshark.org/) for USB traffic capture and inspection.
- Steam and Steam Input for DualSense Edge recognition, mapping, and game-facing Xbox output.

## What to attach to an issue

For most bugs, copy Panda's diagnostics and attach the latest Panda log after checking both for private details. If you'd like support for another controller, the details below help me figure out where to start.

- Exact controller model and firmware version
- Wired, dongle, or Bluetooth transport
- Windows VID/PID and HID usage page/usage
- Which mode was active
- Whether the extras are unassigned in the manufacturer's software
- A short sanitized `g7diag`-style capture, if the device uses accessible HID reports

Keep passwords, private keys, full USB-hub captures, serial numbers and unique device paths out of issues. Check any foreground-window traces for private information before sharing them.
