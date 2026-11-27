# Changelog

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
