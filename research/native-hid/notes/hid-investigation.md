> October 20, 2026 · First look at the native reports. [See the later results](../docs/results.md).

# Where do the sticks get updated?

I read the decoded applications on my PC. I didn't send any commands to the controller or change its firmware.

**Follow-up** — I traced the controller's 13-byte wireless state to the receiver's extended HID report code. A counter there fit the 10 ms gap I was seeing (100 Hz). I wrote up the offline threshold test and package round trips in the [next note](wireless-gate.md). I still needed a fresh stock recording and a way to check whether the device would accept the file.

## What I wanted to find out

Where does native HID pick up a new stick position, and how does XInput do it? I needed to count new positions separately from USB packets.

In August I saw about 1,000 HID reports a second over the receiver and only about 100 new stick positions. I couldn't tell which firmware I'd used, so I wanted to try 2.2.9 both wired and wireless before deciding where to look.

- If only wireless is slow, check the receiver's input and HID output first. The controller could also behave differently over wireless.
- If both are slow, look for a shared timer on the controller and see how it handles sticks in each mode.
- If both are fast, the old recording alone isn't a reason to change the firmware.

## Landmarks in the code

These byte offsets are in the extracted `app.bin`. Don't use them as package offsets or patch locations.

| Image | String | String file offset | Raw candidate pointer occurrence |
| --- | --- | --- | --- |
| Controller 2.2.9 | `ScanStickInit` | `0xA262F` | `0x24106` |
| Controller 2.2.9 | `usb change xinput mode!` | `0xA6A40` | `0x3422` |
| Controller 2.2.9 | `usb change dinput mode!` | `0xA6A60` | `0x3474` |
| Controller 2.2.9 | `joypad task init` | `0xA6C30` | `0x4D356` |
| Receiver 1.3.5 | `usb change xinput mode!` | `0x872C0` | `0x13CA` |
| Receiver 1.3.5 | `usb change dinput mode!` | `0x87300` | `0x13EA` |
| Receiver 1.3.5 | `joypad task init` | `0x873F0` | `0x2E764` |
| Receiver 1.3.5 | `[HS24G]24g input rate=%d` | `0x911BA` | Not found with the simple literal scan |
| Receiver 1.3.5 | `[HJC_TIMER]stick_packet_cnt = %d` | `0x93C1F` | Not found with the simple literal scan |

Candidate pointer addresses were calculated as `0x06000100 + string_file_offset`, consistent with the package entry address, then searched as four little-endian bytes. Some string references may require relocation or instruction decoding; absence from this simple scan does not mean the strings are unused. Disassembly must establish the actual referencing routines and their behavior.

The receiver's input-rate and stick-packet-counter logs are particularly relevant leads because they may help distinguish wireless input processing from USB report generation. Their names alone do not establish what is counted, how often the counter changes, or which mode uses the code.

## The path I wanted to trace

`stick scan / wireless receive -> latest stick state -> mode-specific report builder -> USB endpoint sender`

Follow the XInput and DInput mode-switch paths to the callbacks or mode variables they select. Identify the two report builders, their source state buffers, and their scheduling triggers. Look for timer callbacks, counters, mode-specific divisors, and conditions that permit a buffer refresh. Determine whether repeated HID packets use old data even while a newer state exists elsewhere.

Search for a 10 ms schedule or one-in-ten update condition only as a hypothesis suggested by the historical measurement. A literal `10` or a USB polling setting by itself is not evidence of the cause.

Once I knew where the sticks came from, I wanted to check the extra buttons in both the report and the descriptor. Changing what the descriptor advertises can't add a missing button or a fresh sample.

## Analysis files

I kept the binaries, hashes and offline decoder in `gamesir-firmware-research/`. The original extraction report is `gamesir-firmware-inspection.md`. I put the later timing theory, disassembly and offline checks in `gamesir-firmware-research-progress.md`. I hadn't tried a modified build on the device yet.
