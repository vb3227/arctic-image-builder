"""Windows front end for building a Rufus disk image from a Minecraft pack.

Arch-inspired edition: flat dark interface, Arch blue accents and English UI.
"""
import contextlib
import hashlib
import json
import lzma
from pathlib import Path, PurePosixPath
import queue
import re
import shutil
import stat
import struct
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
import uuid
import zipfile
import zlib

from pyfatfs.PyFatFS import PyFatFS
import zstandard as zstd

CHUNK = 4 * 1024 * 1024
ALLOWED = {"mods", "config", "resourcepacks", "shaderpacks", "options.txt"}
VERSION = re.compile(r"[0-9A-Za-z][0-9A-Za-z._+\-]{0,63}\Z")
LOADERS = {"Vanilla": "vanilla", "Fabric": "fabric", "Forge": "forge", "NeoForge": "neoforge"}
OFFICIAL_OPTIFINE = "https://optifine.net/downloads?lang=en"

# Arch-inspired palette (Arch Linux blue on near-black graphite).
BG = "#101216"
HEADER_BG = "#080a0d"
PANEL_BG = "#171a20"
ACCENT = "#1793d1"
ACCENT_HOVER = "#41a8e0"
FG = "#e7ebef"
MUTED = "#9aa4ad"
MONO = ("Consolas", 10)
MONO_BOLD = ("Consolas", 10, "bold")
TITLE_FONT = ("Consolas", 19, "bold")
SMALL = ("Consolas", 9)


def fetch_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Arctic-Image-Builder/2.0"})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)


