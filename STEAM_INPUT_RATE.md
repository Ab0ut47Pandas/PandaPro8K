# Which rate are you measuring?

I got myself into trouble early on by using one number for three different things.

1. The physical controller's standard XInput state rate.
2. The rate at which Panda Pro 8K submits complete reports to the virtual DualSense Edge.
3. The rate at which Steam Input processes the virtual controller and produces its game-facing output.

I left the GameSir in its high-rate mode. Panda checks XInput continuously and keeps the newest state. The bridge defaults to 1,000 Hz for output. The other options are 250, 500, 2,000, 4,000, 5,000 and 8,000 Hz, plus uncapped. Paddles and motion still arrive over the slower enhanced HID stream, about 217–222 fresh reports a second.

In v0.4.0, the selected rate was a ceiling. If nothing changed, Panda waited. Since v0.4.1, a separate clock sends the latest complete state on each tick. Hold a stick still and you'll get lots of identical submissions. **Virtual submits** counts all of them.

## Why I stopped using Battlefield 6 for this test

- A 1,000 Hz virtual-output target remained stable during the original Battlefield test.
- A 5,000 Hz session produced intermittent phantom right-trigger behavior.
- A 4,000 Hz session reproduced the same symptom.
- During the failures, simultaneous traces showed the physical GameSir right trigger at zero, the virtual Edge analog R2 value at zero, and the virtual Edge digital R2 bit clear.
- The same native virtual Edge path was stable when Steam Input was bypassed, although the game then ignored Edge-specific inputs.
- The phantom firing was subsequently reproduced with Panda stopped, no virtual Edge present, and the physical GameSir connected directly to Steam in Logo+A mode.
- During the direct Logo+A reproduction, Battlefield was foreground while an independent SDL monitor reported both trigger axes at exactly zero, no buttons held, and no trigger or button transitions. A simultaneous raw-input trace contained no GameSir keyboard or mouse events.

The shots happened without Panda running, so the decoder, virtual reports and high submission rate weren't necessary to trigger the problem. Other players reported phantom firing, broken sprint and prompts flipping between keyboard and controller. EA said it forwarded the reports to the game team.

I couldn't tell where the problem started between Steam Input and Battlefield. I found no evidence for the claim that anti-cheat deliberately caused the shots.

References:

- [EA report: Steam Controller randomly shoots on its own](https://forums.ea.com/idea/battlefield-6-bug-reports-en/steam-controller-randomly-shoots-on-its-own-/13521083)
- [EA report: weapons shoot on their own and inputs get jumbled](https://forums.ea.com/idea/battlefield-6-bug-reports-en/weapons-shoot-on-their-owninputs-get-jumbled-when-playing-with-a-controller/13596478)
- [Steam report: controller stops working and gun fires on its own](https://steamcommunity.com/app/2807960/discussions/0/581677493394842103/)

## `controller_rate`

Steam's `controller_rate` uses microseconds. The commonly reported default of `2000` works out to 500 Hz while active. In my first high-rate runs I launched Steam normally and left that setting alone.

The next test is to match Steam's interval to the bridge output and change one thing at a time.

| Virtual output target | Steam argument to test |
|---:|---:|
| 1,000 Hz | `+controller_rate 1000` |
| 2,000 Hz | `+controller_rate 500` |
| 4,000 Hz | `+controller_rate 250` |
| 5,000 Hz | `+controller_rate 200` |
| 8,000 Hz | `+controller_rate 125` |

Save `+controller_rate 0` for last. It removes the interval limit, which makes the other runs harder to compare.

The Panda shortcut reads your saved rate and starts Steam with the corresponding `+controller_rate`. Changing the menu while you play updates Panda right away. Restart through the shortcut before you record a matched run so Steam catches up.

Check **Virtual submits** or copy the diagnostics to see what Panda managed. Please include the game, connection, firmware, GameSir hardware setting, Steam version and frame rate. Can you reproduce it in a second game?

ControllerMeta, Gamepadla-style tests and browser Gamepad API pages may see fewer updates. They can count changes after another layer has handled the input. Panda's counter sits earlier, where it hands reports to HIDMaestro.

I'm sticking with **1,000 Hz** as the default until I can compare matched rates in more games and on more PCs.
