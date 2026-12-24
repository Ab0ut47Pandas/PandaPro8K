# How often did the sticks actually change?

I ran these tests on Windows with one G7 Pro 8K PC Aimlabs and its matching receiver, set to 4,000 Hz. These are the earlier 2.2.9 and 1.3.5 tests. I moved the sticks by hand, so the sweeps, pauses and button presses vary a bit between runs. For the newer pair, see the [Studio results](../studio/README.md#what-we-verified).

## What I got before touching the receiver

On October 21 I recorded the stock 2.2.9 controller and 1.3.5 receiver. Windows got about 1,000 native HID reports a second. While I moved the sticks, only about 100 of those had a new position. The median gap between changes was about 10 ms.

I lowered a counter on the controller from 10 to 2. The first run after the flash gave me about 472–476 updates a second with a median gap of 2 ms. I got 492.9 a second when I ran it again just before patching the receiver. Those were two different passes by hand.

I checked the saved profile and lighting data before and after the controller updates. Every byte matched. I didn't back up every calibration or NVM region.

## Wired native HID

Before I removed the wait in the native report code, I counted about 1,000 changes in each of 22 full seconds of movement. The median gap between changes was 0.9995 ms.

After the controller native-rate patch:

| Measurement | Result |
| --- | ---: |
| Moving one-second bins | 22 |
| Fresh changes in those bins | 3,999–4,001/sec |
| Mean across those bins | 3,999.8/sec |
| Median fresh interval | 0.2491 ms |
| p95 fresh interval | 0.3268 ms |
| Observed codes LX / LY / RX / RY | 44,284 / 45,430 / 46,057 / 45,140 |
| Axis endpoints | All four -32768 to 32767 |
| Trigger endpoints | Both 0–255 |
| Independent extras | L4, R4, L5, R5 captured |

Over the full 45 seconds I got 175,323 packets, averaging 3,890.6 arrivals/sec. The span from the first stick change to the last includes a pause, which brings the average down to 3,370.9 changes/sec. I've included the per-second counts so you can see where I was moving.

Normal wired XInput after the controller update measured about 3,991.5 changing states/sec with a 0.2483-ms median interval. Full stick/trigger travel and A/B were captured.

## Wireless native HID

Just before updating the receiver I ran the patched controller with the stock receiver. I got 999.3 reports/sec and 492.9 fresh stick changes/sec. The median gap between changes was 1.9996 ms.

On the first run after the receiver update, I got full travel on the sticks and triggers, A/B and all four extras. Across 12 active seconds I averaged 3,892.8 changes/sec with a median gap of 0.2498 ms. Holding directions and pausing brought the overall average down.

Then I turned off the controller, unplugged the receiver and plugged it back in normally. Here's what I got when I turned the controller back on in native HID.

| Measurement after cold reconnection | Result |
| --- | ---: |
| Fresh changes during the moving span | 3,978.5/sec |
| Median fresh interval | 0.2498 ms |
| p95 fresh interval | 0.2961 ms |
| Active one-second bins | 12 |
| Fresh changes in those bins | 3,820–4,000/sec |
| Mean across those bins | 3,966.7/sec |
| Observed codes LX / LY / RX / RY | 30,444 / 32,060 / 32,240 / 31,056 |
| Axis endpoints | All four -32768 to 32767 |
| A and the four extras | Captured again |

The 25-second recording includes the time I left the sticks alone to test buttons. I counted 95,858 reports, or 3,824.7 arrivals/sec. USB showed **full speed** before the receiver patch and **high speed** on both checks afterward, including the one after reconnecting.

The endpoint descriptor's `bInterval = 1` means 0.125 ms at high speed and 1 ms at full speed. Both native device descriptors still say `bcdUSB = 0x0111`, so that field alone was not used to infer speed. The hub's live connection information supplied the negotiated speed.

## Wireless XInput and GameSir Connect reads

After the receiver update, wireless XInput had 20 active one-second bins averaging 3,962.4 changing stick states/sec. The median fresh interval was 0.2499 ms. The capture reached full stick and trigger ranges and recorded A/B. This is a post-update sanity check; we didn't record a fresh stock-receiver XInput A/B immediately beforehand.

In normal receiver XInput mode, the known `0F 09`, `0F 0B` and bounded `0F 04` reads still worked. They reported controller 2.2.9, receiver 1.3.5, active profile 1, report-rate code 4 / 4,000 Hz, and the existing resolution setting. We did not exercise all Connect GUI edits or recalibration after the receiver patch.

## How to check the numbers

I read the physical reports through a shared, overlapped, read-only Windows HID handle and decoded the axes directly. I count one change if any of the four axis values differ from the previous recognized report. Moving both sticks at once still counts as one change per report.

The analyzer keeps every one-second interval. It also gives you a separate average for seconds that hit at least 87.5% of the target. That helps leave out deliberate pauses. A high average can still hide uneven gaps, so I've included the moving span and the distribution of intervals too.

For XInput I picked the physical GameSir by its device ID to avoid counting the other Xbox controller. I counted changed states separately from API calls.

I stripped device paths, serials and USB topology from the public recordings. The input bytes and relative nanosecond timestamps are intact. To check the counts yourself, extract the captures ZIP from the research release and run the command below.

```powershell
py -3 tools/analyze_capture.py wireless-native-reconnect.json --expected-rate 4000
```

## What I still don't know

I saw tens of thousands of different output codes. That doesn't mean the sensor can distinguish that many physical positions. Filtering, calibration, scaling and noise can all change the numbers.

I haven't measured the sensor's sample rate, button-to-screen latency, battery life, long-term stability, interference tolerance or how often Steam sends updates to a game. Triggers and extra buttons still use the slower radio path. The 4 kHz result is for sticks.

One display bug caught me out. The tester drew positive Y downward even though it means up in the native report. I fixed the graph and left the decoder and firmware alone. The controls worked in game. These changes didn't fix browser Gamepad API detection.
