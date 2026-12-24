# Sources and attribution

I built this independently. GameSir didn't write or approve these changes.

I used the public [SDL GameSir HID driver](https://github.com/libsdl-org/SDL/blob/main/src/joystick/hidapi/SDL_hidapi_gamesir.c) to work out the report header, stick axes, button bits and activation request.

The UFW work draws on the public-domain format code in [xsyetopz/gamesir-fw](https://github.com/xsyetopz/gamesir-fw). The offline decoder credits it in the header. I didn't run a vendor updater from that project.

For chip details I referred to the [JL703N SDK](https://gitlab.zh-jieli.com/JL-Studio/SoundBox/703N/JL703N_SoundBox_1.0.0), its pi32v2 / BR27 toolchain and ROM symbols. Those references don't include GameSir's source code.

Studio 0.5 Ready ships with four original GameSir firmware packages, four patched Native HID images and an optional Queue3 receiver image. The repository includes patch manifests. It leaves out vendor compiler binaries, SDK archives, updater DLLs and complete disassemblies.

I checked the connection and recovery steps against [GameSir's manual](https://gamesir.com/support/manuals/gamesir-g7-pro-aimlabs-edition). The hardware notes cover what actually worked on my pair and how I checked the target.

PandaPro8K's own code and documentation use the repository's MIT license. It doesn't grant rights to GameSir's firmware, branding or tools. The XOR manifests contain the changes to apply to matching, hash-checked packages. They don't include full firmware images.
