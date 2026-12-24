PANDA PRO 8K BRIDGE
===================

Full setup guide
https://github.com/Ab0ut47Pandas/PandaPro8K/blob/main/INSTALL.md

REQUIREMENTS

- Windows 11 x64
- HidHide
- .NET 10 Desktop Runtime (x64)
- Steam and GameSir Connect

FIRST INSTALL

1. Extract the complete release ZIP.
2. Right-click Install.ps1 and choose "Run with PowerShell".
3. Use the new Panda Pro 8K shortcut on the Desktop.

BEFORE YOU START

1. Use normal XInput/GameSir Connect mode on the G7 Pro 8K PC Aimlabs.
2. Select the hardware report rate you want in GameSir Connect.
3. Leave L4, R4, M1, and M2 unassigned in the active GameSir profile.
4. Close your game. You can leave Steam running. The launcher will ask
   before restarting Steam with the GameSir filter.

TO START

1. Double-click the Panda Pro 8K desktop shortcut.
2. If Steam is open, choose Yes when asked to restart it.
3. Approve the Windows UAC prompt.
4. Leave the Panda Pro 8K window open while playing.

Use Output to try a different rate. Anything over 1,000 Hz is experimental.
Panda changes right away. Restart from the shortcut so Steam picks up the
matching controller_rate interval too.

Press A, B, X and Y and watch the monitor. The "GameSir labels" option
fixes the A/B and X/Y swaps I saw on my pad. If your profile already
reports the right letters, pick Raw XInput in the Face menu.

Always use the desktop shortcut. Starting PandaPro8K.exe directly skips
the filter that keeps Steam from seeing two controllers.

TO STOP

Choose Stop bridge or close Panda. To use the GameSir on its own again,
restart Steam normally.

NOTES

- Secure Boot can remain enabled.
- HidHide isolates the physical GameSir and virtual DualSense Edge from games
  while keeping them available to the bridge and Steam. Other controller
  models are not hidden.
- Games using Steam Input normally receive Steam's Xbox output and keep Xbox
  prompts.
- The Xbox Extended Feature Support Driver is not required.
- If you turn the pad off and on, Panda should release held inputs, restart
  the enhanced reader, pick up XInput again and recreate the virtual Edge.
  You can leave Steam open.
- "Start with Windows" creates an elevated per-user logon task. Existing SDL
  ignore-list entries are preserved.
- Logs are written to the logs folder beside the executable.
- Check logs before sharing. USB captures and traces can contain serial
  numbers, device paths, private window titles and other devices' traffic.
- The selected output target is stored under the current user's local app data.
- The application executable is not commercially code-signed, so Windows may
  show a SmartScreen warning for a downloaded release.
