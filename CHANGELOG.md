# Changelog

## Unreleased — build error fix (2026-11-28)

- The builder verifies the base image against its `.sha256` sidecar before
  starting, and reports an incomplete/truncated template with its actual and
  expected size instead of the vague "Disk image ends before the end of the GPT".
- Multi-frame zstd templates are read completely (`read_across_frames=True`).
- The free-space precheck now accounts for the template plus the compressed
  result (~6 GB) and reports both the requirement and the available space.
- Restored the complete base image over the incomplete 1 069 190 144-byte copy.
- Restyled the OS menu inside the base image to Arch Linux blue (`#1793d1`):
  removed the "Your game. Your world." slogan and replaced it with a clickable
  GitHub link plus a request to star the repository. Both themes now use Arch
  colours.
- Base image SHA-256: `4a41b5eee02defe9cb470aed1e140321a73dc8641ae5bc01cb1f96516c094252`.
- Rebuilt `Arctic-Image-Builder-Combined.exe` with the fix.

## v2.0-arch — Arch Edition (2026-11-27)

- Rebuilt `Arctic-Image-Builder-Combined.exe` from `src/arctic-builder.py`.
- Translated the whole builder UI to English: labels, presets, dialogs, status
  messages and error messages.
- New flat dark, Arch-inspired interface: near-black graphite surfaces, Arch
  blue (`#1793d1`) accents, monospace typography, angular logo mark, accent
  progress bar and an "ARCH EDITION" badge.
- Kept all v2 behavior: official Mojang version list, Fabric/Forge/NeoForge
  loaders from official sources, Vanilla support, OptiFine official-site link,
  clean/optimized presets, strict pack validation and offline profile injection.
- Published full source, build scripts, presets, tests and release checklist.

## v2.0

- Split the OS template (`Arctic-Builder-Base.img.zst`) from the Minecraft profile
-so the menu/theme/languages can be updated independently.
- Added ready-made clean and optimized Fabric presets.
- Fixed builds with non-default Minecraft/Fabric versions ("zstd compress error").
