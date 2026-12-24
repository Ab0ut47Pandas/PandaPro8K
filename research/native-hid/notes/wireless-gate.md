> October 20–21, 2026 · The first clue to the wireless slowdown. [See the later results](../docs/results.md).

# Why I kept seeing the same wireless stick position

## What happened on October 21

**Receiver test** — I removed the native rate cap and used the receiver's existing fast buffer for the axes. After a cold reconnect I got about 3,979 fresh stick changes a second, a 0.2498 ms median gap, full travel and four independent extra buttons. Wireless XInput stayed around 4 kHz and settings reads worked. I left the controller on the gate-2 plus wired native build and the receiver in native HID with the corrected tester running. The [wireless report](wireless-final.md) has the combined checks. Sensor precision, battery life, long-term stability and Steam or game timing were still open questions.

**Wired test earlier that day** — I kept the gate-2 change and removed a separate wait in the controller's extended native USB code. In 22 full seconds of movement I got 3,999–4,001 fresh changes/sec, a 0.2491 ms median gap and more than 44,000 different codes per axis. I checked full stick and trigger travel, A/B and the four extras. Saved profiles and lighting matched byte for byte. Wired XInput stayed around 4 kHz. The receiver was still stock for [this run](wired-final.md).

**First controller test** — Stock 2.2.9 gave me about 100 wireless stick changes a second. The gate-2 build got me to 472–476 Hz with a median gap of 2 ms through the same receiver. The four extra button bits were still there and the profiles matched byte for byte. [First test results](gate2-session.md)

## Original notes from October 20, before the hardware runs

I started with controller 2.2.9 and receiver 1.3.5 from the installed GameSir Connect cache.

The receiver builds its extended HID report from a 13-byte state block. On the controller I found a counter that has to reach 10 before that block can update. A callback adds 2 each time. Its registered period is 2 and follows the chip vendor's millisecond timer pattern. That would give me one update every 10 ms, about 100 Hz. It fit the old recording, but I still needed a fresh baseline on this firmware.

I made an offline copy with the threshold set to 2. The vendor assembler confirmed the encoding. Only one application byte changed. If I had the timer right, I could get close to 500 Hz. I hadn't installed the file or measured any improvement at this point.

## Following the stick values

I found two places the receiver could get the stick values.

```mermaid
flowchart LR
    A[Fast wireless stick samples] --> B[16-bit state at receiver +0x50]
    B --> C[XInput report builder]
    D[13-byte controller state] -->|minimum counter gate 10| E[Optional wireless block]
    E --> F[Receiver state at +0x21C]
    F --> G[Extended SDL/HID report]
```

This diagram describes the statically identified paths. It does not establish the fast path's actual runtime activity in every HID mode.

1. The controller constructs a 13-byte state at its main context offset `+0xB88`. This includes buttons, triggers, and four 16-bit axes.
2. At runtime address `0x00108F0A`, it reads a counter at context `+0x132`. At `0x00108F0E`, it skips the changed-state check while that counter is less than 10.
3. Once eligible, a helper compares the 13 bytes with the previous snapshot and copies the new snapshot. If anything changed, or the counter reached 100, the controller sets the pending flag at context `+0x4B4` and clears the counter.
4. The wireless packer at `0x06063FF2` checks that flag and the remaining packet capacity. It clears the pending flag, sets flag `0x40` in the second flag byte, and copies the 13-byte block into the outgoing packet.
5. Receiver code at `0x060439F0` checks the corresponding flag and copies those 13 bytes to its context offset `+0x21C`.
6. The receiver's extended HID builder copies the axes from that block into report bytes 7-14. Its `43 A1 C8` header and big-endian 16-bit axes match the public [SDL GameSir driver](https://github.com/libsdl-org/SDL/blob/main/src/joystick/hidapi/SDL_hidapi_gamesir.c).

Approximate recovered logic, using descriptive names rather than original source symbols:

```c
/* Timer callback, registered with a nominal 2 ms period. */
legacy_state_elapsed += 2;

/* State producer: the 13-byte state is assembled before this gate. */
if (legacy_state_elapsed >= 10) {
    bool changed = compare_and_copy(state13, previous_state13, 13);
    if (changed || legacy_state_elapsed >= 100) {
        pending_state13 = true;
        legacy_state_elapsed = 0;
    }
}

/* Wireless packet packer: other subpackets share this space. */
if (remaining_packet_bytes >= 13 && pending_state13) {
    pending_state13 = false;
    flags2 |= 0x40;
    append(state13, 13);
}
```

