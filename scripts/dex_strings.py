#!/usr/bin/env python3
"""Decrypt or scan the obfuscated string literals in Salt Player smali.

The decoder is the (J)Ljava/lang/String; method that multiplies by
0x62a9d9ed799705f5 (androidx/media3/y5 in 13.0.0, androidx/media3/ࠐ in
13.1.0); its four string pools come from its static initializer.

Usage:
    dex_strings.py DECODED_ROOT decrypt VALUE [VALUE ...]
    dex_strings.py DECODED_ROOT scan [SMALI_FILE ...]

VALUE is a const-wide literal such as -0x214d9c615d35. With no SMALI_FILE,
scan walks the whole decoded tree and prints every decryptable literal.
"""

import argparse
import re
import sys
from pathlib import Path

MASK64 = (1 << 64) - 1
CONST = re.compile(r"\s*const-wide(?:/32|/16)? ([vp]\d+), (-?0x[0-9a-fA-F]+)L?\s*(?:#.*)?$")
CALL = re.compile(
    r"\s*invoke-static \{([vp]\d+), ([vp]\d+)\}, "
    r"Landroidx/media3/[^;]+;->ޙ\(J\)Ljava/lang/String;"
)


def as64(value):
    return value & MASK64


def short(value):
    value &= 0xFFFF
    return value - 0x10000 if value & 0x8000 else value


def sh32(value):
    return value & 0xFFFFFFFF


def mix(value):
    """androidx/media3/b32;->ޕ(J)J"""
    value = as64(value)
    v2 = short(value & 0xFFFF)
    p = short((value >> 16) & 0xFFFF)
    p1 = short(v2 + p)
    p1 = short(sh32(p1 << 9) | (sh32(p1) >> 23))
    p1 = short(p1 + v2)
    p = short(p ^ v2)
    v0 = short(sh32(v2 << 13) | (sh32(v2) >> 19))
    v0 = short(v0 ^ p)
    v0 = short(v0 ^ sh32(p << 5))
    p = short(sh32(p << 10) | (sh32(p) >> 22))
    return as64((as64(p1) << 32) | (as64(p) << 16) | as64(v0))


def load_pools(decoder_smali):
    lines = Path(decoder_smali).read_text().splitlines()
    start = next(
        i for i, line in enumerate(lines)
        if line.startswith(".method static synthetic constructor <clinit>")
    )
    end = next(i for i in range(start, len(lines)) if lines[i].startswith(".end method"))
    pools = []
    for line in lines[start:end]:
        match = re.match(r'\s*const-string [vp]\d+, "(.*)"$', line)
        if match and len(match.group(1)) > 4000:
            raw = match.group(1)
            text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), raw)
            text = (
                text.replace(r"\n", "\n").replace(r"\t", "\t").replace(r"\r", "\r")
                .replace(r"\'", "'").replace(r"\"", '"').replace(r"\\", "\\")
            )
            pools.append(text)
    if len(pools) != 4:
        raise SystemExit(f"expected 4 string pools, found {len(pools)}")
    return pools


def find_decoder(root):
    root = Path(root)
    for path in sorted(root.glob("smali*/androidx/media3/*.smali")):
        if "0x62a9d9ed799705f5" in path.read_text(errors="ignore"):
            return path
    raise SystemExit(f"string decoder not found under {root}")


def decrypt(value, pools):
    p0 = as64(value)
    v0 = p0 & 0xFFFFFFFF
    v0 ^= v0 >> 0x21
    v0 = as64(v0 * 0x62A9D9ED799705F5)
    v0 ^= v0 >> 0x1C
    v0 = as64(v0 * as64(-0x34DB2F5A3773CA4D))
    v0 >>= 0x20
    v0 = mix(v0)
    v3 = (v0 >> 0x20) & 0xFFFF
    v0 = mix(v0)
    v7 = (v0 >> 0x10) & as64(-0x10000)
    p0 = (p0 >> 0x20) ^ v3 ^ v7
    p0 &= 0xFFFFFFFF
    v0 = mix(v0)
    v0 ^= ord(pools[p0 // 0x1FFF][p0 % 0x1FFF]) << 0x20
    length = (v0 >> 0x20) & 0xFFFF
    out = []
    for index in range(length):
        position = p0 + index + 1
        v0 = mix(v0)
        v0 ^= ord(pools[position // 0x1FFF][position % 0x1FFF]) << 0x20
        out.append(chr((v0 >> 0x20) & 0xFFFF))
    return "".join(out)


def scan(path, pools):
    registers = {}
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        match = CONST.match(line)
        if match:
            registers[match.group(1)] = int(match.group(2), 16)
            continue
        match = CALL.match(line)
        if match and match.group(1) in registers:
            try:
                text = decrypt(registers[match.group(1)], pools)
            except Exception as exc:
                text = f"<error {exc}>"
            print(f"{path}:{number} {match.group(1)} {text!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", type=Path, help="apktool-decoded root")
    parser.add_argument("action", choices=("decrypt", "scan"))
    parser.add_argument("values", nargs="*")
    parser.add_argument("--decoder-smali", type=Path, help="override y5.smali location")
    args = parser.parse_args()
    pools = load_pools(args.decoder_smali or find_decoder(args.root))
    if args.action == "decrypt":
        for value in args.values:
            print(f"{value} -> {decrypt(int(value, 0), pools)!r}")
    else:
        files = [Path(value) for value in args.values]
        if not files:
            files = sorted(args.root.glob("smali*/**/*.smali"))
        for path in files:
            scan(path, pools)


if __name__ == "__main__":
    main()
