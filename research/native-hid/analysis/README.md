# Reading the assembly notes

Start with the `.s` file for the receiver's replacement block and the two rate probes. The short disassembly excerpts show just the regions I checked, with local paths removed.

I kept the original folder layout in `original/` so you can follow the offline work. The scripts expect locally generated firmware files, startup maps, vendor-objdump output and assembler probes. They don't touch hardware. For a portable way to reproduce the tested packages, see `../tools/patch_firmware.py`.

I used the JL703N / BR27 SDK's `pi32v2` toolchain with CPU `r3`. Here's the assembly command.

```text
clang -target pi32v2 -mcpu=r3 -c receiver-native-rate.s -o receiver-native-rate.o
llvm-objdump -d -mcpu=r3 -print-imm-hex receiver-native-rate.o
```

You'll need your own SDK and GameSir images to repeat the assembly work. The XOR patcher can reproduce the tested full-package hashes without that toolchain or the old workspace layout.

Why does `../evidence/receiver-candidate-validation.json` still say offline? I wrote it before flashing. It covers the native hat targets, reachable instructions, preserved registers and 1,625 axis vectors. For what happened on hardware, see `../evidence/final-validation.json` and the [results](../docs/results.md).
