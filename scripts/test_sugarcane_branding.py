#!/usr/bin/env python3
"""Regression tests for the final Sugarcane-branded 13.0.0 APK.

Requires unicorn==2.1.4 and five arguments:
BASE_APK FINAL_APK BASE_DECODED_ROOT DECODED_ROOT FINAL_SMALI_ROOT
"""

import hashlib
import re
import struct
import sys
import unittest
import zipfile
from pathlib import Path

from fix_apk_validation import LIBRARY_ENTRY, apk_certificate, signature_hash
from test_apk_validation import native_certificate_hash


REBUILD_CERT_SHA256 = "4bab3eab905799803a77f5ea77cf3772958f37a8970ca929190dc0fb8754d258"

ALLOWED_INTERNAL_BRANDING = (
    "SaltPlayerPro",
    "Salt Player Channel Id",
    "SALT PLAYER AUDIOFX V4",
    "github.com/Moriafly/SaltPlayerSource",
    "t.me/saltplayerupdate",
)

TEXT_SUFFIXES = {
    ".css", ".htm", ".html", ".js", ".json", ".md", ".properties", ".txt", ".xml",
}


class SugarcaneBrandingTests(unittest.TestCase):
    def test_app_label_is_sugarcane_in_every_packaged_locale(self) -> None:
        string_files = list((DECODED_ROOT / "res").glob("values*/strings.xml"))
        labels = []
        for path in string_files:
            for line in path.read_text().splitlines():
                if 'name="app_name"' in line:
                    labels.append((path, line.strip()))
        self.assertTrue(labels)
        for path, label in labels:
            self.assertEqual(label, '<string name="app_name">Sugarcane</string>', path)

    def test_human_facing_branding_is_removed(self) -> None:
        forbidden = ("Salt Player", "Salt player", "salt player")
        for directory_name in ("res", "assets"):
            directory = DECODED_ROOT / directory_name
            for path in directory.rglob("*"):
                if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
                    continue
                text = path.read_text(errors="replace")
                self.assertFalse(any(value in text for value in forbidden), path)

        for path in FINAL_SMALI_ROOT.rglob("*.smali"):
            for line in path.read_text().splitlines():
                if "const-string " not in line:
                    continue
                if any(value in line for value in ALLOWED_INTERNAL_BRANDING):
                    continue
                self.assertFalse(any(value in line for value in forbidden), path)

    def test_package_manifest_and_dex_inventory_are_unchanged(self) -> None:
        self.assertEqual(
            (BASE_DECODED_ROOT / "AndroidManifest.xml").read_bytes(),
            (DECODED_ROOT / "AndroidManifest.xml").read_bytes(),
        )
        for dex in ("smali", "smali_classes2", "smali_classes3", "smali_classes100"):
            before = {
                path.relative_to(BASE_DECODED_ROOT / dex)
                for path in (BASE_DECODED_ROOT / dex).rglob("*.smali")
            }
            after = {
                path.relative_to(DECODED_ROOT / dex)
                for path in (DECODED_ROOT / dex).rglob("*.smali")
            }
            self.assertEqual(before, after, dex)
        with zipfile.ZipFile(FINAL_APK) as archive:
            self.assertEqual(archive.read("classes100.dex"), b"dex\n035\x00")
            self.assertIsNone(archive.testzip())

    def test_primary_dex_fits_the_method_limit(self) -> None:
        with zipfile.ZipFile(FINAL_APK) as archive:
            final = archive.read("classes.dex")
        self.assertEqual(final[:8], b"dex\n037\x00")
        self.assertEqual(struct.unpack_from("<I", final, 0x58)[0], 65536)

    def test_version_is_13_0_0(self) -> None:
        metadata = (DECODED_ROOT / "apktool.yml").read_text()
        version_code = int(re.search(r"versionCode: (\d+)", metadata).group(1))
        self.assertGreater(version_code, 2026121004)
        self.assertIn("versionName: 13.0.0-sugarcane", metadata)

    def test_signing_key_and_native_startup_check_are_preserved(self) -> None:
        certificate = apk_certificate(FINAL_APK)
        self.assertEqual(hashlib.sha256(certificate).hexdigest(), REBUILD_CERT_SHA256)
        with zipfile.ZipFile(FINAL_APK) as archive:
            library = archive.read(LIBRARY_ENTRY)
        self.assertEqual(native_certificate_hash(library), signature_hash(certificate))

    def test_native_visible_brand_is_replaced_without_resizing_library(self) -> None:
        with zipfile.ZipFile(BASE_APK) as before, zipfile.ZipFile(FINAL_APK) as after:
            original = before.read(LIBRARY_ENTRY)
            final = after.read(LIBRARY_ENTRY)
        self.assertEqual(len(original), len(final))
        self.assertGreater(original.count(b"Salt Player"), 0)
        self.assertEqual(final.count(b"Salt Player"), 0)
        self.assertEqual(final.count(b"Sugarcane  "), original.count(b"Salt Player"))


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(
            "Usage: test_sugarcane_branding.py BASE_APK FINAL_APK "
            "BASE_DECODED_ROOT DECODED_ROOT FINAL_SMALI_ROOT"
        )
    (
        BASE_APK,
        FINAL_APK,
        BASE_DECODED_ROOT,
        DECODED_ROOT,
        FINAL_SMALI_ROOT,
    ) = map(Path, sys.argv[1:])
    unittest.main(argv=[sys.argv[0]], verbosity=2)
