# PandaPort

I use PandaPort to check whether the native HID changes still fit a new G7 Pro 8K firmware release. It works on files offline. It never talks to a controller, flashes anything or publishes a build.

You'll need Python 3.10 or newer. There are no extra dependencies.

## What it checks

PandaPort checks the stock packages and their CRCs, compares the applications in the Key and No_Key variants, then makes sure it can round-trip each untouched file byte for byte. The package parameter stays in memory.

Each of the four edits needs exactly one matching location. After building both flash copies, the tool checks the changed byte counts and the untouched entries. It also checks that reversing the edits gets back to the original file exactly.

The output includes packages marked **UNTESTED**, schema-1 XOR manifests and a validation report. Passing these checks tells you the files came out as expected. It doesn't tell you how a controller will behave.

## What I tested

The included edits reproduce the 2.4.2 controller image (`26e68401…`) and 1.4.2 receiver image (`4056b0e6…`). The matching manifests are in `manifests/`.

On December 24, 2026, I tested those images on one pair. I saw 4,271 stick changes per second wired in one run and about 3,900 wireless. The four extra buttons, triggers, rumble and pairing worked. The saved profile stayed intact.

## Usage

```
python pandaport.py build --edits edits-2.4.2-1.4.2.json --out out \
  --controller-key GS_G7_Pro_CE_DV_V242_Key.ufw \
  --controller-nokey GS_G7_Pro_CE_DV_V242_No_Key.ufw \
  --receiver-key GS_G7_Pro_CE_DG_V142_Key.ufw \
  --receiver-nokey GS_G7_Pro_CE_DG_V142_No_Key.ufw
```

## When GameSir ships an update

1. Copy the four new stock packages out of the Connect folder. Keep the originals untouched.
2. Run `locate` on the new Key files with the previous edits file. It shows exact matches and suggests places to look if the surrounding bytes changed.
3. Check each suggestion against the disassembly. A close match can still be the wrong instruction. Review the patterns, hashes, version and filenames in the edits file. Keep the old file so you can compare the results.
4. Run `build` and read the validation report. If a check fails, stop and find out what changed. A different chip, file layout or instruction pattern can invalidate the old edits.
5. Run the updater's read-only preflight before considering a write. On the pair above, the stock Key and candidate returned `0`. The stock No_Key returned `-3`. Stop on an unexpected result.

Keep the originals and the previous patched pair handy for rollback. Any hardware test is a separate, manual decision. Test the controller over USB before touching the receiver.
