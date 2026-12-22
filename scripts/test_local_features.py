#!/usr/bin/env python3
"""Test the 13.0.0 local-defaults patch.

The upstream primary DEX is exactly at the 65,536-method limit, so the patch
must add instructions only. This interprets the changed methods as text and
checks that nothing else moved.

Usage: test_local_features.py BASE_CONFIG FEATURE_CONFIG BASE_SETTER FEATURE_SETTER
"""

import re
import sys
import unittest
from pathlib import Path

from enable_local_features import CALL, clamp_purchase_setter, enable_local_features


def methods(text):
    return {
        declaration.split()[-1]: body
        for declaration, body in re.findall(
            r"^\.method ([^\n]+)\n(.*?)^\.end method", text, re.M | re.S
        )
    }


def instructions(body):
    return [
        line.strip() for line in body.splitlines()
        if line.strip() and not line.strip().startswith((".", "#", ":"))
    ]


class LocalFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_bytes = BASE_CONFIG.read_bytes()
        cls.patched_bytes = FEATURE_CONFIG.read_bytes()
        cls.original = methods(BASE_CONFIG.read_text())
        cls.patched = methods(FEATURE_CONFIG.read_text())
        cls.original_setter = methods(BASE_SETTER.read_text())
        cls.patched_setter = methods(FEATURE_SETTER.read_text())

    def test_patch_is_reproducible_from_the_pinned_baseline(self):
        self.assertEqual(enable_local_features(self.original_bytes), self.patched_bytes)
        self.assertEqual(
            clamp_purchase_setter(BASE_SETTER.read_bytes()), FEATURE_SETTER.read_bytes()
        )

    def test_no_method_is_added_or_removed(self):
        # method_ids_size is already 65,536 in the upstream classes.dex.
        self.assertEqual(set(self.patched), set(self.original))
        self.assertEqual(set(self.patched_setter), set(self.original_setter))

    def test_only_the_availability_methods_change(self):
        changed = {name for name in self.original if self.original[name] != self.patched[name]}
        self.assertEqual(changed, {"<clinit>()V", "ࡠ(Z)V"})
        changed = {
            name for name in self.original_setter
            if self.original_setter[name] != self.patched_setter[name]
        }
        self.assertEqual(changed, {"ޠ(Landroidx/media3/uz3;Z)V"})

    def test_three_flags_are_forced_true_when_loaded(self):
        before = instructions(self.original["<clinit>()V"])
        after = instructions(self.patched["<clinit>()V"])
        self.assertEqual(after.count(CALL), before.count(CALL))
        self.assertEqual(after.count("const/4 v4, 0x1") - before.count("const/4 v4, 0x1"), 3)
        self.assertEqual(after.count("const/4 v4, 0x0") - before.count("const/4 v4, 0x0"), 3)
        forced = [
            index for index, line in enumerate(after)
            if line == CALL and index > 0 and after[index - 1] == "const/4 v4, 0x1"
        ]
        self.assertEqual(len(forced), 3)
        for index in forced:
            self.assertEqual(after[index + 1], "move-result-object v1")
            self.assertEqual(after[index + 2], "const/4 v4, 0x0")

    def test_deactivation_cannot_turn_the_flags_off(self):
        self.assertEqual(instructions(self.patched["ࡠ(Z)V"])[0], "const/4 p0, 0x1")
        self.assertEqual(
            instructions(self.patched_setter["ޠ(Landroidx/media3/uz3;Z)V"])[0],
            "const/4 p1, 0x1",
        )


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(
            "Usage: test_local_features.py BASE_CONFIG FEATURE_CONFIG "
            "BASE_SETTER FEATURE_SETTER"
        )
    BASE_CONFIG, FEATURE_CONFIG, BASE_SETTER, FEATURE_SETTER = map(Path, sys.argv[1:])
    unittest.main(argv=[sys.argv[0]], verbosity=2)
