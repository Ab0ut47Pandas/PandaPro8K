# Installing the legacy Panda Pro 8K bridge

**Trying to install firmware?** [Go to the Studio guide](research/native-hid/studio/README.md). This page is for the [older virtual controller bridge](BRIDGE.md).

I used a GameSir G7 Pro 8K PC Aimlabs on Windows 11 x64. The bridge looks for `3537:10C5` over USB or `3537:10C6` on the 2.4 GHz receiver.

## 1. What you'll need

Install these first.

- [HidHide](https://github.com/nefarius/HidHide/releases). Restart Windows if it asks. Leave the device list alone and let Panda add its own entries.
- [.NET 10 Desktop Runtime for Windows x64](https://dotnet.microsoft.com/download/dotnet/10.0).
- [GameSir Connect](https://www.gamesir.hk/pages/gamesir-connect-software).
- [Steam](https://store.steampowered.com/about/).

Leave Secure Boot on. You don't need the Xbox Extended Feature Support Driver.

## 2. Set up the controller

1. Turn on the controller in its normal XInput/GameSir Connect mode. Do not use Logo+A mode with the bridge.
2. Open GameSir Connect and choose the hardware report rate you want.
3. In the active GameSir profile, leave L4, R4, M1, and M2 completely unassigned.
4. Save or apply the profile.

Why leave those blank? The bridge reads each button separately from GameSir's enhanced HID report. If you assign one in Connect, it can turn into a copy of a standard button.

## 3. Install the release

1. Download [PandaPro8K-v0.4.3-win-x64.zip](https://github.com/Ab0ut47Pandas/PandaPro8K/releases/download/v0.4.3/PandaPro8K-v0.4.3-win-x64.zip).
2. Open the ZIP's Properties. If Windows shows an **Unblock** checkbox, select it and choose **Apply**.
3. Extract the complete ZIP. Do not run files from inside the archive.
4. In the extracted folder, right-click `Install.ps1` and choose **Run with PowerShell**.
5. Wait for the confirmation that Panda Pro 8K was installed.

You'll get a **Panda Pro 8K** shortcut on your desktop. The files live in `%LOCALAPPDATA%\Programs\Panda Pro 8K` under your Windows account.

The executable is not commercially code-signed, so Windows may display a SmartScreen warning. The complete source and release build scripts are available in this repository.

## 4. First launch

1. Close any running game.
2. Make sure the GameSir controller is on.
3. Double-click the **Panda Pro 8K** desktop shortcut.
4. If Steam is open, choose **Yes** when the launcher asks to restart it.
5. Approve the Windows UAC prompt.
6. Leave the Panda Pro 8K window open while playing.

Use the shortcut every time. Running `PandaPro8K.exe` directly skips the Steam device filter and controller interval set by the launcher.

On the first run, Panda checks for the HIDMaestro virtual controller component and installs it if needed. You can leave Secure Boot on and Windows test mode off.

## 5. Make sure it works

Look for four connected entries on the Overview tab.

- Physical XInput
- Enhanced HID `0x12`
- Input isolation
- Virtual DualSense Edge

Move both sticks and triggers, then press the standard and extra buttons. The live controls should respond, including L4, R4, M1/L5, and M2/R5.

Press A, B, X and Y and compare the monitor to the letters on the pad. **Face: GameSir labels** fixes the A/B and X/Y swaps I saw. If your firmware or profile has already corrected them, use **Face: Raw XInput**.

Steam should see one virtual DualSense Edge. If it sees the physical GameSir as well, check how you started the bridge. Games using Steam Input will usually show Xbox prompts.

## 6. Output rate

Use the **Output** menu in Panda's header to select 250, 500, 1,000, 2,000, 4,000, 5,000, or 8,000 Hz, or uncapped diagnostic mode.

Panda changes rates right away. Steam keeps its old interval until you restart it. Before a timing test, close the game and use the Panda shortcut again to match `controller_rate`.

Treat anything above 1,000 Hz as experimental. **Virtual submits** counts the reports Panda sent to HIDMaestro. A game may see fewer updates. See [Steam Input rate notes](https://github.com/Ab0ut47Pandas/PandaPro8K/blob/main/STEAM_INPUT_RATE.md) and [rate testing](https://github.com/Ab0ut47Pandas/PandaPro8K/blob/main/RATE_TESTING.md).

## Everyday use

After the first installation:

1. Turn on the controller.
2. Double-click the Panda Pro 8K desktop shortcut.
3. Allow the Steam restart and UAC prompt.
4. Leave Panda running while playing.

Want Panda to start before Steam when you log in? **Start with Windows** creates an elevated task just for your account.

## Stopping the bridge

Click **Stop bridge** or close Panda. To use the physical pad again without the filter, restart Steam normally.

## Getting diagnostic information

Choose **Copy diagnostics** or **Open logs**. Check for private information and attach only the relevant log to your issue. For the other tools, see the [diagnostic tools guide](https://github.com/Ab0ut47Pandas/PandaPro8K/blob/main/tools/README.md).
