# G7 Pro 8K PC controller 2.4.2 and receiver 1.4.2

> This page records an earlier No_Key study. For the later Key packages and hardware results, see the [Studio 0.5 guide](README.md).

**Offline evidence only, December 24, 2026. No hardware writes.** GameSir Connect 1.17.12 shipped two variants per device. The signed installer's embedded files matched this PC's package folder. The Connect log for the actual pair recorded Key files for both components. This experiment covers only the separate No_Key variants. The common version number, USB revision and file length cannot establish interchangeability. Do not use the older flashing instructions for these files.

## What changed since the working build

The Key variant predates this update. The [October 21 release](https://github.com/Ab0ut47Pandas/PandaPro8K/tree/native-hid-research-2026-10-21/research/native-hid) and the local update logs establish three separate milestones.

| Controller / receiver | Inputs used for the edits | Best evidence |
| --- | --- | --- |
| 2.2.9 / 1.3.5 | Key / Key | Both original update logs recorded the exact result SHA-256 from the published manifests and a successful updater return. Subsequent HID captures measured both connections. |
| 2.3.9 / 1.3.9 | Key / Key | Both preserved candidate files and source packages match the local December 13 manifests. Offline checks only. |
| 2.4.2 / 1.4.2 | No_Key / No_Key | The four edits were evaluated offline on this variant. The Key packages installed by Connect are stock. No modified Key package was submitted or rejected for these versions. |

In October the work started from specific, already-built GameSir packages. The [published deltas](../docs/patches.md) reproduce those exact results. They do not locate the equivalent report logic in a different build. The original research records include a key-recovery step. This port did not repeat it. The absence of a current Key candidate reflects the scope of this experiment. No finding here establishes a new production requirement, a new signature check or deliberate targeting of the project.

The [capture index](../evidence/capture-index.json) and all seven native HID summaries matched the tagged GitHub release. Replaying the archived reports through Studio reproduced every published one-second stick-change count. The old stock wireless recording has a long idle start, so the table uses seconds 29 through 38 for that recording and seconds 1 through 10 for the other recordings. These are ten-second motion windows on one pair.

| Recorded state | USB stick changes/s | Wireless stick changes/s |
| --- | ---: | ---: |
| October before each relevant rate edit | 1,000.0 | 100.0 |
| October final patched pair, wireless after cold reconnect | 3,999.9 | 3,983.3 |
| December stock 2.4.2 / 1.4.2 | 1,000.2 | 100.0 |

The October wired baseline already had the controller's radio timing edit. The October wireless baseline was fully stock. With the final controller and the old stock receiver, the same ten-second window measured 496.8 wireless changes/s. That intermediate result is why the receiver matters to the original 4 kHz goal.

## Four edits

| Component | Runtime address | Offset in app.bin | Change |
| --- | --- | --- | --- |
| Controller | `0x10915a` | `0xe68ca` | Lower the comparison on the radio report timer from 10 to 2. Keep the same branch target. |
| Controller | `0x6027480` | `0x27380` | Replace the count-zero branch in the mode 11 wired path with two NOPs. Leave the preceding enable check and following count reset intact. |
| Receiver | `0x6001650` | `0x1550` | Start the non-mode-12 clamp decision at zero. Preserve the mode-12 branch, special override and high-speed mode mask. |
| Receiver | `0x60058ac` | `0x57ac` | Replace 40 bytes of native axis copying. Read four halfwords from context + `0x62` and write the same big-endian report fields. |

The addresses are specific to the application images listed in the [controller checks](data/controller-validation.json) and [receiver checks](data/receiver-validation.json). Do not apply them as offsets in a UFW container.

The radio counter is at controller context + `0x138`. The timer uses a base of +`0x130` and increments the halfword at +8 by two. The radio code tests this counter before the 13-byte report check. The wired mode table targets `0x602746c` for mode 11. Its indexed counter at `0x860 × 4` matches the increment helper's +`0x2180`. The helper has one direct call from `0x11fffc`.

The receiver's mode 11 table entry points to `0x6005240`. The normal native builder sets r5 to the report base at context + `0x540`. A branch walk covered 86 instruction addresses including the start of the edit and all 15 hat entries. The builder preserves r5 until the replacement. The [new assembly](receiver-142.s) keeps r1 at context + `0x237` for trigger handling. The XInput builder uses +`0x62` for its four axis reads. No direct branches into the middle of the replaced instructions were found.

## Validation

- Rebuilding either original package with its own unmodified app produced the original bytes.
- Both application copies in each experimental package matched. The header, table, flash, directory and application CRC checks passed. All eight non-flash entries were unchanged in each package.
- Only the listed instruction ranges changed in the applications. Four controller application bytes and 21 receiver application bytes differ. The corresponding container deltas affect 32 and 66 bytes including both copies and checksums.
- The same 39-byte native HID descriptor occurs once in each stock and modified application at offsets `0xbda52` and `0x7df20` respectively.
- The receiver test interpreted the 18 instructions from the rebuilt disassembly on 625 boundary vectors and 1,000 deterministic random vectors. It checked the order and endianness of all four axes, the entire simulated memory and the preserved r0, r1, r5 and r6 register values. This test covers the replacement block only.
- Studio requires exact stock and result SHA-256 values, checks in-memory reversal and verifies saved files. The original 2.2.9 and 1.3.5 patch catalog and hardware writer remain separate.

## What Connect verified

Connect 1.17.12 uses a common package to identify a device in recovery. The installed `uDiskDfuUtil.ts` distinguishes a chip mismatch from a package variant mismatch and selects a model package after that check. Its `udiskUpgradWoker.js` then checks the file and queries the target. The worker logs the updater's return value separately from the file load.

On the test PC the package and target IDs matched for both upgrades. Connect recorded these results on December 24, 2026.

| Target | Common package | Selected package | Previous version | Updater return | Subsequent version |
| --- | --- | --- | --- | ---: | --- |
| Controller | JL703N_Key | GS_G7_Pro_CE_DV_V242_Key | 2.2.9 | 0 | 2.4.2 over USB |
| Receiver | JL703N_Key | GS_G7_Pro_CE_DG_V142_Key | 1.3.5 | 0 | 1.4.2 over wireless |

We did not try No_Key on either device. [JieLi's file reference](https://doc.zh-jieli.com/Tools/zh-cn/firmware_tools/faqs/file_ext_readme.html) describes the inputs to its own production tools. It does not establish that GameSir changed the G7 update requirements. [GameSir's recovery instructions](https://gamesir.com/support/manuals/gamesir-g7-pro-aimlabs-edition) describe vendor updates. A recovery connection can start an update.

### Vendor file parser

For the [ten recorded file checks](data/vendor-file-checks.json) we used the installed 32-bit DLL with SHA-256 `7e2ac7c2bed6266a391c830699763706d4d5628ce1676cfc31dd763b8d3c7e78`. We verified the runtime, modules and worker files against the signed Connect installer. Each process used only `JL_loadUfwData`, `JL_getUfwPidVid` and `JL_getUfwCrc`. All ten files parsed with the expected product and version labels. The recorded CRC pair was unchanged between each modified file and its corresponding original. Only a complete SHA-256 match identifies a file in Studio. No device calls were made during this check.

## What remains unknown

Package acceptance, boot, reconnection, physical recovery, actual rates, Steam Input, rumble, extra buttons, XInput and profile retention are unverified on these experimental images. The [measured stock rates](README.md#what-we-verified) were obtained before this port. Reaching the older pair's roughly 4,000 changes per second is a target.

A supported package path for the test pair and a verified recovery method still need investigation before considering any hardware trial. Do not treat either No_Key package as a replacement for a Key package.
