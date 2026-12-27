#!/usr/bin/env python3
"""Regression tests for trusted update metadata generation."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "create_update_metadata.py"


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.template = self.root / "template.json"
        self.apk = self.root / "target.apk"
        self.old = self.root / "old.apk"
        self.patch = self.root / "update.patch"
        self.output = self.root / "latest.json"
        self.template.write_text(json.dumps({
            "versionCode": 7,
            "versionName": "1.4.2-test",
            "changelog": ["test"]
        }), encoding="utf-8")
        self.apk.write_bytes(b"target apk bytes")
        self.old.write_bytes(b"old apk bytes")
        self.patch.write_bytes(b"patch bytes")

    def tearDown(self):
        self.temp.cleanup()

    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--template", str(self.template),
             "--target-apk", str(self.apk), "--apk-url",
             "https://github.com/example/repo/releases/download/v1.4.2/app.apk",
             "--output", str(self.output), *args],
            text=True, capture_output=True
        )

    def test_full_apk_metadata_contains_sha256_and_empty_patches(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(self.output.read_text(encoding="utf-8"))
        expected = hashlib.sha256(self.apk.read_bytes()).hexdigest()
        self.assertEqual(data["apkSha256"], expected)
        self.assertEqual(data["patches"], [])

    def test_delta_metadata_contains_all_hashes_and_versions(self):
        result = self.run_script(
            "--patch", str(self.patch),
            "--patch-url", "https://github.com/example/repo/releases/download/v1.4.2/update.patch",
            "--old-apk", str(self.old),
            "--from-version-code", "6"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(self.output.read_text(encoding="utf-8"))
        entry = data["patches"][0]
        self.assertEqual(entry["fromVersionCode"], 6)
        self.assertEqual(entry["toVersionCode"], 7)
        self.assertEqual(entry["oldApkSha256"], hashlib.sha256(self.old.read_bytes()).hexdigest())
        self.assertEqual(entry["targetApkSha256"], data["apkSha256"])
        self.assertEqual(entry["patchSha256"], hashlib.sha256(self.patch.read_bytes()).hexdigest())

    def test_partial_delta_arguments_are_rejected(self):
        result = self.run_script("--patch", str(self.patch))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires", result.stderr)

    def test_non_github_asset_url_is_rejected(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--template", str(self.template),
             "--target-apk", str(self.apk), "--apk-url", "https://example.com/app.apk",
             "--output", str(self.output)],
            text=True, capture_output=True
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GitHub HTTPS", result.stderr)

    def test_from_version_must_be_lower_than_target(self):
        result = self.run_script(
            "--patch", str(self.patch),
            "--patch-url", "https://github.com/example/repo/releases/download/v1.4.2/update.patch",
            "--old-apk", str(self.old),
            "--from-version-code", "7"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("lower than target", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
