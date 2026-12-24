# The older Panda Pro 8K bridge for Windows

Here for the firmware? [Start with Studio Ready](README.md). This page covers the older virtual controller setup.

Before I changed the firmware, I tried getting the best of both controller modes in software. XInput gave me fast sticks and triggers, but I still wanted Steam to see the two rear paddles, two top buttons and gyro.

The bridge leaves the GameSir G7 Pro 8K PC Aimlabs in normal XInput mode. It reads the extras from GameSir's enhanced HID report, combines them with XInput and gives Steam a virtual DualSense Edge.

This is an independent community project. It is not affiliated with or supported by GameSir, Valve, Sony, Nefarius, or the HIDMaestro project.

## What worked on my PC

I used this on my own controller. It's still an early test build.

- Normal controls come from XInput.
- L4, R4, M1/L5, M2/R5, gyro, and accelerometer data come from enhanced report `0x12`.
- The virtual controller is a DualSense Edge created through HIDMaestro.
- HidHide keeps the physical GameSir and virtual Edge away from games while Steam remains allowlisted.
- Steam Input can then expose its normal Xbox output to games, so games generally retain Xbox button prompts.
- The bridge reads XInput as fast as the controller supplies it. You can change virtual output while playing and Panda remembers the setting. Choose 250, 500, 1,000, 2,000, 4,000, 5,000 or 8,000 Hz, or leave it uncapped.
- Since v0.4.1, a separate clock sends the latest complete state even if it hasn't changed. **Virtual submits** and the logs tell you how often it went out.
- If you lose the connection, Panda tries to bring back the virtual controller and enhanced reader without restarting Steam.
- The **GameSir labels** option corrects the A/B and X/Y swaps I saw in XInput. If your profile already reports them correctly, pick **Raw XInput**.

### Why I stopped testing with Battlefield 6

I first saw phantom firing at 4,000 and 5,000 Hz. Then I got it again with Panda closed, no virtual pad and the physical controller connected straight to Steam in Logo+A mode. Both triggers stayed at zero in a separate SDL trace. There were no button transitions either.

