> October 20, 2026 · Before the first firmware test. [See the later results](../docs/results.md).

# What do 8K polling and 4,096 stick levels buy you?

For this pass I used public documentation and the firmware I'd already decoded. I didn't send controller commands or change firmware, profiles, drivers or Steam settings.

XInput has plenty of room for 4,096 stick positions. Getting them to the PC quickly depends on the hardware, firmware, connection and software that reads them. I didn't need to find spare bits in XInput for either one.

## What “8K” and “4K” mean here

The official [GameSir G7 Pro 8K product page](https://gamesir.com/products/gamesir-g7-pro-8k-pc) advertises 8,000 Hz polling, a 12-bit ADC, and 4,096 joystick levels. These are manufacturer specifications, not measurements of this particular controller in its present mode.

- 8,000 Hz is a frequency: one opportunity every 0.125 ms.
- 4,096 levels is a count of positions along an axis: 12 bits because 2^12 = 4,096.
- A configured 4,000 Hz report rate is a third number, separate from resolution. The earlier live profile read selected 4,000 Hz and the app's highest `>12` resolution option. Those selections do not establish effective throughput or usable sensor precision.

Microsoft's [XINPUT_GAMEPAD](https://learn.microsoft.com/en-us/windows/win32/api/xinput/ns-xinput-xinput_gamepad) format provides a signed 16-bit field for each stick axis, covering -32,768 through 32,767. A 12-bit measurement fits easily in that space. Expanding 4,096 sensor codes into a 65,536-code output range does not create additional independent measurements.

## Why fast XInput is possible

A lot happens between moving your thumb and seeing the result.

`physical movement -> sensor conversion -> firmware processing -> radio/USB -> Windows input state -> game read -> simulation/rendering`

The [XInputGetState API](https://learn.microsoft.com/en-us/windows/win32/api/xinput/nf-xinput-xinputgetstate) retrieves the current controller state. It does not specify a universal 125 Hz or 1,000 Hz limit in that function's contract. This absence is not proof that every driver or device supports 8,000 fresh states per second.

High-speed USB interrupt endpoints can be serviced once per 125-microsecond microframe. Full-speed USB interrupt endpoints have a minimum 1 ms interval. This provides a normal USB mechanism for 8,000 transfer opportunities per second when supported by the device and host. The endpoint descriptor is firmware-defined; this pass did not verify the active endpoint configuration or prove every stage of this controller's 8K mode. See [Microsoft's USB endpoint documentation](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/usbspec/ns-usbspec-_usb_endpoint_descriptor).

I could call `XInputGetState` 8,000 times a second and keep getting the same answer. Microsoft documents [dwPacketNumber](https://learn.microsoft.com/en-us/windows/win32/api/xinput/ns-xinput-xinput_state) as a change indicator. I'd also check the stick and button values themselves, since noise can change a number on a stationary stick. API calls, USB reports, new positions and physical latency each need their own measurement.

The firmware inspection supports a concrete explanation for the GameSir's mode difference. Its receiver has one 16-bit stick-state source used by XInput and a separate 13-byte state block used by extended HID. The latter has the minimum gate discussed in [the firmware research report](wireless-gate.md). A fresh stock-firmware test is still needed to confirm the active native HID path on this setup.

The additional pass checked the receiver's fast-state queue against the same-chip SDK ROM symbols: `0x1FD38` is `cbuf_get_data_size`, and `0x1FD00` is `cbuf_read`. The routine reads eight-byte samples and reconstructs four 16-bit values into context `+0x50`. This strengthens the identification of the separate stick-data path. It does not establish its runtime rate or availability while native HID mode is active. Reference: [JL703N ROM symbols](https://gitlab.zh-jieli.com/JL-Studio/SoundBox/703N/JL703N_SoundBox_1.0.0/-/blob/SDK_1.0.0_patch_00.13/SDK/cpu/br27/maskrom_stubs.ld).

## How much waiting time can a faster report save?

Say you move the stick at a random point between two fresh reports. If the reports arrive at regular intervals and you ignore other delays, the average wait is half an interval.

| Fresh update rate | Interval | Average wait in this model |
| ---: | ---: | ---: |
| 100 Hz | 10 ms | 5 ms |
| 250 Hz | 4 ms | 2 ms |
| 500 Hz | 2 ms | 1 ms |
| 1,000 Hz | 1 ms | 0.5 ms |
| 2,000 Hz | 0.5 ms | 0.25 ms |
| 4,000 Hz | 0.25 ms | 0.125 ms |
| 8,000 Hz | 0.125 ms | 0.0625 ms |

These are calculations, not measured controller-to-screen latency. Sampling, filtering, radio scheduling, host buffering, game timing, and display timing all remain outside this model. Combining two independently paced stages also needs more than this one-stage calculation.

In this model, going from 100 to 1,000 Hz saves 4.5 ms on average. Going all the way from 1,000 to 8,000 Hz saves another 0.4375 ms. The jump from 4,000 to 8,000 Hz accounts for just 0.0625 ms of that.

Even with a 144 Hz display, a game that checks once a frame might pick up a slightly newer position at 8K. It doesn't have to simulate 8,000 separate inputs a second to get that benefit.

I'd aim for a steady 1,000 fresh updates a second with clean input and little filtering delay first. Then I'd try higher rates if the whole setup handles them. That's how I'd prioritize the work. I haven't measured where people stop feeling a difference.

## How much stick precision is useful?

Here's how big a single step would be if every step across an axis were the same size.

| Bits | Available codes | One step as a percentage of full axis span |
| ---: | ---: | ---: |
| 8 | 256 | 0.3922% |
| 10 | 1,024 | 0.09775% |
| 12 | 4,096 | 0.02442% |
| 16 | 65,536 | 0.001526% |

These step sizes use `100 / (2^bits - 1)`. Actual calibration, dead zones, saturation, and response curves can change the usable distribution.

As a scale illustration, if the stick cap moved 20 mm across its full axis, 12-bit spacing would correspond to about 0.00488 mm, or 4.88 micrometers. At 16 bits it would be about 0.305 micrometers. This is a hypothetical travel distance and an ideal linear mapping, not a measurement of this stick or a statement about human hand accuracy.

The useful limit is reached when smaller code steps are outweighed by sensor noise, mechanical variation, calibration error, the game's dead zone/response curve, or movement that the player cannot control repeatably. More bits in the packet do not prove more useful precision. ADC manufacturers distinguish nominal resolution from noise-limited effective and noise-free resolution for this reason; see [Analog Devices' explanation](https://www.analog.com/en/resources/technical-articles/noise-enob-and-effective-resoluition-in-analog-to-digital-converter-circuits--maxim-integrated.html).

I wouldn't throw away the finer GameSir fields until I'd measured them. With the same calibration and response curve, going from 8 to 12 bits gives you more steps between center and the edge. It doesn't make you turn faster at full stick. A setting in the vendor app might also change the curve, so I'd check what actually comes out.

There's no simple conversion from stick positions to pixels either. A game can use stick position to choose a turn speed and then apply that speed over time.

## How much can a driver fix?

Software can decode vendor protocols, expose extra buttons, preserve available precision, timestamp samples, and translate input into formats games understand. There are already projects addressing parts of this: [SDL's GameSir driver](https://github.com/libsdl-org/SDL/blob/main/src/joystick/hidapi/SDL_hidapi_gamesir.c) decodes the extended report, and [HIDMaestro](https://github.com/hifihedgehog/HIDMaestro) implements virtual controller interfaces. Their existence does not verify an 8K end-to-end path on this setup.

A driver can estimate where the stick went between samples. It can't recover the exact positions the controller threw away or never sent over the radio. Older games also need a way to read an extra button. Public XInput defines which buttons it knows about and reserves the other bits.

Newer designs can retain more information. Microsoft's [GameInput input stream](https://learn.microsoft.com/en-us/gaming/gdk/docs/features/common/input/overviews/input-fundamentals) supports timestamp-ordered readings and access to recent history, but the device must supply suitable data and the application must use the API. Firmware, host software, and game support all contribute to the result.

Next I wanted a stock native HID recording. Then I could see if I could keep all four buttons and get fresh, fine-grained stick readings at the same time. The one-byte counter change was still an offline experiment. I didn't change the firmware again here.
