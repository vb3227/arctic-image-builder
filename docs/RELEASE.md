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
| `Arctic-Builder-Base.img.zst` | ~2.59 GiB | **No — over the 2 GiB asset limit** |
| `Arctic-Builder-Base.img.zst.sha256` | 93 B | Yes |
| `Arctic-Minecraft-USB.img.zst` | ~2.59 GiB | No — generated on the user's machine |
| `presets/*.zip` | ~17 MB total | Optional (already embedded in the `.exe`) |

GitHub allows at most one file **under 2 GiB** per release asset. The base image
is larger, so publish it on an external host and put the direct link in the
release notes. Alternative: split it into parts below 2 GiB and document the
rejoin command, for example with 7-Zip:

```powershell
7z a -v1900m base-split.7z Arctic-Builder-Base.img.zst
# on the user's machine:
7z x base-split.7z.001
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
  Arctic-Builder-Base.img.zst.sha256
```

`RELEASE-NOTES.md` must contain: the external base-image link and its checksum,
the "Secure Boot off / UEFI / 32 GB drive / Rufus erases data" warnings, the
offline nickname `_Inchek_`, and a placeholder line `Video guide: coming soon`
to be replaced with the recorded walkthrough.

## 4. After publishing

- Open the release page and confirm the download links and checksums.
- Add the video URL to the README `## Video guide` section.
- Update the screenshots/preview if the UI changed.
