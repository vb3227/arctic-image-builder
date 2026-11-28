# Arctic Image Builder v2.0 — Arch Edition

English interface, flat dark Arch-inspired design, same reliable profile injection.

Repository and full documentation: https://github.com/vb3227/arctic-image-builder

## What is in this release

- `Arctic-Image-Builder-Combined.exe` — the builder. English UI, Arch blue
  accents, clean + optimized Fabric presets embedded, official version/loader
  lists, offline profile injection.
- `Arctic-Image-Builder-Combined.exe.sha256` — SHA-256 of the builder:
  `d0b104b2d0da643084814dbeee7bb0c6e165d2f8452c63811b4c49f006a3467d`
- `Arctic-Builder-Base.img.zst.sha256` — SHA-256 of the complete OS template.

## Builder and OS menu fix (2026-11-28)

The builder now checks the base image against its `.sha256` sidecar before
starting, so an incomplete download is reported immediately instead of failing
later with "Disk image ends before the end of the GPT". Multi-frame zstd
templates are read completely, and the free-space check now accounts for the
template plus the compressed result (about 6 GB).

The OS menu inside the base image was restyled in **Arch Linux blue** (`#1793d1`
on near-black graphite). The old "Your game. Your world." / "Твоя игра. Твой
мир." headline was removed; the menu now shows
`github.com/vb3227/arctic-image-builder` with a request to star the repository,
and the headline is clickable. The Arch theme and English are the defaults.

## Known issue in the split Base

The uploaded six-part Base passes its checksum, but Windows line endings in arctic-menu-ui can stop its graphical menu from starting. A corrected Base can be built from the [Arctic OS sources](https://github.com/vb3227/arctic-image-builder/tree/main/os) by following [Build the Base image](https://github.com/vb3227/arctic-image-builder#build-the-base-image).

## Base image — corrected 2026-11-28

The parts previously attached here were an incomplete copy of the base image
(1 069 190 144 bytes instead of 2 784 725 212). They have been replaced with the
complete, restyled file. If you downloaded the old 2-part set, download all six parts
again.

SHA-256: `e20ef6d921e8fac6045e7ed71fd0c7bd2b38537089623acc577c958e74de5b7c`
Size: 2 784 725 212 bytes. It decompresses to a complete 16 GiB disk image; the
injected `ARCTIC.ZIP` carries `minecraft/options.txt`, and the `ARCTIC-PACK-1`
marker and EFI layout are present. See the known menu issue above.

The image is split into six parts:

- `Arctic-Builder-Base.img.zst.part01` — 470 000 000 bytes
- `Arctic-Builder-Base.img.zst.part02` — 470 000 000 bytes
- `Arctic-Builder-Base.img.zst.part03` — 470 000 000 bytes
- `Arctic-Builder-Base.img.zst.part04` — 470 000 000 bytes
- `Arctic-Builder-Base.img.zst.part05` — 470 000 000 bytes
- `Arctic-Builder-Base.img.zst.part06` — 434 725 212 bytes

Rejoin them in Windows PowerShell (put all six parts in the same folder):

```powershell
cmd /c copy /b Arctic-Builder-Base.img.zst.part01+Arctic-Builder-Base.img.zst.part02+Arctic-Builder-Base.img.zst.part03+Arctic-Builder-Base.img.zst.part04+Arctic-Builder-Base.img.zst.part05+Arctic-Builder-Base.img.zst.part06 Arctic-Builder-Base.img.zst
Get-FileHash -Algorithm SHA256 .\Arctic-Builder-Base.img.zst
```

The printed hash must match the value above. Keep the resulting file next to
`Arctic-Image-Builder-Combined.exe`.

## Components

Arctic Launcher (Rust) inside the base image handles Minecraft, Java and the
offline login. `arctic-menu-ui` (Python/Tkinter) is the boot menu in front of
it; Rustcraft is a separate Rust game client. This repository contains only
the Python image builder, not the launcher source.

## Requirements

- Windows 10/11 x64, **Rufus 4.7+** (https://rufus.ie/).
- USB stick or external SSD **32 GB+**.
- Target PC: UEFI with **Secure Boot disabled**.
- Internet on first boot — Arctic downloads Minecraft files and Java.
- Put `Arctic-Image-Builder-Combined.exe` and `Arctic-Builder-Base.img.zst`
  in the same folder.
- About **6 GB of free disk space** for the build (base image plus the
  compressed result).

## Getting started

1. Download the builder, rejoin all six base-image parts as shown above, and
   verify the checksum.
2. Run the builder. It detects the base image next to itself automatically.
3. Choose a preset (clean or optimized) or your own Minecraft pack/folder.
4. Pick the Minecraft version and loader/loader version from the official lists.
5. Press **Build image**. Wait for "Image ready".
6. Flash the generated `Arctic-Minecraft-USB.img.zst` with Rufus (below).
7. Boot in UEFI, choose language/theme/Wi-Fi in the Arctic menu, then
   **Launch Minecraft**. The offline nickname is `_Inchek_` — no Microsoft
   account is needed.

## Flashing with Rufus (step by step)

The output is a compressed **raw disk image** (GPT + EFI), not an ISO.
Rufus 4.7+ decompresses `.img.zst` on the fly — no manual unpacking needed.

1. Start Rufus 4.7+ (portable `rufus.exe` is fine).
2. Connect the target 32 GB+ drive. **Everything on it will be erased.**
3. **Device:** select that drive; verify by capacity and model name. If an
   external SSD is not listed, enable listing of USB hard drives in the device
   dropdown / advanced options or try another port (avoid a hub).
4. **Boot selection:** click **SELECT** and choose the generated
   `Arctic-Minecraft-USB.img.zst`.
5. Confirm: **Partition scheme = GPT**, **Target system = UEFI (non-CSM)**,
   **File system = FAT32** (leave defaults). Optionally set volume label `ARCTIC`.
6. If asked for a mode, choose **DD Image mode** (byte-for-byte disk image).
7. Click **START**, confirm the erase warning with **OK**. Wait for **READY**;
   do not unplug or suspend the PC during the write.
8. Close Rufus and safely eject the drive.

**First boot:** disable Secure Boot, open the boot menu (F12, sometimes Esc/F11),
select the `UEFI:` entry with the drive's name. If it boots into Windows, change
the boot order in firmware.

**If it will not boot:** check Secure Boot is off, pick the UEFI entry (not
legacy), re-flash with GPT / DD mode, try a USB 2.0 port. For a drive much
larger than the image, the backup GPT can be stale — from CachyOS Live run
`sudo sgdisk -e /dev/sdX` (replace `sdX` carefully).

## Notes

- OptiFine is not bundled; the button opens its official site (author's license).
- Only mods from the selected pack are injected; a clean profile stays clean.
- Verify downloads with `Get-FileHash -Algorithm SHA256 <file>` in PowerShell
  and compare with the attached `.sha256` files.
- Video guide: coming soon (shot list is in the repository).
