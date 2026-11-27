# Arctic Image Builder — Arch Edition

<p align="center">
  <img src="assets/arch-mark.svg" alt="Arch-inspired Arctic mark" width="96">
</p>

A small Windows tool that turns a Minecraft profile into a bootable disk image for
Rufus. The operating system, graphical menu, theme and languages live in the
`Arctic-Builder-Base.img.zst` template; the executable only injects the chosen
Minecraft profile into the EFI partition. That means menu/OS updates reach every
build without rebuilding the image from scratch.

This release is the **Arch Edition**: the builder UI is now English and uses a
flat dark theme with Arch Linux blue accents.

![Arch Edition interface](docs/ui-preview.png)

([Text description of the UI](docs/ui-preview.md))

## Features

- One combined `.exe` with two ready-made presets:
  - **Clean Minecraft 26.3 Fabric (no mods)** — no mod JARs, nothing injected;
  - **Arctic FPS 26.3 Fabric (optimized)** — the tested performance mod set.
- Or bring your own ZIP/folder with `instance.json`, mods, configs and resource packs.
- Minecraft version list from Mojang's official manifest.
- Loader list from official sources: **Vanilla, Fabric, Forge, NeoForge**.
  OptiFine is opened on the official site only; it is not bundled (author's license).
- Offline-only account: the game starts as `_Inchek_`, no Microsoft login.
- Output is a Rufus-writable `.img.zst` (GPT + EFI).

## Requirements

- Windows 10/11 x64.
- `Arctic-Image-Builder-Combined.exe` and `Arctic-Builder-Base.img.zst` **in the same folder**.
- A USB stick or external SSD of **32 GB or more** and [Rufus](https://rufus.ie/).
- UEFI boot with **Secure Boot disabled** (the bootloader is not signed).
- Internet access on first boot: Arctic downloads Minecraft files and Java.
- Recommended machine: ThinkPad with Core i7-1255U / Iris Xe / AX211 (other hardware
  is not guaranteed).

## Quick start

1. Download both files from the [latest release](../../releases/latest):
   - `Arctic-Image-Builder-Combined.exe` — the builder;
   - `Arctic-Builder-Base.img.zst` — the OS template (see the note below).
   Verify them with the `.sha256` sidecars:
   ```powershell
   Get-FileHash -Algorithm SHA256 .\Arctic-Image-Builder-Combined.exe
   ```
2. Put both files in one folder and run the `.exe`.
3. In the builder:
   - pick a preset or your own pack/folder;
   - choose the Minecraft version and the loader/loader version (lists load from
     official servers on startup);
   - keep the suggested output name and press **Build image**.
4. Open the resulting `Arctic-Minecraft-USB.img.zst` in **Rufus**, select your
   external drive and start. **This erases everything on the selected drive.**
5. Boot the drive in UEFI mode (F12 boot menu). In the Arctic menu:
   - choose English/Russian and the red-black/blue theme;
   - pick a Wi-Fi network from the detected list;
   - press **Launch Minecraft**. First launch downloads game files and Java.
   The offline nickname is `_Inchek_`; no Microsoft account is used.

## About the base image

`Arctic-Builder-Base.img.zst` is about 2.59 GiB. GitHub limits a single release
asset to under 2 GiB, so it cannot be attached to the release directly. The
[release notes](../../releases/latest) link to an external copy (or to split
parts). Keep the file next to the `.exe` — the builder also looks in its parent
folder and in `~/Downloads/Arctic-Image-Builder`.

## Custom packs

A pack may be a folder or a ZIP. Recognized entries: `mods/`, `config/`,
`resourcepacks/`, `shaderpacks/`, `options.txt` and `instance.json`. Paths are
validated against traversal, symlinks and duplicate entries. Only files from the
selected pack are copied — the builder never silently adds Sodium or other mods
to a clean profile. If `instance.json` is present, its version/loader are used
unless you override them in the UI. Unpacked content must stay below 2 GiB.

Example `instance.json`:

```json
{
  "name": "My profile",
  "version": "26.3",
  "loader": { "type": "fabric", "version": "0.20.1" }
}
```

## Updating an installed system

Menu, language, theme, FPS and Modrinth updates for an already installed Arctic
OS are shipped as `Arctic-Menu-Update-RedBlack.zip`. Boot from CachyOS Live,
mount the SSD root at `/mnt`, unpack the update and run:

```bash
sudo bash cachyos/update-graphical-menu.sh /mnt
```

## Build from source

```powershell
python -m pip install -r requirements.txt
.\scripts\build-builder.ps1 -Bundle "$env:USERPROFILE\Downloads\Arctic-Image-Builder"
```

The script installs `pyfatfs` into `build\deps`, runs PyInstaller and writes the
new executable plus its `.sha256` into the bundle folder. The presets are
embedded into the executable via `--add-data`. To rebuild the base image itself,
see `cachyos/build-image.sh` in the OS project (not part of this repository).

Offline unit checks:

```powershell
python -m unittest discover -s tests -v
```

## Repository layout

| Path | Purpose |
| --- | --- |
| `src/arctic-builder.py` | Full builder source (English, Arch-inspired UI) |
| `scripts/build-builder.ps1` | Reproducible PyInstaller build |
| `scripts/checksums.ps1` | SHA-256 sidecars for release assets |
| `presets/` | Clean and optimized Minecraft profiles |
| `tests/` | Offline profile-packaging checks |
| `assets/` | Arch-inspired mark (SVG) |
| `docs/RELEASE.md` | Release checklist, including the >2 GiB base image |
| `CHANGELOG.md` | Release history |

## Video guide

A screen-recording walkthrough is planned. Until it is published, follow
[Quick start](#quick-start) above.

## License and third-party content

The builder source is MIT-licensed (see [LICENSE](LICENSE)). Minecraft, Fabric,
Forge, NeoForge, CachyOS/Arch Linux and the mods in the optimized preset belong
to their respective owners and keep their own licenses. OptiFine is not
redistributed. The offline nickname `_Inchek_` is used only for local play.

If this tool helped you, please star the repository — it helps others find it.
