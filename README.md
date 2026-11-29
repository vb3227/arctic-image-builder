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

The current IWB Launcher menu running in Arctic OS (QEMU capture):

![IWB Launcher menu in Arctic OS](docs/os-menu-new.png)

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
- `Arctic-Image-Builder-Combined.exe`, the assembled Base, and its SHA-256 file.
- A USB stick or external SSD of **32 GB or more** and [Rufus](https://rufus.ie/).
- UEFI boot with **Secure Boot disabled** (the bootloader is not signed).
- Internet access on first boot: Arctic downloads Minecraft files and Java.
- Recommended machine: ThinkPad with Core i7-1255U / Iris Xe / AX211 (other hardware
  is not guaranteed).

## Quick start

1. From the [latest release](../../releases/latest), download the Windows EXE,
   both SHA-256 files and every listed Base part. Assemble and verify the
   template as described in [About the base image](#about-the-base-image).
2. Run the `.exe` and select the assembled fixed Base in **Base template**.
3. In the builder:
   - pick a preset or your own pack/folder;
   - choose the Minecraft version and the loader/loader version (lists load from
     official servers on startup);
   - keep the suggested output name and press **Build image**.
4. Flash the generated `Arctic-Minecraft-USB.img.zst` with Rufus — see
   [Flashing with Rufus](#flashing-with-rufus) below.
5. Boot the drive in UEFI mode (F12 boot menu). In the Arctic menu:
   - the Arch theme and English are selected on first boot. You can change
     the language to Russian or switch to the Slate theme;
   - pick a Wi-Fi network from the detected list;
   - press **Launch Minecraft**. First launch downloads game files and Java.
   The offline nickname is `_Inchek_`; no Microsoft account is used.

## Flashing with Rufus

The output `.img.zst` is a compressed **raw disk image** (GPT + EFI), not an ISO.
Rufus **4.7 or newer** can decompress `.img.zst` on the fly and write it directly —
no manual unpacking to a 16 GB `.img` is needed.

1. Download the portable `rufus.exe` from [rufus.ie](https://rufus.ie/) (4.7+).
   No installation is required.
2. Connect the target USB stick / external SSD (**32 GB+**). Copy any important
   files off it first — **everything on it will be erased**.
3. Start Rufus. In **Device**, select that drive. Verify it by capacity and
   model name. If an external SSD is not listed, use the device dropdown /
   advanced option to include USB hard drives, or try another USB port (avoid a
   hub).
4. Under **Boot selection**, click **SELECT** and choose the generated
   `Arctic-Minecraft-USB.img.zst`. Rufus recognizes it as a compressed bootable
   disk image.
5. Confirm the settings Rufus fills in:
   - **Partition scheme:** `GPT`
   - **Target system:** `UEFI (non-CSM)` — do **not** choose MBR/BIOS;
   - **File system:** FAT32 (or "Large FAT32") — leave the defaults;
   - optionally set **Volume label** to `ARCTIC`.
6. If Rufus asks for a write mode, choose **DD Image mode** (a byte-for-byte
   disk image). For compressed images Rufus normally selects this automatically.
7. Click **START**, read the warning, and confirm with **OK**. The drive is
   wiped immediately.
8. Wait for the progress bar to finish and the status to show **READY**
   (this can take a while — it is decompressing and writing ~16 GB). Do not
   unplug the drive or suspend the PC during the write.
9. Close Rufus and safely eject the drive.

**First boot**

- Disable **Secure Boot** in firmware (the bootloader is not signed).
- Plug the drive in, power on and open the boot menu (**F12**, sometimes Esc/F11).
- Choose the entry that starts with **`UEFI:`** and has the drive's name.
- If the PC boots straight into Windows, change the boot order in firmware or
  use the one-time boot menu again.

**Troubleshooting**

| Symptom | Check |
| --- | --- |
| Drive not shown in Rufus | Enable listing of USB hard drives, try a different port, avoid hubs |
| "Write error" / decompression failure | Re-download the builder output, verify its `.sha256`, try another port |
| No boot entry | Secure Boot must be off; pick the `UEFI:` entry, not the legacy one |
| Stops at firmware logo | Use USB 2.0 port; re-flash; check that the image finished with READY |
| Drive much larger than the image | Backup GPT may be stale; from CachyOS Live run `sudo sgdisk -e /dev/sdX` (replace `sdX` carefully) |

## Which component is which

- **Arctic Launcher** (Rust) is the actual game launcher: it installs Minecraft
  and Java, manages profiles and performs the offline login. It ships inside
  the base image and is not part of this repository.
- `arctic-menu-ui` is the graphical front-end shown at boot (language, theme,
  Wi-Fi list, FPS options, Modrinth catalog). It is a Python/Tkinter wrapper
  that calls Arctic Launcher.
- **Rustcraft** is a separate Rust Minecraft client that can be launched
  instead of Java Minecraft when its binary is present in the profile.

The builder in this repository (`arctic-builder.py`) is also Python/Tkinter and
only injects Minecraft profiles into the base image.

## About the base image

For the current IWB menu, download the **three** `Arctic-Builder-Base-IWB.img.zst.part01` through `.part03` files and the matching SHA-256 from [release v2.2-iwb](https://github.com/vb3227/arctic-image-builder/releases/tag/v2.2-iwb). Keep all three parts in one folder before assembling them. The eight `-fixed` parts belong to the older v2.0 release.

From the download folder in PowerShell:

```powershell
cmd /c copy /-y /b Arctic-Builder-Base-IWB.img.zst.part01+Arctic-Builder-Base-IWB.img.zst.part02+Arctic-Builder-Base-IWB.img.zst.part03 Arctic-Builder-Base-IWB.img.zst
Get-FileHash -Algorithm SHA256 .\Arctic-Builder-Base-IWB.img.zst
Get-FileHash -Algorithm SHA256 .\Arctic-Image-Builder-Combined.exe
```

Compare the printed hashes with their matching `.sha256` files. Keep the
assembled Base and its checksum file together. Select `Arctic-Builder-Base-IWB.img.zst`
in the builder's **Base template** field.

The assembled Base expands to a 16 GiB GPT disk image. Allow space for the
downloaded parts, assembled Base, and the builder's reported free-space
requirement before building.

Для пересборки Base из исходников в Linux или WSL откройте корень репозитория и
укажите проверенный Base, а также новый путь для результата:

```bash
sudo bash scripts/patch-base-local.sh /path/to/current-base.img.zst . /path/to/new-base.img.zst
```

Скрипт использует каталог `TMPDIR` (по умолчанию `/tmp`) для распакованного
образа и создаёт рядом с результатом файл `.sha256`. Выходной каталог должен
существовать и поддерживать жёсткие ссылки.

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

The current menu is in the [Arctic OS sources](os/). Back up an installed
system before writing a replacement image.

## Build from source

### Build the Windows EXE

```powershell
python -m pip install -r requirements.txt
.\scripts\build-builder.ps1 -Bundle "$env:USERPROFILE\Downloads\Arctic-Image-Builder"
```

The script installs `pyfatfs` into `build\deps`, runs PyInstaller and writes the
new executable plus its `.sha256` into the bundle folder. The presets are
embedded into the executable via `--add-data`. The build script expects the
assembled Base at `Arctic-Builder-Base.img.zst` in the bundle folder. Use that
filename for the fixed Base in the build bundle.

Offline unit checks:

```powershell
python -m unittest discover -s tests -v
```

### Build the Base image

The [Arctic OS sources and build script](os/) include the boot menu, a clean
profile, and the scripts that install the system into a disk image. Build from
CachyOS x86-64 with root access and internet. Use a Linux filesystem that
supports sparse files, with enough space for the installed system, package
cache and compressed copy. From the repository root:

```bash
sudo pacman -S --needed arch-install-scripts curl jq util-linux dosfstools e2fsprogs zstd
sudo bash os/cachyos/build-image.sh "$PWD/Arctic-Builder-Base.img"
sha256sum -c Arctic-Builder-Base.img.sha256
zstd -T2 -6 Arctic-Builder-Base.img -o Arctic-Builder-Base.img.zst
zstd -t Arctic-Builder-Base.img.zst
sha256sum Arctic-Builder-Base.img.zst > Arctic-Builder-Base.img.zst.sha256
sha256sum -c Arctic-Builder-Base.img.zst.sha256
```

Use a new output path. Copy the compressed Base and its SHA-256 sidecar beside
the Windows builder. The package repositories roll forward, so a source
build has its own checksum. The Rust launcher is fetched from the
[pinned upstream release](https://github.com/brksfrb/arctic-launcher/releases/tag/v0.6.6)
and verified during the build.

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
