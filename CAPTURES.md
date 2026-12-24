# Replaying the original captures

I saved HID reports, USBPcap traces, app logs, screenshots and a few short process traces while figuring out the controller.

Look for `PandaPro8K-research-captures-v*-sanitized.zip` on the bridge release page. It contains the JSON input reports with their original timestamps and bytes. I replaced controller serials and unique Windows HID paths with `<redacted>`.

## Included JSON sessions

- `capture-idle.json` — initial Logo+A idle enumeration and report stream
- `capture-after-8k-setting.json` — Logo+A stream after selecting 8,000 Hz in GameSir Connect
- `capture-left-stick.json` and `capture-right-stick.json` — isolated stick motion
- `capture-sticks-guided.json` — guided stick sweeps and gate rotations
- `capture-both-sticks-retest.json` and `capture-both-sticks-logo-a-steam-closed.json` — stick-rate retests
- `capture-analog-motion.json` — combined analog-control motion
- `capture-rear-left-paddle.json`, `capture-rear-right-paddle.json`, `capture-top-left-extra.json`, and `capture-top-right-extra.json` — individual extra-control isolation
- `capture-xinput-extras.json` and `capture-xinput-vendor-idle.json` — enhanced XInput-mode vendor-interface work
- `capture-gyro-pitch.json`, `capture-gyro-yaw.json`, and `capture-gyro-roll.json` — isolated controller rotations

Run `g7diag.py summarize <file>` to check the timing. [PROTOCOL.md](PROTOCOL.md) covers the bytes, [TEST_RESULTS.md](TEST_RESULTS.md) covers what I measured, and [RESEARCH_LOG.md](RESEARCH_LOG.md) follows the tests in order.

## Why I left out raw PCAPs and logs

USBPcap can pick up everything on the same hub or host controller. That might include a keyboard, mouse, storage device, headset or security key, along with USB string descriptors. The live logs can also show window titles and full device paths.

Removing my Windows username wouldn't fix that. I've included the PowerShell helpers and decoded results so you can repeat a focused test on your own hardware.

## Sanitizing an older JSON capture

```powershell
py -3 g7diag.py sanitize private-capture.json public-capture.json
```

Open the result and read it before you share it. The script knows where `g7diag` stores serial numbers and HID paths. Other tools can put personal details elsewhere.
