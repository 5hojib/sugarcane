#!/usr/bin/env python3
"""Audit a translated Salt Player strings.xml against the upstream source.

Checks missing/extra keys, mismatched format placeholders, and remaining CJK
values. Exits nonzero when something needs attention.

Usage:
    check_translations.py UPSTREAM_STRINGS TRANSLATED_STRINGS [--allow-cjk KEY]
"""

import argparse
import re
import sys
from pathlib import Path

CJK = re.compile(r"[\u3400-\u9fff]")
PLACEHOLDER = re.compile(r"%(?:\d+\$)?[-#+ 0,(]*\d*(?:\.\d+)?[a-zA-Z%]")


def parse(path):
    text = Path(path).read_text()
    return dict(re.findall(r'<string name="([^"]+)"[^>]*>(.*?)</string>', text, re.S))


def placeholders(value):
    return sorted(item for item in PLACEHOLDER.findall(value) if item != "%%")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("translated", type=Path)
    parser.add_argument(
        "--allow-cjk", action="append", default=[],
        help="key whose CJK value is intentional (repeatable)",
    )
    args = parser.parse_args()
    upstream = parse(args.upstream)
    translated = parse(args.translated)
    problems = 0

    missing = [key for key in upstream if key not in translated]
    extra = [key for key in translated if key not in upstream]
    if missing:
        problems += len(missing)
        print("missing keys:", *missing, sep="\n  ")
    if extra:
        print("keys not in upstream:", *extra, sep="\n  ")

    for key, source in upstream.items():
        target = translated.get(key)
        if target is None:
            continue
        if placeholders(source) != placeholders(target):
            problems += 1
            print(
                f"placeholder mismatch {key}: "
                f"upstream {placeholders(source)} translated {placeholders(target)}"
            )

    remaining = [key for key, value in translated.items() if CJK.search(value)]
    for key in remaining:
        if key in args.allow_cjk:
            print(f"allowed CJK {key}")
        else:
            problems += 1
            print(f"remaining CJK {key}: {translated[key][:120]!r}")

    print(f"{len(upstream)} upstream keys, {len(translated)} translated keys, {problems} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
