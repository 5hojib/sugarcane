#!/usr/bin/env python3
"""Remove optional weight from an apktool-decoded Salt Player tree.

Usage:
    make_lite.py DECODED_ROOT [--strip-lines] [--remove-japanese-dictionary]
                             [--remove-autoeq]

--strip-lines removes .line debug directives from smali. Functionality is
unchanged, but stack traces lose source line numbers.
--remove-japanese-dictionary drops the Kuromoji IPADIC data. This breaks
Japanese lyric processing: the tokenizer throws "Missing IPADIC resource"
when it initializes, so only use it if Japanese support is not needed.
--remove-autoeq drops the AutoEQ headphone correction catalog.
"""

import argparse
import re
from pathlib import Path

LINE = re.compile(r"(?m)^[ \t]*\.line .*\n")


def tree_size(path):
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def strip_lines(root):
    files = removed = 0
    for directory in sorted(root.glob("smali*")):
        if not directory.is_dir():
            continue
        for path in directory.rglob("*.smali"):
            text = path.read_text()
            patched, count = LINE.subn("", text)
            if count:
                path.write_text(patched)
                files += 1
                removed += count
    print(f"stripped {removed} .line directives from {files} files")


def remove(path, label):
    if not path.exists():
        print(f"{label}: not present")
        return
    size = tree_size(path)
    import shutil
    shutil.rmtree(path)
    print(f"removed {label}: {path} ({size / 1024 / 1024:.2f} MB uncompressed)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="apktool-decoded root")
    parser.add_argument("--strip-lines", action="store_true")
    parser.add_argument("--remove-japanese-dictionary", action="store_true")
    parser.add_argument("--remove-autoeq", action="store_true")
    args = parser.parse_args()
    if not (args.root / "apktool.yml").is_file():
        parser.error(f"{args.root} is not an apktool-decoded tree")
    if args.strip_lines:
        strip_lines(args.root)
    if args.remove_japanese_dictionary:
        print("warning: removing IPADIC breaks Japanese lyric processing")
        remove(args.root / "unknown/com/atilika/kuromoji/ipadic", "Japanese dictionary")
    if args.remove_autoeq:
        remove(args.root / "assets/autoeq", "AutoEQ catalog")


if __name__ == "__main__":
    main()
