> October 21, 2026 · A look at the bridge before the native HID tests. [See the later results](../docs/results.md).

# Could the bridge keep the finer stick positions?

I compared the proposal with the code in `<PandaPro8K-checkout>`, the earlier recordings and the docs available that day. I didn't launch any programs, send controller commands, change Steam or device visibility, or edit the code.

The bridge already did a lot of what I wanted. Two things still bothered me. How much stick detail made it through the virtual controller? How often did I actually get new readings from the extra buttons? Before spending time on a new UI, I'd want to see Steam bind all four extras on a virtual controller with finer sticks.

## Where the bridge loses precision

- `src/hidmaestro/PandaControlPanel/BridgeEngine.cs:129` selects the `dualsense-edge` profile; line 132 arms its extended report.
- Lines 570–573 normalize the four XInput stick coordinates into floating-point values.
- `vendor/HIDMaestro/profiles/sony/dualsense-edge.json` declares bytes 1–4 as `uint8-axis` for the four stick coordinates, each centered at 128. Its standard descriptor also declares eight-bit analog fields.
- `vendor/HIDMaestro/sdk/HIDMaestro.Core/HMController.cs` selects the armed extended report and calls `VendorBlobCodec.EncodeInput`.
- `vendor/HIDMaestro/sdk/HIDMaestro.Core/Internal/VendorBlobCodec.cs:92` computes `round(clamp(v, 0, 1) * 255)` and writes one byte at line 95.

That leaves at most 256 positions per axis by the time a report goes out. The bridge can carry the XInput value as a float up to that point and still lose the detail when it writes the byte. I got this from reading the code. I didn't measure the installed build or Steam's output here.

I'd need a format that keeps the finer positions and that Steam can read. Making Sony's stick fields bigger would shift the other bytes out of place for an existing Sony parser.

## How often do the extras change?

The repository's `PROTOCOL.md`, `TEST_RESULTS.md`, and `STEAM_INPUT_RATE.md` record the XInput-mode enhanced report `0x12`, activated by the nonpersistent heartbeat. Historical receiver tests observed approximately 217–222 reports per second, carrying the extras and motion data.

An 8,000 Hz virtual controller can send the same button value over and over. That doesn't mean the physical pad checks the button 8,000 times a second. I'd repeat the test on current firmware before calling the older result a fixed limit. It doesn't measure button latency either.

I'd count the ordinary controls, extras and IMU separately, then compare those counts with virtual reports and what Steam and a game actually see.

## Will Steam recognize it?

Valve supports generic DirectInput pads, and SDL supports custom mappings and paddles. I'd still have to try the new Panda device in Steam to see which controls actually show up. A mapping in my own SDL process won't automatically carry over to Steam.

These are the docs I checked.

- [Valve's supported input devices](https://partner.steamgames.com/doc/features/steam_controller/device)
- [SDL custom gamepad mappings](https://wiki.libsdl.org/SDL3/SDL_AddGamepadMapping)
- [SDL paddle/button semantics](https://wiki.libsdl.org/SDL3/SDL_GamepadButton)

The first thing I'd try is binding all four buttons in Steam. It's a lot easier to change the virtual format before building the rest of the UI.

## Other things I'd check

**GameSir Connect** — I'd start with a button that opens Connect. Embedding its window means dealing with focus, scaling, dialog boxes and app updates. Let go of the device when Connect needs it for settings or firmware updates and find it again afterward. An allowlist doesn't tell you whether both apps can use the device at once.

**Device visibility** — Keep the Steam filter alongside HidHide. If you allow Steam to see a hidden virtual controller, it may also see the hidden physical one. Check what Steam and the game each see on startup, reconnect and exit. [HidHide setup guide](https://docs.nefarius.at/projects/HidHide/Simple-Setup-Guide/)

**Latency** — `OnSubmitLatencyMicros` times the work inside `HMController.SubmitState`. Keep that separate from report intervals and any delay you can measure between reading input and sending output. Button-to-screen latency needs its own test.

**Performance** — I'd aim to keep the precision the controller gives us and add as little delay as possible. The current bridge loses some stick detail, and the extras arrive at their own rate. The README also shows a fairly steep CPU cost at 8K. Check CPU usage and game stability alongside the report counts.

**Other controllers** — A separate adapter per model makes sense. Each one still needs a way to read the extras in the chosen mode. GameSir's heartbeat isn't going to expose every other brand's paddles.

## What I'd test first

1. Produce one virtual device with the intended identity and genuinely higher-resolution stick fields.
2. Show four distinct, independently configurable extra inputs in Steam Input and verify different bindings in an ordinary test game.
3. Feed a known sequence of small axis changes through the virtual device and Steam with linear settings. Check which steps survive the trip.
4. Measure physical source freshness, extra-control arrivals, virtual submissions, and game-facing behavior separately. Establish a stable 1,000 Hz target before assessing the benefit and cost of higher rates.
5. Verify device isolation, reconnect behavior, and cleanup without changing unrelated devices or leaving duplicate game inputs.

If that works, I'd look at integrating configuration software and adding other controllers.