The nominal timing identification is supported by the timer registration at `0x0604DAC6`, which passes callback `0x0011F9F6`, period `2`, and priority `1`. The callback increments this counter by 2 at `0x0011FFB8`. The same-chip public [JL703N timer header](https://gitlab.zh-jieli.com/JL-Studio/SoundBox/703N/JL703N_SoundBox_1.0.0/-/blob/SDK_1.0.0_patch_00.13/SDK/interface/system/timer.h) defines `usr_timer_add(..., u32 msec, u8 priority)` and `sys_hi_timer_add` as its priority-1 wrapper. The stripped GameSir binary has not supplied original function names; its wrapper and timer structures are consistent with that API.

## Why the XInput comparison matters

The receiver's XInput builder uses four 16-bit axes at context `+0x50`. Its RAM receive routine updates those from queued eight-byte stick samples. The extended HID builder instead reads the axis bytes from `+0x221` through `+0x228`, inside the separate 13-byte block.

That would explain how the receiver could send so many USB reports while only picking up about 100 fresh positions a second. It could build another report while the 13-byte block still held the last position. At this stage I was working from code, before taking new measurements.

## The offline patch experiment

| Item | Value |
| --- | --- |
| Original application SHA-256 | `fa554844a381e8f43a63aa79c8b86de412893c93c8309c533658c30c6633502d` |
| Instruction runtime address | `0x00108F0E` |
| Instruction application-file offset | `0xE4E7E` |
| Original instruction bytes | `81 F9 13 14` |
| Original instruction | `if (r1 < 10) goto +0x26` |
| Experimental instruction bytes | `81 F9 13 04` |
| Experimental instruction | `if (r1 < 2) goto +0x26` |
| Changed application byte | `0xE4E81`: `14` to `04` |
| Application size | 969,512 bytes, unchanged |
| Experimental application SHA-256 | `a246aa6db7027acb8eff7b1cfc6c1e1371dff1f5ab709a8b0ba7e1c0c06dfd72` |

The official compiler independently assembled both comparisons with the same branch displacement. Disassembling the patched analysis copy confirms that only the comparison value changed. The 100-unit idle-refresh gate and all other application bytes are preserved.

This experiment targets the nominal 10 ms gate only. **It does not establish 1,000 Hz or 8,000 Hz HID input.** The existing 2 ms counter update limits what this threshold-only approach could achieve. Reaching 1,000 Hz would require further work on timing or the fast state path; changing the global timer would affect many unrelated counters and is not the proposed experiment.

The wireless data shares a fixed amount of space in each packet. Sending the full state more often could leave less room for other data. On hardware I'd check fresh updates, dropped or bad packets, other modes, audio and gyro together, and battery use.

## What I checked on the PC

- The vendor's official Windows toolchain 2.5.3 was downloaded from its [documented download service](https://doc.zh-jieli.com/Tools/zh-cn/other_info/index.html). Its installer was unpacked into this workspace without running the installer or changing global PATH/registry settings. The extracted compiler and disassembler were used on local analysis files.
- Startup copy loops establish the application memory regions. Some copied “data” contains executable callbacks; including those routines exposed the incoming calls to the HID builder.
- The disassembly's relative-call interpretation was cross-checked against the SDK's ROM `memset` address. The instruction encoding experiment was checked using the vendor assembler and disassembler.
- All four stock firmware packages decode and rebuild byte for byte when no application edit is applied.
- Experimental controller package copies were generated for the Key and No_Key variants. Application CRC, application-area CRC, flash-payload CRC, encoded entry-table CRC, and container-header CRC were recomputed and checked. Each package differs from its stock counterpart in 26 bytes, including the same application-byte change in both flash payloads and the dependent integrity fields.
- Re-decoding each experimental package extracts the intended experimental application hash. Every non-flash payload remains byte-identical to stock. The installed original package hashes are unchanged.
- These checks cover the integrity mechanisms we identified. They do not establish authorization/signature acceptance by the updater or bootloader, successful recovery, or runtime correctness.

I kept those experimental copies in `work/gamesir_firmware_inspection/experiments/` with `.ufw.research` extensions. I hadn't tested them on hardware. The output folder was for the notes, evidence and recorder. Don't use those early files as updates.

## What I planned to record next

I put a read-only recorder in `gamesir-firmware-research/capture/`. It recognizes the extended GameSir report, reads the signed big-endian axes and counts USB arrivals separately from stick changes. I'd checked parsing and repeats with synthetic data but hadn't run it against the controller yet.

First I'd check the mode and report format. Then I'd record about 30 seconds of movement on stock firmware over each connection. That needs no update. Steam output needs a separate test because the recorder only sees physical HID.

I didn't know which firmware produced the August 100 Hz captures. I needed a new run to find out if this was the path my controller was actually using.

## Evidence files

- `gamesir-firmware-research/analysis/disassembly-evidence.txt`: relevant original instruction excerpts.
- `gamesir-firmware-research/analysis/assembler-encoding-verification.txt`: independent assembly of both comparisons.
- `gamesir-firmware-research/analysis/experimental-instruction-disassembly.txt`: patched instruction verification.
- `gamesir-firmware-research/analysis/gate-experiment-plan.json`: exact byte, hashes, intent, and limitations.
- `gamesir-firmware-research/analysis/repack-validation.json`: roundtrip and package verification results.
- `gamesir-firmware-research/analysis/controller-regions.json` and `receiver-regions.json`: startup-derived memory maps.
- `gamesir-firmware-research/analysis/xinput-fast-queue-evidence.txt`: follow-up queue reads, with call targets checked against the chip SDK's ROM symbols.
- `gamesir-firmware-research/analysis/polling-precision-calculations.json`: idealized timing and quantization calculations, not device measurements.

[The polling and precision follow-up](polling-and-precision.md) explains the XInput format and diminishing returns. [The resume checkpoint](../README.md) records the next stock-firmware tests.

No controller commands, mode changes, firmware updates, or Steam setting changes were performed during this offline research pass.
