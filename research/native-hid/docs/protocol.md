# How the G7 sends native input

Press **Home/Logo + A** for native mode. On my pad Windows shows `3537:10B8` and the product name `GameSir-G7 Pro 8K`.

There are several HID collections on that device. The one I read has usage page `0xFFF0`, usage `0x0040` and 37-byte input reports. A browser tester can show nothing on the sticks while this collection is still getting data.

The packet layout follows the [SDL GameSir HID driver](https://github.com/libsdl-org/SDL/blob/main/src/joystick/hidapi/SDL_hidapi_gamesir.c). The table includes the Windows report ID.

| Bytes | Meaning used here |
| --- | --- |
| 0–2 | `43 A1 C8` header |
| 3–6 | Four button/hat bytes |
| 7–14 | LX, LY, RX, RY as signed 16-bit, big-endian values |
| 15–16 | Left/right triggers, 0–255 |
| Remaining bytes | Auxiliary/motion fields; not used to infer fresh stick rate |

Count offsets from zero. The decoder also handles reports that start with `A1 C8` because Windows left out the report ID. Up is positive on native Y. Flip the sign if you're drawing the stick on screen.

For the four button bytes after `A1 C8`, L4 is byte 2 bit `0x40`, R4 is byte 2 bit `0x80`, L5 is byte 3 bit `0x01`, and R5 is byte 3 bit `0x02`. L5/R5 are the additional shoulder buttons, sometimes called M1/M2 elsewhere.

## Why wireless native was slower

The stock receiver has two stick sources:

```text
Fast wireless stick samples -> receiver context +0x50 -> XInput axes

Legacy 13-byte state block -> receiver context +0x21C -> native axes/buttons/triggers
```

The controller originally waited for a count of 10 before updating the older state. I lowered that to 2. Fresh wireless stick readings jumped from about 100 Hz to 500 Hz, but the receiver was still reading from the slower source.

The receiver was already getting all four 16-bit axes from eight-byte samples in its fast queue. The final patch takes the native axes from there too and leaves the rest of the native report alone. The captures after the flash showed the faster values coming through.

Speeding up USB alone could have just sent me more copies of the same stick position.

## What starts the stream?

SDL's driver sends `A2 01 00` when opening native extended input. The live output report is 37 bytes including report ID A2, with unused bytes padded to zero. The wired handler was traced to a RAM flag enabling streaming; this command is not a firmware update or profile write.

The recorder and tester only listen. On my PC, Steam/SDL had already started the stream. If Windows sees your device but you're getting no reports, check that first. Don't send unrelated vendor commands to get a read-only test working.

## Where the older bridge fits

PandaPro8K's existing bridge uses normal XInput identities `3537:10C5` / `3537:10C6` and enhanced report `0x12` after a nonpersistent `0F F2` heartbeat. That is a different protocol from native `43 A1 C8` input. Its button offsets and initialization shouldn't be copied into the native decoder.

The bridge's virtual controller and ordinary XInput buttons stay the same. A reader that understands the native report can now get the faster sticks and all four extras together.
