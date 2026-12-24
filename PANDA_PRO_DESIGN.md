# How the Windows bridge works

The bridge answers one question. How do I get the extra buttons into Steam without giving up the fast XInput stick data?

## Which controller each app sees

- Physical controller: GameSir G7 Pro 8K PC/Aimlabs in XInput mode, `3537:10C5` when wired or `3537:10C6` through the 2.4 GHz dongle.
- Enhanced input: vendor HID collection `FFF0:0040`, activated by the `0F F2` heartbeat and returning report `0x12`.
- Virtual controller: DualSense Edge created by HIDMaestro.
- Game-facing controller: Steam Input's normal virtual Xbox controller.

## From a button press to the game

1. A tight XInput loop keeps the newest standard button, stick, and trigger state.
2. `panda_enhanced_stream.exe` keeps the GameSir vendor collection active with a heartbeat. It sends the decoded extras and original report to the main process over stdout.
3. Panda combines the latest state from each source. There's no queue of older frames to work through.
4. HIDMaestro sends complete DualSense Edge reports at the rate you selected. The default is 1,000 Hz. Presets range from 250 to 8,000 Hz, with an uncapped option for diagnostics.
5. Steam Input reads the Edge and exposes its configured output to the active game.

If the pad switches off, Panda clears the extra inputs so a held button doesn't stay down. It retries the enhanced reader with progressively longer waits up to a limit. When the pad comes back, Panda picks up XInput again and recreates the Edge.

## Avoiding double input

HidHide hides both controllers from ordinary apps. The bridge, its helper, GameSir Connect and Steam can still see them. The launcher also puts the physical GameSir IDs on Steam's SDL ignore list. That's what keeps Steam from opening both pads.

Panda keeps track of which entries it added. On a normal exit, it removes those entries and leaves your existing HidHide settings alone.

## Input-path rules

- No fixed-frame buffering or smoothing.
- No UI work in the XInput loop.
- Physical state is always read at the rate supplied by XInput.
- Virtual output is rate-limited independently of physical acquisition.
- Detailed logs describe connection and recovery events; they are not written for every input frame.

## Confirmed enhanced fields

- Report `0x12`, 64 bytes, approximately 217–222 reports/s.
- Rear-left paddle: byte 60 mask `0x08`.
- Rear-right paddle: byte 60 mask `0x10`.
- Top-left extra: byte 63 mask `0x01`.
- Top-right extra: byte 63 mask `0x02`.
- Pitch/yaw/roll: signed big-endian pairs at 14–15, 16–17, and 18–19.
- Accelerometer candidates: signed big-endian pairs at 20–25.

## Earlier driver prototype

I tried a custom virtual HID driver first. It worked, but shipping a Windows kernel driver would mean taking on production signing and installation. The prototype is in `src/driver` for reference. The bridge uses HIDMaestro now and skips that driver entirely.
