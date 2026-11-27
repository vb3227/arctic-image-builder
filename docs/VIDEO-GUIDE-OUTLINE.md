# Video guide outline (to be recorded by the maintainer)

Keep it short (3-5 minutes), 1080p, no microphone cleanup needed. Record the
whole screen at native resolution so the file picker and Rufus are readable.

1. **Intro (0:00-0:30)** — show the release page, explain the two downloads:
   builder `.exe` and `Arctic-Builder-Base.img.zst` in one folder.
2. **UI tour (0:30-1:15)** — point at the Arch-blue header, preset list,
   Minecraft version, loader and loader version fields, OptiFine button.
3. **Build (1:15-2:15)** — select the clean preset, press **Build image**,
   show the progress bar and the "Image ready" dialog.
4. **Flash (2:15-3:00)** — open the `.img.zst` in Rufus 4.7+, select the drive,
   show GPT / UEFI (non-CSM) / DD mode, mention that all data on it will be
   erased, start writing and wait for READY.
5. **First boot (3:00-4:15)** — UEFI boot, language/theme selection, Wi-Fi list,
   **Launch Minecraft**, note the one-time download and the offline nick
   `_Inchek_`.
6. **Outro (4:15-4:30)** — ask for a star on the GitHub repo and point to the
   README.

Upload the finished video to the platform of choice and add its URL to the
`## Video guide` section of `README.md` and to the release notes.
