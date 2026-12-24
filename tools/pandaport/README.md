# PandaPort

Automates the offline half of porting the PandaPro8K native HID fixes to
new GameSir G7 Pro 8K firmware releases. Python 3.10+, no dependencies.

## What it automates

- Parsing and CRC-validating stock _Key / _No_Key UFW packages
- Deriving each package's container parameter in memory (never printed,
  logged, or written to disk)
- Verifying _Key and _No_Key decode to identical applications
- Byte-identical unmodified round-trip as a control experiment
- Locating the four HID edit sites by exact context pattern, refusing
  missing or ambiguous matches
- Applying the edits, repacking both flash copies, recomputing CRCs
- Re-parsing candidates, checking changed-byte counts, non-flash
  entries, and exact reversal back to stock
- Writing UNTESTED candidate packages, XOR delta manifests in the
  existing schema-1 format, and a validation report

Verified: with the included edits file it reproduces the 2.4.2 / 1.4.2
candidates exactly (controller `26e68401…`, receiver `4056b0e6…`). Those
candidates were flashed and hardware-tested on one controller/receiver
pair on 2026-12-24: 4,271 changed stick reports/sec wired and about
3,900 wireless, with all four extra buttons, triggers, rumble, pairing
and the saved profile intact. The matching delta manifests are in
`manifests/`.

## Usage

```
python pandaport.py build --edits edits-2.4.2-1.4.2.json --out out \
  --controller-key GS_G7_Pro_CE_DV_V242_Key.ufw \
  --controller-nokey GS_G7_Pro_CE_DV_V242_No_Key.ufw \
  --receiver-key GS_G7_Pro_CE_DG_V142_Key.ufw \
  --receiver-nokey GS_G7_Pro_CE_DG_V142_No_Key.ufw
```

## When GameSir ships a new firmware

1. Copy the four new stock packages out of the Connect folder.
2. Run `locate` with the previous edits file against the new _Key
   packages. Exact pattern matches mean the edit sites survived;
   otherwise it scores candidate sites by context similarity for review.
3. Verify any proposed site in disassembly (this is the part that stays
   human/Codex work — instruction semantics, not packaging). Update the
   edits file: patterns, hashes, version, candidate names. Remove the
   pinned hashes first, then record the new ones from the first run.
4. Run `build`. Every gate must pass or it refuses and writes nothing
   usable.
5. Preflight-check the candidates with GameSir's updater (no write):
   stock _Key should return 0, stock _No_Key -3, candidate should
   return 0.
6. Flash manually, controller first, wired test before receiver, with
   stock copies and the previous patched pair as rollback.

## What it deliberately does not automate

- Flashing or talking to hardware
- Deciding that a fuzzy-located edit site is semantically correct
- Publishing anything

If GameSir changes the container format, config prefix, chip, or the
instruction patterns themselves, the tool refuses at the relevant gate
instead of producing a plausible-looking bad candidate. That refusal is
the signal to do manual research again, the way the original port was
done.
