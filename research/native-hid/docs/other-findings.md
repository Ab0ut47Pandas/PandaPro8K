# A few things I wanted to check along the way

## 8BitDo Ultimate 2 Wireless

I started with an Ultimate 2 Wireless and its own 2.4 GHz receiver. I wanted to bind the extra buttons separately in Steam and keep the finer stick output I got in XInput.

On mine, DInput gave each of the four axes 8 bits (0–255). I checked the descriptor and hit all 256 values on one axis in a sweep. In XInput I saw thousands of different codes per axis.

| Axis | DInput codes observed | XInput codes observed |
| --- | ---: | ---: |
| LX | 254 | 3,218 |
| LY | 256 | 2,990 |
| RX | 255 | 2,441 |
| RY | 255 | 2,468 |

DInput still sent about 1,000 reports a second. How often a position arrives and how precisely the report describes it are separate questions. I moved the sticks by hand for each XInput run, so the counts aren't a maximum or a measure of accuracy.

I tried PL, PR, L4 and R4 separately in XInput. A and B showed up, but I couldn't find the four extras in XInput, Raw Input, keyboard, mouse or consumer controls. The vendor collection stayed quiet when I just listened. A simple remapper would need something to read. There could still be a vendor request or firmware option I missed.

Scaling an 8-bit value up can't bring back positions the pad left out. Circularity correction changes the shape of the response, but you still have the same number of steps. I didn't change any 8BitDo firmware in these tests.

## Is DInput inherently limited to 8 bits or 100 Hz?

I wouldn't generalize from these two controllers. The firmware, what's actually in the HID report and how the app reads it all matter.

The GameSir extended report already carries four signed 16-bit axes. On this setup I recorded roughly 4,000 fresh changes a second in patched native mode. Calling it DInput tells you very little about how Steam gets those values.

## How much of that does Steam see?

In the Steam build I checked, the help text for `controller_rate` listed a default active interval of 2,000 microseconds (500 Hz). That tells me what the help text said. I didn't measure the live setting, a limit for every input backend or what reached the game in this test.

Here I counted fresh input from the physical controller. The [bridge tests](../../../RATE_TESTING.md) also count how often Panda sends virtual reports. Steam can process those at its own pace, and the game gets another say in how often it reads them.

## Can XInput keep up?

[XINPUT_GAMEPAD](https://learn.microsoft.com/en-us/windows/win32/api/xinput/ns-xinput-xinput_gamepad) already uses signed 16-bit stick fields. An axis with 4,096 possible values fits just fine. To measure fresh states you have to count changes in the values you get back. You can call `XInputGetState` thousands of times and read the same position every time.

High-speed USB can service interrupt endpoints in 125-microsecond microframes. Full speed has a minimum 1 ms interrupt interval. The controller, firmware, radio and host still need to supply fresh data at that rate. [Microsoft's endpoint documentation](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/usbspec/ns-usbspec-_usb_endpoint_descriptor) explains the speed-dependent interval rules.

## When does more become overkill?

Suppose the controller sends reports at regular intervals and you move the stick at a random point between two reports. On average you'll wait half an interval for the next one.

| Fresh rate | Interval | Average wait in that model |
| --- | ---: | ---: |
| 100 Hz | 10 ms | 5 ms |
| 500 Hz | 2 ms | 1 ms |
| 1,000 Hz | 1 ms | 0.5 ms |
| 4,000 Hz | 0.25 ms | 0.125 ms |
| 8,000 Hz | 0.125 ms | 0.0625 ms |

Going from 100 to 1,000 Hz saves a lot more waiting time here than going from 4,000 to 8,000 Hz. This calculation can't tell you the controller's actual latency or whether you'd feel the difference.

The same goes for precision. A 16-bit field leaves room for plenty of positions, but noise, mechanics, calibration, dead zones, filtering and the game's response curve all matter. I wanted to keep the existing axes, remove the delay I'd measured in firmware and see what came through.

## Battery and Connect

I haven't run the battery down on stock and patched firmware to compare them. The receiver reuses a fast radio buffer, but the earlier controller change also lets it update the older wireless state more often. I don't know what that costs in battery life yet.

After the receiver patch I could still read the version, active profile and the settings I checked in normal XInput. I didn't test every edit in the Connect app, calibration or firmware updates. Updating through Connect could overwrite the patches.
