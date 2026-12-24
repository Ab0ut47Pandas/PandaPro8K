> October 20, 2026 · Steam settings and earlier recordings. [See the later results](../docs/results.md).

# Is Steam limiting the stick rate?

I checked local binaries, old captures and reports, Steam logs, public code and documentation. I left Steam, controller settings and firmware alone.

## The polling option I found

At file offset `0x12D2010` in my copy of `<Steam>/steamclient64.dll` I found this help text.

> SteamInput Active Polling interval in microseconds. Default 2000us = 500hz

Right next to it, at `0x12D2060`, is `controller_rate`. The client also lists an idle default of 50,000 microseconds (20 Hz).

That gave me the documented default in this build. I still didn't know the live value, the range Steam accepts, what each backend does, what reaches a game or whether Steam could keep up at 8,000 Hz.

The file was 26,544,280 bytes. I saved the full hash and the strings in `work/steam_input_limits/steam_polling_strings.json`.

## Does DInput always mean 100 Hz or 8 bits?

I couldn't find either limit in Valve's docs on DirectInput gamepads. The earlier Steam logs showed HIDAPI for the 8BitDo in DInput mode. [SDL's GameSir driver](https://github.com/libsdl-org/SDL/blob/main/src/joystick/hidapi/SDL_hidapi_gamesir.c) reads HID directly too. That doesn't tell me which version of the driver Steam shipped or how my client used it.

I needed separate counts for the physical reports, the fresh positions in them, what Steam processed and what the game saw.

## Where else the rate can drop

- USB full-speed interrupt endpoints have a minimum polling period of 1 ms; high-speed interrupt endpoints can use 125 microseconds. Those correspond to 1,000 and 8,000 service intervals per second. The active device speed and endpoint configuration matter. See [Microsoft's endpoint descriptor documentation](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/usbspec/ns-usbspec-_usb_endpoint_descriptor).
- Xbox-style gamepad output has signed 16-bit stick axes, and Steam's native analog-action API uses floating-point values. These formats do not impose an 8-bit stick ceiling. They do not themselves guarantee that a particular input backend preserves all available precision. See [XINPUT_GAMEPAD](https://learn.microsoft.com/en-us/windows/win32/api/xinput/ns-xinput-xinput_gamepad), [Steam gamepad emulation](https://partner.steamgames.com/doc/features/steam_controller/getting_started_for_devs), and [ISteamInput](https://partner.steamgames.com/doc/api/ISteamInput).
- In the old GameSir run I could already see repeated stick values in the physical reports, before Steam emulated a gamepad. Steam's output rate alone couldn't explain those repeats. I didn't know the firmware version, so I needed a new recording.

## What I'd measure next

I'd record native HID and Steam's game output during the same movement, in the same mode, and write down Steam's live polling setting. I'd try that wired and over the receiver on current firmware before choosing where to make changes.
