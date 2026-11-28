"""Fast offline checks for the profile packer (no base image required).

Run with:  python -m unittest discover -s tests -v
"""
import importlib.util
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import zstandard as zstd

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("arctic_builder", ROOT / "src" / "arctic-builder.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class PackageTests(unittest.TestCase):
    def test_clean_profile_has_no_mods(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            pack = base / "clean-pack"
            (pack / "minecraft" / "mods").mkdir(parents=True)
            (pack / "minecraft" / "options.txt").write_text("maxFps:260\n", encoding="utf-8")
            output = base / "out.zip"
            name = builder.package(pack, output, "26.3", "fabric", "0.20.1")
            self.assertEqual(name, "clean-pack")
            with zipfile.ZipFile(output) as archive:
                profile = json.loads(archive.read("instance.json"))
                self.assertEqual(profile["version"], "26.3")
                self.assertEqual(profile["loader"], {"type": "fabric", "version": "0.20.1"})
                self.assertIn("minecraft/options.txt", archive.namelist())
                self.assertFalse([n for n in archive.namelist() if n.endswith(".jar")])

    def test_metadata_overrides_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            pack = base / "profile"
            pack.mkdir()
            (pack / "instance.json").write_text(json.dumps({
                "name": "Test profile", "version": "1.21.1",
                "loader": {"type": "vanilla"},
            }), encoding="utf-8")
            output = base / "out.zip"
            builder.package(pack, output, "", "", "")
            with zipfile.ZipFile(output) as archive:
                profile = json.loads(archive.read("instance.json"))
            self.assertEqual(profile["name"], "Test profile")
            self.assertEqual(profile["version"], "1.21.1")
            self.assertEqual(profile["loader"], {"type": "vanilla"})

    def test_unsafe_zip_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            source = base / "bad.zip"
            with zipfile.ZipFile(source, "w") as archive:
                archive.writestr("../escape.txt", "x")
            with self.assertRaises(ValueError):
                builder.package(source, base / "out.zip", "26.3", "fabric", "0.20.1")


class TemplateCheckTests(unittest.TestCase):
    def test_matching_checksum_passes(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            template = base / "template.img.zst"
            template.write_bytes(b"complete image")
            digest = hashlib.sha256(b"complete image").hexdigest()
            (base / "template.img.zst.sha256").write_text(
                f"{digest}  template.img.zst\n", encoding="ascii")
            builder.verify_template(template)

    def test_mismatched_checksum_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            template = base / "template.img.zst"
            template.write_bytes(b"partial")
            (base / "template.img.zst.sha256").write_text(
                "0" * 64 + "  template.img.zst\n", encoding="ascii")
            with self.assertRaises(ValueError) as context:
                builder.verify_template(template)
            self.assertIn("incomplete or corrupted", str(context.exception))

    def test_missing_sidecar_is_allowed(self):
        with tempfile.TemporaryDirectory() as folder:
            template = Path(folder) / "template.img.zst"
            template.write_bytes(b"anything")
            builder.verify_template(template)

    def test_copy_bytes_reports_truncation(self):
        with self.assertRaises(ValueError) as context:
            builder.copy_bytes(io.BytesIO(b"abc"), io.BytesIO(), 10)
        self.assertIn("truncated", str(context.exception))

    def test_multiframe_zstd_is_read_completely(self):
        with tempfile.TemporaryDirectory() as folder:
            template = Path(folder) / "template.img.zst"
            compressor = zstd.ZstdCompressor()
            payload = b"first-frame" * 500 + b"second-frame" * 500
            split = len(payload) // 2
            template.write_bytes(
                compressor.compress(payload[:split]) + compressor.compress(payload[split:])
            )
            with contextlib.ExitStack() as stack:
                stream = builder.template_stream(template, stack)
                self.assertEqual(stream.read(), payload)


if __name__ == "__main__":
    unittest.main()
