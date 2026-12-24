# Comparing bridge output rates

I used to build a separate executable for each rate. Now you can use the selector and repeat the same run. Write down the GameSir hardware setting, Panda's output target, Steam interval, game and connection type so someone else can repeat it.

Please leave Battlefield 6 out of this comparison. I got the same phantom firing with Panda closed, no virtual pad and neutral physical triggers. Players have seen it on other controllers too. It's a useful way to reproduce that issue, but a poor way to judge a bridge rate.

## Before each run

1. Close the game.
2. Set the GameSir hardware rate in GameSir Connect and leave all four extra controls unassigned.
3. Select the Panda output target.
4. Close Panda and restart it through the desktop shortcut. This restarts Steam with the matching `controller_rate` interval.
5. Open Panda's logs folder and note the new log filename.
6. Launch the game through Steam.

Keep one rate for the whole run. You can switch it live while troubleshooting, but Steam keeps the interval it started with.

## Rates to try

| Panda target | Steam interval | Insurgency: Sandstorm | Second unaffected Steam Input game | Reconnect test |
|---:|---:|---|---|---|
| 250 Hz | 4,000 µs | Open | Open | Open |
| 500 Hz | 2,000 µs | Open | Open | Open |
| 1,000 Hz | 1,000 µs | Open | Open | Open |
| 2,000 Hz | 500 µs | Open | Open | Open |
| 4,000 Hz | 250 µs | Open | Open | Open |
| 5,000 Hz | 200 µs | Open | Open | Open |
| 8,000 Hz | 125 µs | Output clock verified; game run open | Open | Open |
| Uncapped | 0 | Open | Open | Open |

## What to do at each rate

- Five minutes of normal movement and aiming.
- Repeated full and partial analog trigger pulls.
- Both trigger-stop positions.
- All four extra controls.
- One controller power cycle or cable reconnect while Steam remains open.
- At least one respawn or level transition so game-state changes are covered.

**Stop as soon as a trigger or button sticks.** Take your hands off the controller, Alt+Tab out and copy Panda's diagnostics. Save the latest log and note the time as closely as you can. That'll help me line up the issue with the five-second rate entries.

## Copy this into your report

```text
Controller firmware:
Connection: wired / 2.4 GHz
GameSir hardware rate:
Panda version:
Panda output target:
Observed virtual-submit rate while moving:
Steam version/channel:
Game and version:
Average game frame rate:
Panda CPU use:
Duration:
Reconnect performed: yes/no
Result: pass/fail
Failure time and symptom:
Log filename:
```

For a fair comparison, repeat the same movement. The stick and trigger counters depend on how much you move them.

Keep each reading with its source. Use the Panda log for **Virtual submits** and a raw USB capture for the physical endpoint. ControllerMeta and similar sites can count only changes that make it through Steam Input. Include those numbers separately.
