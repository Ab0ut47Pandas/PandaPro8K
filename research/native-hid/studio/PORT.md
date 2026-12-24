# The first offline tests with controller 2.4.2 and receiver 1.4.2

> Looking for the files I actually ran on hardware? See the [Studio guide](README.md) for the later `_Key` tests.

**I didn't flash either device in this December 24, 2026 experiment.** GameSir Connect 1.17.12 shipped two variants for each device. The files in the signed installer matched the ones on my PC. Connect's update log showed it used Key for both devices. Here I looked at the separate No_Key files.

**Don't use the older flashing instructions with these files.** Even the same version number, USB revision and file size can't tell you whether the variants are interchangeable.

## What I had to compare against

Key packages were already around before this update. The [October 21 release](https://github.com/Ab0ut47Pandas/PandaPro8K/tree/native-hid-research-2026-10-21/research/native-hid) and the local update logs show where each set of files came from.

| Controller / receiver | Inputs used for the edits | Best evidence |
| --- | --- | --- |
| 2.2.9 / 1.3.5 | Key / Key | Both original update logs recorded the exact result SHA-256 from the published manifests and a successful updater return. Subsequent HID captures measured both connections. |
| 2.3.9 / 1.3.9 | Key / Key | Both preserved candidate files and source packages match the local December 13 manifests. Offline checks only. |
| 2.4.2 / 1.4.2 | No_Key / No_Key | The four edits were evaluated offline on this variant. The Key packages installed by Connect are stock. No modified Key package was submitted or rejected for these versions. |

The October [patches](../docs/patches.md) reproduce changes to specific GameSir files. They can't find the same report code in a different build. I didn't repeat the key-recovery step described in the original notes. I'd only looked at No_Key for this experiment, so I didn't have a new Key candidate yet. I saw no evidence here of a new production requirement, an extra signature check or a change aimed at this project.

I checked the [capture index](../evidence/capture-index.json) and all seven native HID summaries against the tagged release. Studio got the same stick-change count for every second when I replayed the reports. The stock wireless recording starts with a long pause, so I used seconds 29 through 38 for that one and 1 through 10 for the rest. Each row covers ten seconds of movement on the same pair.

| Recorded state | USB stick changes/s | Wireless stick changes/s |
| --- | ---: | ---: |
| October before each relevant rate edit | 1,000.0 | 100.0 |
| October final patched pair, wireless after cold reconnect | 3,999.9 | 3,983.3 |
| December stock 2.4.2 / 1.4.2 | 1,000.2 | 100.0 |

The October wired baseline already had the radio timing change. The wireless baseline was fully stock. With the finished controller patch and the old stock receiver, I got 496.8 wireless changes/s over the same ten seconds. That's why I went back to look at the receiver.

## Four edits

| Component | Runtime address | Offset in app.bin | Change |
| --- | --- | --- | --- |
| Controller | `0x10915a` | `0xe68ca` | Lower the comparison on the radio report timer from 10 to 2. Keep the same branch target. |
| Controller | `0x6027480` | `0x27380` | Replace the count-zero branch in the mode 11 wired path with two NOPs. Leave the preceding enable check and following count reset intact. |
| Receiver | `0x6001650` | `0x1550` | Start the non-mode-12 clamp decision at zero. Preserve the mode-12 branch, special override and high-speed mode mask. |
| Receiver | `0x60058ac` | `0x57ac` | Replace 40 bytes of native axis copying. Read four halfwords from context + `0x62` and write the same big-endian report fields. |

These addresses only apply to the application images in the [controller checks](data/controller-validation.json) and [receiver checks](data/receiver-validation.json). **Don't use them as offsets in a UFW file.**

The radio counter is at controller context + `0x138`. The timer uses a base of +`0x130` and increments the halfword at +8 by two. The radio code tests this counter before the 13-byte report check. The wired mode table targets `0x602746c` for mode 11. Its indexed counter at `0x860 × 4` matches the increment helper's +`0x2180`. The helper has one direct call from `0x11fffc`.

The receiver's mode 11 table entry points to `0x6005240`. The normal native builder sets r5 to the report base at context + `0x540`. A branch walk covered 86 instruction addresses including the start of the edit and all 15 hat entries. The builder preserves r5 until the replacement. The [new assembly](receiver-142.s) keeps r1 at context + `0x237` for trigger handling. The XInput builder uses +`0x62` for its four axis reads. No direct branches into the middle of the replaced instructions were found.

## How I checked the builds

- Rebuilding either original package with its own unmodified app produced the original bytes.
- Both application copies in each experimental package matched. The header, table, flash, directory and application CRC checks passed. All eight non-flash entries were unchanged in each package.
- Only the listed instruction ranges changed in the applications. Four controller application bytes and 21 receiver application bytes differ. The corresponding container deltas affect 32 and 66 bytes including both copies and checksums.
- The same 39-byte native HID descriptor occurs once in each stock and modified application at offsets `0xbda52` and `0x7df20` respectively.
- The receiver test interpreted the 18 instructions from the rebuilt disassembly on 625 boundary vectors and 1,000 deterministic random vectors. It checked the order and endianness of all four axes, the entire simulated memory and the preserved r0, r1, r5 and r6 register values. This test covers the replacement block only.
- Studio requires exact stock and result SHA-256 values, checks in-memory reversal and verifies saved files. The original 2.2.9 and 1.3.5 patch catalog and hardware writer remain separate.

## What Connect logged

Connect 1.17.12 uses a common package to identify a device in recovery. The installed `uDiskDfuUtil.ts` distinguishes a chip mismatch from a package variant mismatch and selects a model package after that check. Its `udiskUpgradWoker.js` then checks the file and queries the target. The worker logs the updater's return value separately from the file load.

Both upgrades on this PC had matching package and target IDs. Here's what Connect logged on December 24, 2026.

| Target | Common package | Selected package | Previous version | Updater return | Subsequent version |
| --- | --- | --- | --- | ---: | --- |
| Controller | JL703N_Key | GS_G7_Pro_CE_DV_V242_Key | 2.2.9 | 0 | 2.4.2 over USB |
| Receiver | JL703N_Key | GS_G7_Pro_CE_DG_V142_Key | 1.3.5 | 0 | 1.4.2 over wireless |

I didn't try No_Key on either device. [JieLi's file reference](https://doc.zh-jieli.com/Tools/zh-cn/firmware_tools/faqs/file_ext_readme.html) describes the inputs to its own production tools. It does not establish that GameSir changed the G7 update requirements. [GameSir's recovery instructions](https://gamesir.com/support/manuals/gamesir-g7-pro-aimlabs-edition) describe vendor updates. A recovery connection can start an update.

### Vendor file parser

For the [ten recorded file checks](data/vendor-file-checks.json) I used the installed 32-bit DLL with SHA-256 `7e2ac7c2bed6266a391c830699763706d4d5628ce1676cfc31dd763b8d3c7e78`. I checked the runtime, modules and worker files against the signed Connect installer. Each process used only `JL_loadUfwData`, `JL_getUfwPidVid` and `JL_getUfwCrc`. All ten files parsed with the expected product and version labels. The recorded CRC pair was unchanged between each modified file and its corresponding original. Only a complete SHA-256 match identifies a file in Studio. I didn't send any commands to a device during this check.

## What the file checks couldn't tell me

I still didn't know whether either device would accept these No_Key images, boot, reconnect or recover. I hadn't tested report rates, Steam Input, rumble, the extra buttons, XInput or profile retention with them. I took the [stock measurements](README.md#what-we-verified) before this port. The older pair's roughly 4,000 changes per second was the goal.

Before a hardware test I'd need to confirm which packages this pair accepts and how to recover it. **Don't substitute a No_Key package for a Key package.**
