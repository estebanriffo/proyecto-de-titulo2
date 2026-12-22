"""Integridad y confinamiento de la instalación nueva de plantillas."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools.godot_bundle import install, pack, selected_files, sha256


class GodotBundleTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "source"
        self.target = self.root / "target"
        self.archive = self.root / "bundle.zip"
        versions = {version: {"directory": "aprendo-" + version,
                             "files": {"index.wasm": sha256(version.encode())}}
                    for version in ("1.0.2", "1.1.13")}
        self.registry = {"default_version": "1.0.2", "visual_version": "1.1.13",
                         "templates": {kind: versions for kind in ("elegir", "ordenar")}}
        for name in selected_files(self.registry):
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(path.parent.name.removeprefix("aprendo-").encode())

    def make_bundle(self):
        pack(self.registry, self.source, self.archive)

    def rewrite(self, entries):
        with zipfile.ZipFile(self.archive, "w") as output:
            for name, data in entries:
                output.writestr(name, data)
        self.archive.with_suffix(".json").write_text(json.dumps({
            "archive_sha256": sha256(self.archive.read_bytes())}), encoding="utf-8")

    def test_installation_and_repeat_preserve_files(self):
        self.make_bundle()
        self.assertEqual(install(self.registry, self.archive, self.target), 2)
        self.assertEqual(install(self.registry, self.archive, self.target), 2)
        for name in selected_files(self.registry):
            self.assertEqual((self.target / name).read_bytes(), (self.source / name).read_bytes())

    def test_pack_is_deterministic_and_omits_other_private_files(self):
        (self.source / "secret.env").write_text("never include", encoding="utf-8")
        self.make_bundle()
        original = self.archive.read_bytes()
        self.make_bundle()
        self.assertEqual(original, self.archive.read_bytes())
        with zipfile.ZipFile(self.archive) as source:
            self.assertNotIn("secret.env", source.namelist())

    def test_pack_rejects_modified_original(self):
        (self.source / next(iter(selected_files(self.registry)))).write_bytes(b"modified")
        with self.assertRaises(ValueError):
            self.make_bundle()

    def test_archive_digest_mismatch_rejected_before_writing(self):
        self.make_bundle()
        with self.archive.open("ab") as output:
            output.write(b"changed")
        with self.assertRaises(ValueError):
            install(self.registry, self.archive, self.target)
        self.assertFalse(self.target.exists())

    def test_unauthorized_path_rejected(self):
        self.rewrite([("../outside.txt", b"bad")])
        with self.assertRaises(ValueError):
            install(self.registry, self.archive, self.target)
        self.assertFalse((self.root / "outside.txt").exists())

    def test_incomplete_bundle_rejected(self):
        self.rewrite([])
        with self.assertRaises(ValueError):
            install(self.registry, self.archive, self.target)

    def test_content_mismatch_rejected_even_with_matching_zip_hash(self):
        self.rewrite([(name, b"changed") for name in selected_files(self.registry)])
        with self.assertRaises(ValueError):
            install(self.registry, self.archive, self.target)
        self.assertFalse(self.target.exists())

    def test_existing_different_version_is_not_overwritten(self):
        self.make_bundle()
        name = next(iter(selected_files(self.registry)))
        path = self.target / name
        path.parent.mkdir(parents=True)
        path.write_bytes(b"preserve")
        with self.assertRaises(ValueError):
            install(self.registry, self.archive, self.target)
        self.assertEqual(path.read_bytes(), b"preserve")

    def test_registry_traversal_rejected(self):
        self.registry["templates"]["elegir"]["1.0.2"]["directory"] = "../outside"
        with self.assertRaises(ValueError):
            selected_files(self.registry)


if __name__ == "__main__":
    unittest.main()
