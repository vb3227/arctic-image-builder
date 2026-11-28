# Release checklist (v2.0-arch)

Everything below is done from the bundle folder
`%USERPROFILE%\Downloads\Arctic-Image-Builder` unless noted.

## 1. Build and verify

```powershell
cd .\Arctic-Image-Builder-Source
python -m unittest discover -s tests -v
python -m pip install -r requirements.txt
.\scripts\build-builder.ps1
```

If the old `.exe` is running, Windows locks it: close the old window and rerun,
or use the generated `Arctic-Image-Builder-Combined-arch.exe` and rename it after
closing.

Confirm the new executable starts (a window titled *Arctic Image Builder — Arch
Edition* should appear) and that `Arctic-Builder-Base.img.zst` is detected in the
"Base template" field.

## 2. Assets

| Asset | Size | Upload to GitHub Release? |
| --- | --- | --- |
| `Arctic-Image-Builder-Combined.exe` | ~33 MB | Yes |
| `Arctic-Image-Builder-Combined.exe.sha256` | 99 B | Yes |
| `Arctic-Builder-Base-fixed.img.zst.part01` to `.part08` | 1,872,837,864 bytes total in v2.0-arch | Yes |
| `Arctic-Builder-Base-fixed.img.zst.sha256` | text | Yes, checksum of the assembled image |
| `Arctic-Minecraft-USB.img.zst` | ~2.59 GiB | No — generated on the user's machine |
| `presets/*.zip` | ~17 MB total | Optional (already embedded in the `.exe`) |

Keep each asset under GitHub's 2 GiB limit. When a Base must be split, use raw
parts and document the exact concatenation order. For the v2.0-arch layout:

```bash
split -b 234881024 --numeric-suffixes=1 --suffix-length=2 Arctic-Builder-Base-fixed.img.zst Arctic-Builder-Base-fixed.img.zst.part
sha256sum Arctic-Builder-Base-fixed.img.zst > Arctic-Builder-Base-fixed.img.zst.sha256
```

Never commit `*.img.zst`, `*.img.xz` or `*.exe` into Git — `.gitignore` handles it.

## 3. Publish

```powershell
git tag -a v2.0-arch -m "Arch Edition"
git push origin v2.0-arch
gh release create v2.0-arch `
  --title "Arctic Image Builder v2.0 — Arch Edition" `
  --notes-file RELEASE-NOTES.md `
  Arctic-Image-Builder-Combined.exe Arctic-Image-Builder-Combined.exe.sha256 `
  Arctic-Builder-Base-fixed.img.zst.sha256 (Get-ChildItem Arctic-Builder-Base-fixed.img.zst.part*).Name
```

`RELEASE-NOTES.md` must list the Base assets, assembly command, and checksums,
the "Secure Boot off / UEFI / 32 GB drive / Rufus erases data" warnings, the
offline nickname `_Inchek_`, and a placeholder line `Video guide: coming soon`
to be replaced with the recorded walkthrough.

## 4. After publishing

- Download the public assets into an empty folder. Assemble the Base and verify
  it and the EXE against the published checksums.
- Build an image with the clean preset. Boot it in UEFI and confirm that the
  graphical menu starts on a clean guest with English and the Arch theme.
- Verify the GitHub action both with and without a default browser installed.
- Add the video URL to the README `## Video guide` section.
- Update the screenshots/preview if the UI changed.
