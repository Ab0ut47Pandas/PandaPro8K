> October 21, 2026 · First controller change, stock receiver. [See the later results](../docs/results.md).

# From 100 to nearly 500 wireless stick changes a second

With just the controller change, I got 472–476 fresh stick updates a second over wireless, up from about 100. The median time between changes went from 10.0007 ms to 2.0000 ms. I could still see four independent bits for the extra buttons. This was a physical HID recording. I didn't measure Steam or game latency or get an 8 kHz HID result.

GameSir Connect's installed updater library reported success after about 33.5 seconds. The controller came back in normal wired XInput. The new timing was what I'd expect from the patch. I didn't read back the entire firmware.

I made one authorized attempt on the controller. I left the receiver and installed GameSir packages alone and didn't force an identity override or use a key fallback.

## Before the flash

I ran the 2.2.9 controller through the 1.3.5 receiver in native HID. In 90 seconds I got 89,527 recognizable 37-byte reports, about 994.7 per second. With the sticks moving I saw roughly 100 changes per second, with a median gap of 10.0007 ms. All four axes covered the signed 16-bit range. I saw 3,356–3,422 different values on each axis. Those counts depend on how I moved the sticks and can't tell me the sensor's useful resolution.

Evidence: `stock-receiver-baseline.summary.json`. The complete raw capture is in the workspace's `work/gamesir_firmware_inspection/preflight/` directory.

## The one-byte change

Application byte offset `0xE4E81`: `0x14` to `0x04`, changing the minimum changed-state gate from counter value 10 to 2. The identified callback increments by 2 on a nominal 2 ms period, suggesting an increase from about 100 toward 500 fresh states/second. Other scheduler and radio limits may prevent that result. This is not an 8 kHz HID experiment.

Candidate Key package SHA-256:
`faee94bd17317f9b26afb1d0d33c8bc2f7980ab50e9a23184bd4c124678f2cd8`

The application change was reproduced in both flash payloads and understood package integrity fields updated. All non-flash payloads were preserved. The vendor library accepted the candidate file and identified the expected model. That file check alone does not establish complete device acceptance or successful execution.

## Recovery and update

M/Mode + X + B did not enter recovery during this session. Home/Logo + Menu while reconnecting USB did. Windows showed a BR27 UBOOT1.00 device at I:, with USB parent `4C4A:3442`. A query using the hash-verified stock Key package returned `GS_G7_Pro_CE_DV`, version `2.29`, description `br27uboot1.00`, with success codes.

The flash helper independently checked the exact device/drive mapping, closed GameSir Connect, candidate and restore hashes, and vendor DLL hash. It then queried the model again, enabled the vendor's G7-specific dual-backup setting, and called `JL_upgradeDevice('I', false, true, null)` once. Return code was 0. Both banks may have been written; automatic rollback is not guaranteed.

Logs: `recovery-query.json`, `gate-2-flash.jsonl`, `gate-2-flash-process-result.json`.

The controller subsequently enumerated as wired `3537:10C5` and answered profile reads as firmware 2.2.9, which is expected because the patch does not change version metadata.

## Did my profiles survive?

I read all four normal profiles, Shift, lighting and the active profile selection before and after. All six payloads matched byte for byte. I kept the comparison in `profile-comparison.json` and the snapshots in `profile-backup-2026-10-21/` and `profile-gate-2-postflash-2026-10-21/`.

That backup doesn't cover the full flash, calibration, pairing data or all NVM. I didn't write any calibration data.

The stock restore package is `GS_G7_Pro_CE_DV_V229_Key-STOCK-RESTORE.ufw`, SHA-256:
`4d2982df76d92f0ef7564a98005c8b01c25e0c9d1f995becbe1afe72e55882c4`

## Native HID result

| Measurement | Stock 2.2.9 | Gate-2 experiment |
| --- | ---: | ---: |
| Receiver HID reports per second | 994.7 | 993.6 |
| Left stick changing states per second during movement span | 99.6 | 475.9 |
| Right stick changing states per second during movement span | 100.0 | 472.2 |
| Median changing-state interval | 10.0007 ms | 2.0000 ms |
| 95th-percentile changing-state interval | about 11.0 ms | about 4.0 ms |
| Most common repeated-state run | 10 reports | 2 reports |
| All four extra-button bits observed | Yes | Yes |
| All four axes reached -32768 and +32767 | Yes | Yes |

Each recording lasted 90 seconds, with manual movement occupying only part of the recording. State-change rates above use the span between changing samples, not the entire session including idle time. The median count in one-second bins with at least 50 changes rose from 100 to 477.

Post-flash axes produced 8,014–8,374 distinct observed codes each. This is not a calibrated bit-depth result or proof that sensor resolution increased; faster reporting and different manual sweeps expose more codes. The application change does not modify the axis encoding.

I saw no disconnects or malformed reports in the 90 seconds after the flash. That's a short run. See `gate-2-receiver-after-flash.summary.json` and `timing-comparison.json`.

## Wireless XInput sanity check

The controller switched back to wireless XInput as `3537:10C6`. XInputGetCapabilitiesEx identified that physical device in slot 1, distinct from another connected Xbox device in slot 0. A read-only 60-second capture sampled only the GameSir slot, without a sleep between API queries.

- Changing stick states: approximately 3,858 per second over the moving-state span, with 0.2501 ms median and 0.2743 ms 95th-percentile intervals.
- All four axes reached -32768 and +32767, with 46,408–48,866 observed distinct values per axis and one-unit minimum observed steps.
- Both triggers reached 0 and 255 and exposed intermediate values; A and B were observed separately.
- No XInput disconnection occurred during the capture.

The profile's previously verified configured rate was 4,000 Hz. These post-flash API observations are consistent with that high-rate path continuing to operate. There was no fresh stock XInput A/B recording in this session, so small performance differences cannot be determined. This is not a direct USB, sensor-resolution, or physical-latency measurement. Distinct output codes do not establish effective sensor bit depth.

Evidence: `gate-2-wireless-xinput.summary.json`; raw data is in `work/gamesir_firmware_inspection/preflight/gate-2-wireless-xinput.json`.

## Where I left it that day

I left the experimental controller build installed and the receiver on its original firmware. The installed GameSir files were untouched. I finished in wireless XInput with Connect closed and closed all the recording handles.

I kept the version label at 2.2.9. A regular firmware install would replace the change. I hadn't distributed that test file or established that it was safe to use on other controllers.

I tested HID and XInput separately. I hadn't yet managed to get XInput-rate sticks and the four extras into Steam together. I didn't measure long-term stability, battery life, simultaneous audio and gyro traffic, Steam's timing, per-game behavior or end-to-end latency.

[GameSir lists the recovery combos here](https://gamesir.com/support/manuals/gamesir-g7-pro-aimlabs-edition). I got into recovery and checked the model. I didn't try recovering from a failed boot.
