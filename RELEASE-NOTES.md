# Arctic Image Builder v2.0 — Arch Edition

English UI, flat dark Arch-inspired design, same reliable profile injection.

## Download

| File | Purpose |
| --- | --- |
| `Arctic-Image-Builder-Combined.exe` | Builder (includes clean + optimized presets) |
| `Arctic-Builder-Base.img.zst` | OS template — **external link to be filled in before publishing** |
| `*.sha256` | Checksums |

> The base image is ~2.59 GiB and exceeds GitHub's 2 GiB per-asset limit.
> Replace this line with the external download link (or split-part link) before
> creating the release: **BASE_IMAGE_URL_TODO**

## Before you start

- Windows 10/11 x64, Rufus, UEFI boot with **Secure Boot disabled**.
- A 32 GB+ USB drive or external SSD. Writing the image erases the drive.
- Put the `.exe` and `Arctic-Builder-Base.img.zst` in the same folder.

## Getting started

1. Run `Arctic-Image-Builder-Combined.exe`.
2. Pick a preset (clean or optimized) or your own Minecraft pack.
3. Choose the Minecraft version and loader; keep the suggested output name.
4. Press **Build image**, then flash the generated `.img.zst` with Rufus 4.7+
   (GPT / UEFI non-CSM / DD mode) — full step-by-step:
   [Flashing with Rufus](README.md#flashing-with-rufus).
5. Boot in UEFI, choose language/theme/Wi-Fi in the Arctic menu, then launch
   Minecraft. Game files and Java download on first launch. Offline nick:
   `_Inchek_` — no Microsoft account needed.

Full documentation: [README](README.md).

## Notes

- OptiFine is not bundled; the button opens its official site.
- Mods from your pack are the only mods injected — nothing is added to a clean profile.
- Video guide: coming soon.

## Checksums

Verify with `Get-FileHash -Algorithm SHA256 <file>` in PowerShell and compare
with the `.sha256` files attached to this release.
