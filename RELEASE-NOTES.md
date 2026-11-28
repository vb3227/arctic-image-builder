# Arctic Image Builder v2.0 — Arch Edition

English interface, flat dark Arch-inspired design, same reliable profile injection.

Repository and full documentation: https://github.com/vb3227/arctic-image-builder

## What is in this release

- `Arctic-Image-Builder-Combined.exe` — the builder. English UI, Arch blue
  accents, clean + optimized Fabric presets embedded, official version/loader
  lists, offline profile injection.
- `Arctic-Image-Builder-Combined.exe.sha256` — SHA-256 of the builder:
  `d0b104b2d0da643084814dbeee7bb0c6e165d2f8452c63811b4c49f006a3467d`
- `Arctic-Builder-Base.img.zst.sha256` — SHA-256 of the OS template:
  `e20ef6d921e8fac6045e7ed71fd0c7bd2b38537089623acc577c958e74de5b7c`

**The base image is distributed separately:** `Arctic-Builder-Base.img.zst` is
2 784 725 212 bytes (~2.59 GiB, a complete 16 GiB disk image), and GitHub allows
under 2 GiB per release asset. It is attached as six parts (~470 MB each):
`Arctic-Builder-Base.img.zst.part01` … `Arctic-Builder-Base.img.zst.part06`. Rejoin them in Windows
PowerShell with `cmd /c copy /b Arctic-Builder-Base.img.zst.part01+Arctic-Builder-Base.img.zst.part02+Arctic-Builder-Base.img.zst.part03+Arctic-Builder-Base.img.zst.part04+Arctic-Builder-Base.img.zst.part05+Arctic-Builder-Base.img.zst.part06 Arctic-Builder-Base.img.zst`,
then compare `Get-FileHash -Algorithm SHA256 .\Arctic-Builder-Base.img.zst` with
the hash above. Older 534 MB and 2-part sets were incomplete and are replaced.
The builder now rejects an incomplete template against its `.sha256` sidecar
instead of failing with "Disk image ends before the end of the GPT".
The OS menu inside this base uses the Arch Linux blue design; the old
"Your game. Your world." slogan is replaced by a clickable GitHub link with a
request to star the repository.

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
- About 6 GB of free disk space for the build (base image plus compressed result).

## Getting started

1. Run the builder. It detects the base image next to itself automatically.
2. Choose a preset (clean or optimized) or your own Minecraft pack/folder.
3. Pick the Minecraft version and loader/loader version from the official lists.
4. Press **Build image**. Wait for "Image ready".
5. Flash the generated `Arctic-Minecraft-USB.img.zst` with Rufus (below).
6. Boot in UEFI, choose language/theme/Wi-Fi in the Arctic menu, then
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