[Players using several other controllers reported it too](https://forums.ea.com/idea/battlefield-6-bug-reports-en/steam-controller-randomly-shoots-on-its-own-/13521083). EA said it passed those reports along to the game team. I still don't know what caused it, but it can happen without the bridge.

### Picking a rate

I'd start at **1,000 Hz**. I still need to repeat the faster tests on other PCs and in games where I haven't seen the trigger issue.

A browser test might count only changes that made it through Steam Input. Panda counts every submission, even when two in a row carry the same position. Both counters can be right.

At 8,000 Hz, polling XInput and running the output clock took about one logical core on my PC. If you're comparing rates, jot down CPU use too.

## Requirements

- Windows 11 x64
- GameSir G7 Pro 8K PC/Aimlabs model
- Steam
- [HidHide](https://github.com/nefarius/HidHide/releases)
- [.NET 10 Desktop Runtime, x64](https://dotnet.microsoft.com/download/dotnet/10.0)
- GameSir Connect for controller firmware, polling-rate, and profile configuration

You can leave Secure Boot on. You don't need the old Xbox Extended Feature Support driver.

## Installing a release

[INSTALL.md](INSTALL.md) walks through the first launch, SmartScreen, how to check the controls and what to do the next time you play.

If you've set it up before, here's the short version.

1. Install HidHide and the .NET 10 Desktop Runtime, restarting Windows if requested.
2. In GameSir Connect, select normal XInput mode and the preferred hardware report rate.
3. Leave L4, R4, M1, and M2 unassigned in the active GameSir profile.
4. Download and fully extract the [bridge v0.4.3 ZIP](https://github.com/Ab0ut47Pandas/PandaPro8K/releases/download/v0.4.3/PandaPro8K-v0.4.3-win-x64.zip).
5. Right-click `Install.ps1`, choose **Run with PowerShell**, and use the new **Panda Pro 8K** desktop shortcut.
6. Allow the launcher to restart Steam, approve UAC, and leave Panda open while playing.

Change **Output** in the header to try another rate right away. Before recording a result, restart Panda from the desktop shortcut so Steam picks up the matching `controller_rate` interval.

Close your game first. If Steam is running, the launcher asks before restarting it so the device filter takes effect from the start.

The app is unsigned, so you might see SmartScreen. You can inspect the source and build it yourself using the commands below.

## What the bridge does

```text
GameSir XInput ----------- standard buttons, sticks, triggers ---+
                                                                 |
GameSir HID report 0x12 -- four extras, gyro, accelerometer ------+--> Panda Pro 8K
                                                                        |
                                                                        v
                                                               virtual DualSense Edge
                                                                        |
                                                                  Steam Input
                                                                        |
                                                                 virtual Xbox pad
                                                                        |
                                                                       game
```

HidHide lets Panda, GameSir Connect and Steam see the hidden devices. Games see the controller Steam gives them. On a normal exit Panda removes only the entries it added.

## Device and report mapping

The current build recognizes GameSir VID `3537` with PID `10C5` (wired) or `10C6` (2.4 GHz dongle) in XInput mode.

The bridge sends the nonpersistent `0F F2` heartbeat to the vendor collection. Here’s how it maps the four extras in the 64-byte `0x12` report.

| Enhanced field | Physical control | Virtual Edge control |
|---|---|---|
| Byte 60, bit `0x08` | Rear-left paddle | Left paddle |
| Byte 60, bit `0x10` | Rear-right paddle | Right paddle |
| Byte 63, bit `0x01` | Top-left extra | Left secondary paddle/Fn input |
| Byte 63, bit `0x02` | Top-right extra | Right secondary paddle/Fn input |

For the byte layout and the tests behind it, see [PROTOCOL.md](PROTOCOL.md) and [TEST_RESULTS.md](TEST_RESULTS.md). If you're comparing rates, follow [RATE_TESTING.md](RATE_TESTING.md).

## Building

Clone the repository with its HIDMaestro submodule, then run the build script.

```powershell
git clone --recurse-submodules https://github.com/Ab0ut47Pandas/PandaPro8K.git
cd PandaPro8K
.\scripts\build-release.ps1
```

I built this with Visual Studio 2022 Build Tools (C++), Windows 11 SDK/WDK `10.0.26100` and the .NET 10 SDK. Look in `artifacts` for the output.

I used a small fork of HIDMaestro. Its extra `SubmitRawReport` overload lets you pick a report ID when the descriptor has more than one input report.

## Repository layout

- `src/hidmaestro/PandaControlPanel` — current Windows control panel and bridge
- `src/bridge/panda_enhanced_stream.cpp` — enhanced GameSir HID reader
- `src/hidmaestro/PandaEdge` and `PandaHidMaestro` — earlier command-line prototypes
- `tools` — capture and timing utilities used during diagnosis
- `src/driver` — old KMDF prototype I kept for reference. The current bridge doesn't install it
- `PROTOCOL.md`, `TEST_RESULTS.md`, `RESEARCH_LOG.md` — hardware findings and the test chronology

[The tools guide](tools/README.md) explains which diagnostic to run. The separate tools ZIP includes the compiled .NET and native utilities, Python scripts and USBPcap helpers.

[CAPTURES.md](CAPTURES.md) lists the sanitized JSON sessions you can download. I left out raw PCAPs and logs because they can expose serial numbers, device paths, active window titles, USB topology and traffic from other devices. The public tools redact identifiers by default. Please check anything you share.

## Supporting another controller

Choosing another XInput slot won't teach Panda how to read a different pad. The bridge expects GameSir `3537:10C5` or `3537:10C6` and enhanced report `0x12`.

For a new pad I'll need its device ID, startup sequence, report layout, button mapping and reconnect tests. XInput alone doesn't give me separate paddles or gyro. [Request support here](https://github.com/Ab0ut47Pandas/PandaPro8K/issues/new?template=controller-support.yml) and check any attachments for private information.

## Known limitations

- I've tested one G7 Pro 8K PC Aimlabs in depth.
- GameSir may change report behavior in future firmware.
- Motion scale, polarity, and exact accelerometer axis order still need controlled calibration.
- The virtual controller is a DualSense Edge because Steam already understands its extra inputs. Native games that bypass Steam Input may show PlayStation prompts or ignore Edge-only controls.
- Steam's `controller_rate` setting and virtual rates above 1,000 Hz still need controlled testing across several unaffected games and systems. Battlefield 6 is excluded from pass/fail rate testing. See [STEAM_INPUT_RATE.md](STEAM_INPUT_RATE.md).
- There is no signed MSI/MSIX installer yet.

## Credits

- [HIDMaestro](https://github.com/hifihedgehog/HIDMaestro) provides the virtual HID layer.
- [HidHide](https://github.com/nefarius/HidHide) provides device isolation.
- [gamesir-linux-tools](https://github.com/broroeror/gamesir-linux-tools) provided useful configuration-protocol references.
- The unused KMDF prototype began from Microsoft's [virtual HID miniport sample](https://github.com/microsoft/Windows-driver-samples/tree/main/hid/vhidmini2).

## License

Panda Pro 8K is released under the MIT License. The experimental Microsoft-derived driver files under `src/driver` remain covered by the Microsoft Public License. Dependencies and copied sample material keep their own notices. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