def fetch_bytes(url):
    # Some official Maven hosts reject requests without a browser-like agent.
    request = urllib.request.Request(url, headers={"User-Agent": "Arctic-Image-Builder/2.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()


def get_minecraft_versions():
    data = fetch_json("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json")
    return [item["id"] for item in data.get("versions", [])
            if item.get("type") == "release" and VERSION.fullmatch(item.get("id", ""))]


def get_loader_versions(loader, game_version):
    if loader == "vanilla":
        return [""]
    if loader == "fabric":
        url = "https://meta.fabricmc.net/v2/versions/loader/" + urllib.parse.quote(game_version, safe="")
        entries = [item.get("loader", {}) for item in fetch_json(url)]
        # Fabric marks only the newest loader "stable"; keep every version so the
        # user can reproduce an older profile, but list stable builds first.
        stable = [item["version"] for item in entries
                  if item.get("version") and item.get("stable")]
        other = [item["version"] for item in entries
                 if item.get("version") and not item.get("stable")]
        return list(dict.fromkeys(stable + other))
    if loader == "forge":
        url = "https://maven.minecraftforge.net/net/minecraftforge/forge/maven-metadata.xml"
        prefix = game_version + "-"
        root = ET.fromstring(fetch_bytes(url))
        versions = [item.text[len(prefix):] for item in root.findall(".//version")
                    if item.text and item.text.startswith(prefix)]
        return list(dict.fromkeys(reversed(versions)))
    if loader == "neoforge":
        url = "https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml"
        prefix = game_version[2:] if game_version.startswith("1.") else game_version
        root = ET.fromstring(fetch_bytes(url))
        versions = [item.text for item in root.findall(".//version")
                    if item.text and item.text.startswith(prefix + ".")]
        return list(dict.fromkeys(reversed(versions)))
    return []


def copy_bytes(src, dst, length, progress=lambda n: None, what="The disk image"):
    while length:
        data = src.read(min(CHUNK, length))
        if not data:
            raise ValueError(f"{what} is truncated: {length} bytes are missing.")
        dst.write(data)
        length -= len(data)
        progress(len(data))


def verify_template(path):
    """Reject an incomplete base image before any expensive work starts.

    An interrupted download decompresses to fewer bytes than its GPT declares,
    which otherwise surfaced much later as a vague GPT error.  When a .sha256
    sidecar sits next to the template, compare against it first.
    """
    sidecar = path.with_name(path.name + ".sha256")
    if not sidecar.is_file():
        return
    try:
        expected = sidecar.read_text(encoding="utf-8-sig", errors="ignore").split()[0].lower()
    except (OSError, IndexError):
        return
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        return
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    actual = digest.hexdigest()
    if actual != expected:
        raise ValueError(
            f"{path.name} is incomplete or corrupted.\n\n"
            f"SHA-256:  {actual}\n"
            f"Expected: {expected}  ({sidecar.name})\n\n"
            "Download the base image again from the release page, rejoin the parts "
            "if it was split\n"
            "(cmd /c copy /b Arctic-Builder-Base.img.zst.part01+"
            "Arctic-Builder-Base.img.zst.part02 Arctic-Builder-Base.img.zst)\n"
            "and verify the hash before building. If you deliberately use a "
            "different template,\nremove or update the .sha256 file next to it."
        )


def template_stream(path, stack):
    if path.suffix == ".xz":
        return stack.enter_context(lzma.open(path, "rb"))
    raw = stack.enter_context(path.open("rb"))
    if path.suffix == ".zst":
        # The builder writes multi-frame streams when zstd uses worker threads;
        # make sure a complete template is read past every frame.
        return stack.enter_context(zstd.ZstdDecompressor().stream_reader(
            raw, closefd=False, read_across_frames=True
        ))
    return raw


def esp_layout(prefix):
    gpt = prefix[512:1024]
    if len(gpt) != 512 or prefix[510:512] != b"\x55\xaa" or gpt[:8] != b"EFI PART":
        raise ValueError("Expected an Arctic boot template with GPT and 512-byte sectors.")
    size, crc = struct.unpack_from("<II", gpt, 12)
    if not 92 <= size <= 512 or zlib.crc32(gpt[:16] + bytes(4) + gpt[20:size]) != crc:
        raise ValueError("Invalid GPT header checksum.")
    backup, = struct.unpack_from("<Q", gpt, 32)
    entries_lba, count, entry_size, table_crc = struct.unpack_from("<QIII", gpt, 72)
    entry_offset = entries_lba * 512
    table = prefix[entry_offset:entry_offset + count * entry_size]
    if entry_size < 128 or len(table) != count * entry_size or zlib.crc32(table) != table_crc:
        raise ValueError("GPT partition table is corrupted.")
    efi = uuid.UUID("c12a7328-f81f-11d2-ba4b-00a0c93ec93b").bytes_le
    for i in range(0, len(table), entry_size):
        if table[i:i + 16] == efi:
            first, last = struct.unpack_from("<QQ", table, i + 32)
            if first * 512 >= len(prefix) and first <= last < backup:
                return first * 512, (last - first + 1) * 512, (backup + 1) * 512
    raise ValueError("No EFI partition found in the template.")


def reset_fat_file(fat, path):
    """Remove a file even when its FAT cluster chain is inconsistent.

    Some Arctic templates ship a tiny placeholder ARCTIC.ZIP whose chain ends
    in a FREE cluster.  pyfatfs then refuses to truncate or delete it, so
    unlink the directory entry and free the allocated clusters manually.
    """
    try:
        entry = fat._get_dir_entry(path)
    except Exception:
        return
    parent = entry.get_parent_dir()
    parent.remove_dir_entry(str(entry))
    fat.fs.update_directory_entry(parent)
    values = fat.fs.FAT_CLUSTER_VALUES[fat.fs.fat_type]
    low, high = values["MIN_DATA_CLUSTER"], values["MAX_DATA_CLUSTER"]
    free = values["FREE_CLUSTER"]
    cluster = entry.get_cluster()
    seen = set()
    while low <= cluster <= high and cluster not in seen:
        seen.add(cluster)
        following = int(fat.fs.fat[cluster])
        fat.fs.fat[cluster] = free
        fat.fs.first_free_cluster = min(cluster, fat.fs.first_free_cluster)
        if not (low <= following <= high):
            break
        cluster = following
    fat.fs.flush_fat()


def package(source, output, version, loader_type, loader_version):
    with contextlib.ExitStack() as stack:
        if source.is_dir():
            root = source / "minecraft" if (source / "minecraft/mods").is_dir() else source
            entries = {}
            for part in sorted(ALLOWED):
                path = root / part
                for file in [path] if path.is_file() else path.rglob("*"):
                    if file.is_file() and not file.is_symlink():
                        entries[file.relative_to(root).as_posix()] = (file.stat().st_size, file.open)
            meta = source / "instance.json"
            metadata = json.loads(meta.read_text(encoding="utf-8-sig")) if meta.is_file() else {}
        else:
            archive = stack.enter_context(zipfile.ZipFile(source))
            candidates = set()
            instance_roots = set()
            records = {}
            for item in archive.infolist():
                if item.is_dir():
                    continue
                path = PurePosixPath(item.filename)
                if (path.is_absolute() or ".." in path.parts or "\\" in item.filename
                        or ":" in item.filename or path.as_posix() != item.filename
                        or stat.S_ISLNK(item.external_attr >> 16)):
                    raise ValueError(f"Unsafe name in archive: {item.filename}")
                if item.filename in records:
                    raise ValueError(f"Duplicate file in archive: {item.filename}")
                records[item.filename] = item
                if path.name == "instance.json":
                    instance_roots.add(path.parent)
                if len(path.parts) >= 2 and path.parts[-2] == "mods" and path.suffix.lower() == ".jar":
                    candidates.add(path.parent.parent)
            for instance_root in instance_roots:
                has_minecraft_tree = any(
                    PurePosixPath(name).is_relative_to(instance_root / "minecraft")
                    for name in records
                )
                candidates.add(instance_root / "minecraft" if has_minecraft_tree else instance_root)
            if not candidates and not instance_roots:
                # Allow simple clean packs without metadata when the selected Minecraft/Loader
                # fields in the builder provide their profile versions.
                for name in records:
                    path = PurePosixPath(name)
                    if path.parts and path.parts[0] in ALLOWED:
                        candidates.add(PurePosixPath("."))
                    if len(path.parts) >= 2 and path.parts[0] == "minecraft" and path.parts[1] in ALLOWED:
                        candidates.add(PurePosixPath("minecraft"))
            if len(candidates) != 1:
                raise ValueError("The ZIP must contain one game profile. For a clean Fabric profile you can set the versions manually.")
            root = candidates.pop()
            entries = {}
            for name, item in records.items():
                path = PurePosixPath(name)
                if path.is_relative_to(root):
                    relative = path.relative_to(root)
                    if relative.parts and relative.parts[0] in ALLOWED:
                        entries[relative.as_posix()] = (item.file_size, lambda mode, i=item: archive.open(i, mode[0]))
            instance_root = root.parent if root.name == "minecraft" else root
            meta = records.get((instance_root / "instance.json").as_posix())
            metadata = json.loads(archive.read(meta)) if meta and meta.file_size < 65536 else {}

        data = metadata.get("loader") or {}
        version = version or metadata.get("version")
        loader_type = loader_type or data.get("type") or "vanilla"
        loader_version = loader_version or data.get("version") or ""
        if not isinstance(version, str) or not VERSION.fullmatch(version):
            raise ValueError("Select a Minecraft version from the list.")
        if loader_type not in set(LOADERS.values()):
            raise ValueError("Select Vanilla, Fabric, Forge or NeoForge.")
        if loader_version and (not isinstance(loader_version, str) or not VERSION.fullmatch(loader_version)):
            raise ValueError("Invalid loader version.")
        has_mods = any(name.startswith("mods/") and name.lower().endswith(".jar") for name in entries)
        if sum(size for size, _ in entries.values()) > 2 * 1024**3:
            raise ValueError("The unpacked profile is larger than 2 GiB.")
        name = metadata.get("name") or source.stem
        safe_name = "".join(c for c in str(name) if c.isprintable())[:80] or "Minecraft"
        loader = {"type": loader_type}
        if loader_type != "vanilla" and loader_version:
            loader["version"] = loader_version
        profile = {"name": safe_name, "version": version, "loader": loader}
        with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as result:
            result.writestr("instance.json", json.dumps(profile, ensure_ascii=False))
            result.writestr("minecraft/.arctic-pack", "")
            for relative, (_, open_file) in entries.items():
                with open_file("rb") as entry, result.open("minecraft/" + relative, "w") as target:
                    shutil.copyfileobj(entry, target, CHUNK)
        return safe_name


def build(template, source, output, version, loader_type, loader_version,
          progress=lambda label, percent: None):
    import tempfile
    if output.exists():
        raise FileExistsError(output)
    if not output.name.lower().endswith(".img.zst"):
        raise ValueError("The output name must end with .img.zst.")
    with tempfile.TemporaryDirectory(prefix="arctic-", dir=output.parent) as folder, contextlib.ExitStack() as stack:
        scratch = Path(folder)
        payload, efi, stage = (scratch / name for name in ("pack.zip", "efi.img", "result"))
        progress("Checking base image", 0)
        verify_template(template)
        progress("Packaging profile", 0)
        name = package(source, payload, version, loader_type, loader_version)
        src = template_stream(template, stack)
        prefix = src.read(64 * 1024)
        offset, length, disk_size = esp_layout(prefix)
        # The result is a compressed stream, not a raw copy of the disk: it is
        # about the size of the template, not template + EFI partition.  The peak
        # is the template plus the compressed result (the temporary EFI copy is
        # removed before the final pass), so require roughly twice the template
        # size before starting.
        needed = min(template.stat().st_size, 4 * 1024**3) * 2 + payload.stat().st_size + 256 * 1024**2
        free = shutil.disk_usage(output.parent).free
        if free < needed:
            raise ValueError(
                f"Not enough free disk space: this build needs about "
                f"{needed / 1024**3:.1f} GiB free, but only {free / 1024**3:.1f} GiB "
                f"is available on {output.parent}.\n\n"
                "Free some space or choose an output folder on another drive."
            )
        outer = stack.enter_context(stage.open("xb"))
        # Do not pledge the GPT-derived size to zstd.  Some templates report a
        # disk size that differs from the bytes exposed by their compressed
        # stream; python-zstandard then raises "Src size is incorrect" while
        # closing the frame.  The copy steps below validate the actual length.
        writer = stack.enter_context(zstd.ZstdCompressor(level=2, threads=2).stream_writer(
            outer, closefd=False
        ))
        writer.write(prefix)
        try:
            copy_bytes(src, writer, offset - len(prefix), what=template.name)
            with efi.open("xb") as partition:
                copy_bytes(src, partition, length, what=template.name)
        except ValueError as error:
            raise ValueError(
                f"{template.name} is incomplete or not a valid Arctic image.\n\n"
                f"{error}\n\n"
                "Download the base image again and verify its SHA-256 before building."
            ) from error
        progress("Adding profile to image", 5)
        with PyFatFS(str(efi)) as fat:
            if not fat.isfile("/ARCTIC.ID") or fat.readtext("/ARCTIC.ID").strip() != "ARCTIC-PACK-1":
                raise ValueError("The selected image does not support profile import. Choose Arctic-Builder-Base.")
            reset_fat_file(fat, "/ARCTIC.ZIP")
            with payload.open("rb") as pack, fat.openbin("/ARCTIC.ZIP", "w") as target:
                shutil.copyfileobj(pack, target, 256 * 1024)
            with fat.openbin("/ARCTIC.ZIP") as check, payload.open("rb") as original:
                if hashlib.file_digest(check, "sha256").digest() != hashlib.file_digest(original, "sha256").digest():
                    raise ValueError("The archive in EFI differs from the original.")
        if efi.stat().st_size != length:
            raise ValueError("The EFI partition size changed.")
        with efi.open("rb") as partition:
            copy_bytes(partition, writer, length)
        # The 1 GiB staging copy is no longer needed; free it before the long
        # final compression pass so the build does not need template + EFI space.
        efi.unlink()
        count = offset + length
        last = -1

        def report(size):
            nonlocal count, last
            count += size
            percent = count * 100 // disk_size
            if percent != last:
                progress("Compressing boot image", min(99, percent))
                last = percent

        try:
            copy_bytes(src, writer, disk_size - count, report, what=template.name)
        except ValueError as error:
            raise ValueError(
                f"{template.name} is incomplete: it decompresses to {count} bytes, "
                f"but its GPT describes a {disk_size}-byte disk "
                f"({disk_size - count} bytes missing).\n\n"
                "Download the base image again, rejoin the parts if it was split "
                "and verify its SHA-256 before building."
            ) from error
        if src.read(1):
            raise ValueError("Actual template size does not match the GPT.")
        stack.close()
        stage.rename(output)
    progress("Image ready", 100)
    return name


def configure_styles(app):
    """Apply a flat, Arch-inspired dark theme to the Tk application."""
    style = ttk.Style()
    style.theme_use("clam")
    style.configure(".", font=MONO, background=BG, foreground=FG, borderwidth=0)
    style.configure("TFrame", background=BG)
    style.configure("Header.TFrame", background=HEADER_BG)
    style.configure("Accent.TFrame", background=ACCENT)
    style.configure("TLabel", background=BG, foreground=FG, font=MONO)
    style.configure("Muted.TLabel", foreground=MUTED, font=SMALL)
    style.configure("Sub.TLabel", foreground=ACCENT, font=SMALL)
    style.configure("Title.TLabel", background=HEADER_BG, foreground=FG, font=TITLE_FONT)
    style.configure("Badge.TLabel", background=HEADER_BG, foreground=ACCENT, font=MONO_BOLD)
    style.configure("TButton", background="#222831", foreground=FG, font=MONO,
                    borderwidth=1, padding=(10, 5), focuscolor="#222831")
    style.map("TButton", background=[("active", ACCENT_HOVER)],
              foreground=[("active", "#ffffff")])
    style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                    font=MONO_BOLD, borderwidth=0, padding=(20, 9))
    style.map("Accent.TButton", background=[("active", ACCENT_HOVER)])
    style.configure("TCombobox", fieldbackground=PANEL_BG, background=PANEL_BG,
                    foreground=FG, arrowcolor=ACCENT, bordercolor="#303740",
                    lightcolor="#303740", darkcolor="#303740", insertcolor=FG,
                    padding=(8, 5))
    # "clam" gives readonly comboboxes a white field unless every state is mapped.
    style.map("TCombobox",
              fieldbackground=[("readonly", PANEL_BG), ("disabled", PANEL_BG),
                               ("focus", PANEL_BG), ("!focus", PANEL_BG)],
              background=[("readonly", PANEL_BG), ("disabled", PANEL_BG)],
              foreground=[("readonly", FG), ("disabled", FG), ("focus", FG)],
              selectbackground=[("readonly", PANEL_BG), ("focus", ACCENT)],
              selectforeground=[("readonly", FG), ("focus", "#ffffff")],
              arrowcolor=[("readonly", ACCENT), ("disabled", ACCENT)])
    style.configure("TEntry", fieldbackground=PANEL_BG, foreground=FG,
                    insertcolor=FG, bordercolor="#303740", padding=(8, 5))
    style.map("TEntry", fieldbackground=[("focus", PANEL_BG), ("!focus", PANEL_BG)],
              foreground=[("focus", FG), ("!focus", FG)])
    style.configure("TProgressbar", troughcolor=PANEL_BG, background=ACCENT,
                    bordercolor=PANEL_BG, lightcolor=ACCENT, darkcolor=ACCENT,
                    thickness=8)
    app.option_add("*TCombobox*Listbox.background", PANEL_BG)
    app.option_add("*TCombobox*Listbox.foreground", FG)
    app.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    app.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
    app.option_add("*TCombobox*Listbox.font", MONO)
    return style


def draw_arch_mark(canvas):
    """Draw a small angular blue mark inspired by the Arch Linux logo."""
    canvas.create_polygon((6, 48, 30, 6, 42, 6, 18, 48), fill=ACCENT, outline="")
    canvas.create_polygon((30, 6, 58, 48, 46, 48, 18, 6), fill="#0f7cb4", outline="")


def main():
    app = tk.Tk()
    app.title("Arctic Image Builder — Arch Edition")
    app.configure(bg=BG)
    app.minsize(900, 600)
    configure_styles(app)

    header = ttk.Frame(app, style="Header.TFrame", padding=(18, 12))
    header.grid(row=0, column=0, sticky="ew")
    mark = tk.Canvas(header, width=64, height=54, bg=HEADER_BG,
                     highlightthickness=0, bd=0)
    draw_arch_mark(mark)
    mark.pack(side="left", padx=(0, 14))
    titles = ttk.Frame(header, style="Header.TFrame")
    titles.pack(side="left", fill="both", expand=True)
    ttk.Label(titles, text="ARCTIC IMAGE BUILDER", style="Title.TLabel").pack(anchor="w")
    ttk.Label(titles, text="ARCH-INSPIRED TOOLCHAIN  //  MINECRAFT IMAGE COMPOSER",
              style="Sub.TLabel").pack(anchor="w", pady=(2, 0))
    ttk.Label(header, text="v2.0  •  ARCH EDITION", style="Badge.TLabel").pack(side="right")
    ttk.Frame(app, style="Accent.TFrame", height=2).grid(row=1, column=0, sticky="ew")

    panel = ttk.Frame(app, padding=(22, 16))
    panel.grid(row=2, column=0, sticky="nsew")
    app.columnconfigure(0, weight=1)
    app.rowconfigure(2, weight=1)
    panel.columnconfigure(1, weight=1)

    status = tk.StringVar(value="Ready. Select a profile and Minecraft versions — lists load from official servers.")
    paths = [tk.StringVar() for _ in range(3)]
    version = tk.StringVar(value="26.3")
    loader_name = tk.StringVar(value="Fabric")
    loader_version = tk.StringVar(value="0.20.1")
    home = Path(__file__).parent
    if getattr(sys, "frozen", False):
        home = Path(sys.executable).parent
    candidates = (
        home / "Arctic-Builder-Base.img.zst",
        home.parent / "Arctic-Builder-Base.img.zst",
        Path.home() / "Downloads" / "Arctic-Image-Builder" / "Arctic-Builder-Base.img.zst",
    )
    base = next((path for path in candidates if path.is_file()), None)
    if base:
        paths[0].set(str(base))
    result = home / "Arctic-Minecraft-USB.img.zst"
    suffix = 2
    while result.exists():
        result = home / f"Arctic-Minecraft-USB-{suffix}.img.zst"
        suffix += 1
    paths[2].set(str(result))
    selectors = (
        lambda: filedialog.askopenfilename(filetypes=[("Arctic image", "*.img *.img.zst *.img.xz")]),
        lambda: filedialog.askopenfilename(filetypes=[("Minecraft pack", "*.zip")]),
        lambda: filedialog.asksaveasfilename(defaultextension=".img.zst",
                                             filetypes=[("Image for Rufus", "*.img.zst")]),
    )

    def choose(field, dialog):
        path = dialog()
        if path:
            field.set(path)

    asset_root = Path(getattr(sys, "_MEIPASS", home))
    preset_dir = asset_root / "presets"
    presets = {
        "Custom pack": None,
        "Clean Minecraft 26.3 Fabric (no mods)": preset_dir / "Minecraft-26.3-Fabric-Clean.zip",
        "Arctic FPS 26.3 Fabric (optimized)": preset_dir / "Arctic-FPS-26.3-Fabric.zip",
    }
    preset = tk.StringVar(value="Custom pack")
    ttk.Label(panel, text="Ready-made pack or custom profile").grid(
        row=0, column=0, sticky="w", padx=(0, 14), pady=5)
    preset_picker = ttk.Combobox(panel, textvariable=preset, values=tuple(presets), state="readonly")
    preset_picker.grid(row=0, column=1, columnspan=2, sticky="ew", pady=5)

    version_picker = ttk.Combobox(panel, textvariable=version, state="readonly")
    loader_picker = ttk.Combobox(panel, textvariable=loader_name, values=tuple(LOADERS), state="readonly")
    loader_version_picker = ttk.Combobox(panel, textvariable=loader_version, state="readonly")
    loader_state = {"token": 0}

    def profile_metadata(path):
        path = Path(path)
        try:
            if path.is_dir():
                meta = path / "instance.json"
                return json.loads(meta.read_text(encoding="utf-8-sig")) if meta.is_file() else {}
            if path.is_file() and zipfile.is_zipfile(path):
                with zipfile.ZipFile(path) as archive:
                    matches = [name for name in archive.namelist()
                               if PurePosixPath(name).name == "instance.json"]
                    if len(matches) == 1 and archive.getinfo(matches[0]).file_size < 65536:
                        return json.loads(archive.read(matches[0]))
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            return {}
        return {}

    def set_loader_from_pack(path):
        metadata = profile_metadata(path)
        if metadata.get("version"):
            version.set(str(metadata["version"]))
        kind = (metadata.get("loader") or {}).get("type")
        names = {value: name for name, value in LOADERS.items()}
        if kind in names:
            loader_name.set(names[kind])
            loader_version.set(str((metadata.get("loader") or {}).get("version") or ""))
            refresh_loader_versions()

    def refresh_loader_versions(_event=None):
        loader_state["token"] += 1
        token = loader_state["token"]
        kind = LOADERS.get(loader_name.get(), "fabric")
        mc = version.get().strip()
        if kind == "vanilla":
            loader_version_picker.configure(values=("",))
            loader_version.set("")
            loader_version_picker.configure(state="disabled")
            return
        loader_version_picker.configure(state="readonly")
        status.set(f"Loading {loader_name.get()} versions for Minecraft {mc}…")

        def fetch():
            try:
                values = get_loader_versions(kind, mc)
                error = None
            except (OSError, ValueError, KeyError, ET.ParseError, urllib.error.URLError) as exc:
                values, error = [], str(exc)

            def apply():
                if token != loader_state["token"]:
                    return
                loader_version_picker.configure(values=values)
                if loader_version.get() not in values:
                    loader_version.set(values[0] if values else "")
                if error:
                    loader_version_picker.configure(state="normal")
                    status.set("Could not fetch loader versions. You can type the number manually.")
                elif values:
                    status.set(f"Available {loader_name.get()} versions: {len(values)}")
                else:
                    loader_version.set("")
                    status.set(f"Official server returned no {loader_name.get()} versions for Minecraft {mc}.")
            app.after(0, apply)

        threading.Thread(target=fetch, daemon=True).start()

    def apply_preset(_event=None):
        selected = presets.get(preset.get())
        paths[1].set(str(selected) if selected and selected.is_file() else "")
        if selected and selected.is_file():
            set_loader_from_pack(selected)

    preset_picker.bind("<<ComboboxSelected>>", apply_preset)
    labels = ("Base template", "Minecraft pack", "Image for Rufus")
    for row, (field, label, dialog) in enumerate(zip(paths, labels, selectors), start=1):
        ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=5)
        ttk.Entry(panel, textvariable=field, width=60).grid(row=row, column=1, sticky="ew", pady=5)

        def browse(f=field, d=dialog, index=row):
            choose(f, d)
            if index == 2:
                preset.set("Custom pack")
                if f.get():
                    set_loader_from_pack(f.get())
        ttk.Button(panel, text="Browse", command=browse).grid(row=row, column=2, padx=(8, 0))
    ttk.Button(panel, text="Folder", command=lambda: (
        choose(paths[1], filedialog.askdirectory), preset.set("Custom pack"),
        set_loader_from_pack(paths[1].get()) if paths[1].get() else None
    )).grid(row=2, column=3, padx=(8, 0))
    ttk.Label(panel, text="Minecraft version").grid(row=4, column=0, sticky="w", padx=(0, 14), pady=5)
    version_picker.grid(row=4, column=1, sticky="ew", pady=5)
    ttk.Label(panel, text="Mod loader").grid(row=5, column=0, sticky="w", padx=(0, 14), pady=5)
    loader_picker.grid(row=5, column=1, sticky="ew", pady=5)
    ttk.Label(panel, text="Loader version").grid(row=6, column=0, sticky="w", padx=(0, 14), pady=5)
    loader_version_picker.grid(row=6, column=1, sticky="ew", pady=5)
    ttk.Button(panel, text="OptiFine · official site",
               command=lambda: webbrowser.open(OFFICIAL_OPTIFINE)).grid(row=6, column=2, padx=(8, 0))
    ttk.Label(panel,
              text="Vanilla, Fabric, Forge and NeoForge are installed by Arctic Launcher on first launch. "
                   "OptiFine is installed manually from the official site (author's license).",
              style="Muted.TLabel", wraplength=820, justify="left").grid(
                  row=7, column=0, columnspan=4, sticky="w", pady=(8, 0))
    ttk.Label(panel,
              text="The template defines the OS and menu; the selected profile defines Minecraft, "
                   "the loader and the game files.",
              style="Muted.TLabel", wraplength=820, justify="left").grid(
                  row=8, column=0, columnspan=4, sticky="w")
    bar = ttk.Progressbar(panel, maximum=100)
    bar.grid(row=9, column=0, columnspan=4, sticky="ew", pady=(14, 4))
    ttk.Label(panel, textvariable=status, style="Sub.TLabel", wraplength=820,
              justify="left").grid(row=10, column=0, columnspan=4, sticky="w")
    events = queue.Queue()

    def poll():
        while not events.empty():
            event, value = events.get()
            if event == "progress":
                status.set(value[0])
                bar["value"] = value[1]
            else:
                start.state(["!disabled"])
                if event == "done":
                    messagebox.showinfo("Image ready", "Open the generated .img.zst with Rufus.")
                else:
                    status.set("Build stopped")
                    messagebox.showerror("Build error", value)
                return
        app.after(120, poll)

    def run():
        values = [field.get().strip() for field in paths]
        if not values[0]:
            messagebox.showerror("No template selected",
                                 "Select Arctic-Builder-Base.img.zst next to the program.")
            return
        if not Path(values[0]).is_file():
            messagebox.showerror("Template not found",
                                 "Select an existing Arctic-Builder-Base.img.zst.")
            return
        if not values[1]:
            messagebox.showerror("No pack selected", "Select a ZIP or a folder with game files.")
            return
        if not Path(values[1]).exists():
            messagebox.showerror("Pack not found", "Check the path to the Minecraft pack.")
            return
        if not values[2]:
            messagebox.showerror("No output set", "Enter an output file name ending in .img.zst.")
            return
        if not VERSION.fullmatch(version.get().strip()):
            messagebox.showerror("Minecraft version", "Select a valid Minecraft version.")
            return
        if loader_name.get() != "Vanilla" and not loader_version.get().strip():
            messagebox.showerror("Loader version",
                                 "Select a loader version from the list or wait for it to load.")
            return
        start.state(["disabled"])

        def worker():
            try:
                build(Path(values[0]), Path(values[1]), Path(values[2]),
                      version.get().strip(), LOADERS[loader_name.get()], loader_version.get().strip(),
                      progress=lambda *data: events.put(("progress", data)))
            except Exception as error:
                events.put(("error", str(error)))
            else:
                events.put(("done", None))

        threading.Thread(target=worker, daemon=True).start()
        app.after(120, poll)

    start = ttk.Button(panel, text="Build image", style="Accent.TButton", command=run)
    start.grid(row=11, column=0, columnspan=4, sticky="e", pady=(14, 0))
    ttk.Label(panel, text="Arch Linux  ·  CachyOS  ·  Minecraft   —   offline profile, no Microsoft login",
              style="Muted.TLabel").grid(row=12, column=0, columnspan=4, sticky="w", pady=(10, 0))

    def load_versions():
        def fetch():
            try:
                values = get_minecraft_versions()
                error = None
            except (OSError, ValueError, KeyError, urllib.error.URLError) as exc:
                values, error = ["26.3"], str(exc)

            def apply():
                version_picker.configure(values=values)
                if version.get() not in values and values:
                    version.set(values[0])
                status.set("Minecraft versions loaded." if not error else
                           "Could not refresh the Minecraft list; keeping version 26.3.")
                refresh_loader_versions()
            app.after(0, apply)

        threading.Thread(target=fetch, daemon=True).start()

    loader_picker.bind("<<ComboboxSelected>>", refresh_loader_versions)
    version_picker.bind("<<ComboboxSelected>>", refresh_loader_versions)
    version_picker.configure(values=("26.3",))
    loader_version_picker.configure(values=("0.20.1",))
    load_versions()
    app.mainloop()


if __name__ == "__main__":
    main()
