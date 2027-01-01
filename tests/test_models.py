"""Run entirely against temporary files. No network or model inference."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import download_models as downloads
import validate_model_files as validator


class AssetTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.path = self.base / "asset.pth"
        self.path.write_bytes(b"good")
        self.digest = hashlib.sha256(b"good").hexdigest()
        self.spec = dict(path=self.path.name, size_bytes=4, upstream={"sha256": self.digest},
                         source_url="https://example.invalid/test")
        self.entry = dict(self.spec, local_sha256=self.digest)

    def test_missing_directory(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing"):
            downloads.verify(self.base / "missing" / self.path.name, self.spec)

    def test_empty_and_truncated(self) -> None:
        for content in (b"", b"go"):
            self.path.write_bytes(content)
            with self.assertRaisesRegex(ValueError, "size"):
                downloads.verify(self.path, self.spec)

    def test_corrupt_same_size(self) -> None:
        self.path.write_bytes(b"evil")
        with self.assertRaisesRegex(ValueError, "upstream sha256 mismatch"):
            downloads.verify(self.path, self.spec)

    def test_local_checksum_mismatch(self) -> None:
        self.entry["local_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "local SHA-256 mismatch"):
            validator.inspect_asset(self.spec, self.entry, self.base)

    def test_git_blob_digest(self) -> None:
        self.spec["upstream"] = {"git_blob_sha1": hashlib.sha1(b"blob 4\0good").hexdigest()}
        self.assertEqual(downloads.verify(self.path, self.spec), self.digest)
        self.path.write_bytes(b"evil")
        with self.assertRaisesRegex(ValueError, "git_blob_sha1 mismatch"):
            downloads.verify(self.path, self.spec)

    def test_no_upstream_proof(self) -> None:
        self.spec["upstream"] = {}
        with self.assertRaisesRegex(ValueError, "no trusted"):
            downloads.verify(self.path, self.spec)

    def test_corrupt_config(self) -> None:
        path = self.base / "config.json"
        for content in ("{", "[]", '{"model":{}}'):
            path.write_text(content)
            with self.assertRaises((ValueError, KeyError)):
                validator.config(path)

    def test_offline_reuse(self) -> None:
        with patch.object(downloads, "MODELS", self.base), patch("subprocess.run") as run:
            result = downloads.acquire(self.spec, self.entry)
            run.assert_not_called()
            self.assertEqual(result["local_sha256"], self.digest)

    def test_bad_download_does_not_replace_file(self) -> None:
        self.path.write_bytes(b"old")
        def corrupt(args, **kwargs):
            Path(args[-2]).write_bytes(b"evil")
        with patch.object(downloads, "MODELS", self.base), patch("subprocess.run", corrupt):
            with self.assertRaisesRegex(ValueError, "mismatch"):
                downloads.acquire(self.spec, {})
        self.assertEqual(self.path.read_bytes(), b"old")

    def test_tampered_manifest_cannot_authorize_load(self) -> None:
        manifest = self.base / "manifest.json"
        self.path.write_bytes(b"evil")
        digest = hashlib.sha256(b"evil").hexdigest()
        manifest.write_text(json.dumps([dict(self.entry, upstream={"sha256": digest}, local_sha256=digest)]))
        with patch.multiple(validator, MANIFEST=manifest, MODELS=self.base, SOURCES=[self.spec]), \
                patch.object(validator, "compatibility") as load:
            report = validator.validate()
            self.assertFalse(report["passed"])
            self.assertEqual(report["files"][0]["integrity"], "failed")
            load.assert_not_called()
