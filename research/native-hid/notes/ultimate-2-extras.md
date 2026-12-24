> October 20, 2026 · Stock 8BitDo test. [See the later results](../docs/results.md).

# Could I see PL, PR, L4 and R4 in XInput?

I used the Ultimate 2 Wireless with its included 2.4 GHz receiver in XInput mode (USB VID 2DC8, PID 310B).

I pressed PL, PR, L4 and R4 one at a time, several times each. Then I pressed A and B so I'd know the recorder was picking up buttons. The read-only recording lasted 41.91 seconds.

## What showed up

- XInput picked up A and B going down and coming back up. No other buttons or axes changed.
- Windows Raw Input saw 6,184 gamepad reports. Every one matched one of three states — idle, A or B. No other button bits changed.
- I got nothing from the receiver's keyboard, mouse or consumer-control interfaces.
- The vendor HID interface was quiet when I listened without sending it anything.
- The probe finished without errors. I stopped all the readers afterward.

## What that meant for a remapper

In this setup I couldn't see PL, PR, L4 or R4 separately through XInput or the HID paths I checked. I had the finer XInput sticks but no extra button presses for a simple remapper to pass along.

The vendor interface might answer a direct request, or the buttons might be available over another connection or with a firmware change. I didn't test those possibilities here.

DInput gave me 8 bits per stick axis in the earlier capture. In XInput I saw thousands of positions. Scaling the DInput values up or correcting circularity wouldn't bring back the missing positions.

I left the controller settings, firmware and drivers alone. The raw recording is `work/xinput_extra_inputs_ready2.json`.
