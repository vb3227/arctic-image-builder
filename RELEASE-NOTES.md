# Arctic Image Builder v2.0 — Arch Edition

Windows image builder and an Arctic OS Base with an English-first, Arch-blue
boot menu. The menu links to GitHub and asks users to star the project.

## Download the corrected Base

The **eight files with `-fixed` in the name** are the working set. This Base
fixes the graphical menu startup failure caused by Windows line endings.
The menu was checked in a clean QEMU guest using the CachyOS LTS kernel.

- [Arctic-Builder-Base-fixed.img.zst.part01](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Builder-Base-fixed.img.zst.part01) — 234,881,024 bytes
- [Arctic-Builder-Base-fixed.img.zst.part02](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Builder-Base-fixed.img.zst.part02) — 234,881,024 bytes
- [Arctic-Builder-Base-fixed.img.zst.part03](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Builder-Base-fixed.img.zst.part03) — 234,881,024 bytes
- [Arctic-Builder-Base-fixed.img.zst.part04](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Builder-Base-fixed.img.zst.part04) — 234,881,024 bytes
- [Arctic-Builder-Base-fixed.img.zst.part05](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Builder-Base-fixed.img.zst.part05) — 234,881,024 bytes
- [Arctic-Builder-Base-fixed.img.zst.part06](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Builder-Base-fixed.img.zst.part06) — 234,881,024 bytes
- [Arctic-Builder-Base-fixed.img.zst.part07](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Builder-Base-fixed.img.zst.part07) — 234,881,024 bytes
- [Arctic-Builder-Base-fixed.img.zst.part08](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Builder-Base-fixed.img.zst.part08) — 228,670,696 bytes

- [Arctic-Builder-Base-fixed.img.zst.sha256](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Builder-Base-fixed.img.zst.sha256)
- [Windows EXE](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Image-Builder-Combined.exe)
- [Windows EXE SHA-256](https://github.com/vb3227/arctic-image-builder/releases/download/v2.0-arch/Arctic-Image-Builder-Combined.exe.sha256)

Assembled Base: **1,872,837,864 bytes**, SHA-256 `65c7c35be07c82da91b62072a5e83810c9e2030e49daf82649d4ebf219c221a9`.

From the download folder in PowerShell:

```powershell
cmd /c copy /-y /b Arctic-Builder-Base-fixed.img.zst.part01+Arctic-Builder-Base-fixed.img.zst.part02+Arctic-Builder-Base-fixed.img.zst.part03+Arctic-Builder-Base-fixed.img.zst.part04+Arctic-Builder-Base-fixed.img.zst.part05+Arctic-Builder-Base-fixed.img.zst.part06+Arctic-Builder-Base-fixed.img.zst.part07+Arctic-Builder-Base-fixed.img.zst.part08 Arctic-Builder-Base-fixed.img.zst
Get-FileHash -Algorithm SHA256 .\Arctic-Builder-Base-fixed.img.zst
Get-FileHash -Algorithm SHA256 .\Arctic-Image-Builder-Combined.exe
```

Compare the printed hashes with their matching `.sha256` files. Keep the
assembled Base and its checksum file together. Select `Arctic-Builder-Base-fixed.img.zst`
in the builder's **Base template** field.


## Archive: original six-part Base

The six older `Arctic-Builder-Base.img.zst.part01` through `.part06` files
remain available for reference. Their checksums are valid, but the boot menu
can fail to open. Download the eight **fixed** parts for a new installation.

## Build from source

The [Arctic OS source files](https://github.com/vb3227/arctic-image-builder/tree/main/os) and
[CachyOS build instructions](https://github.com/vb3227/arctic-image-builder#build-the-base-image) cover building,
compressing, and verifying the Base. The Windows builder has its own
[build instructions](https://github.com/vb3227/arctic-image-builder#build-the-windows-exe).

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
- Keep the assembled `Arctic-Builder-Base-fixed.img.zst` with its matching checksum.
- About **6 GB of free disk space** for the build (base image plus the
  compressed result).

## Getting started

1. Download the builder and the eight fixed Base parts. Assemble and verify them above.
2. Run the builder and select `Arctic-Builder-Base-fixed.img.zst` in **Base template**.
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
