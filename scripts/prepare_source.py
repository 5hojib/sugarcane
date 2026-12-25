#!/usr/bin/env python3
"""Prepare an apktool-decoded Salt Player tree with English resources and DEX literals.

Usage:
    python3 scripts/prepare_source.py WORKDIR [--source-dir source]

WORKDIR must contain an apktool decode of the upstream APK. The English base,
translation overrides, DEX literal mapping, and legal text are read from data/.
"""

import argparse
import hashlib
import json
import pathlib
import re
import shutil

REPO = pathlib.Path(__file__).resolve().parent.parent
DATA = REPO / "data"
CJK = re.compile(r"[\u3400-\u9fff]")


def parse_raw(path):
    text = pathlib.Path(path).read_text()
    return dict(re.findall(r'<string name="([^"]+)"[^>]*>(.*?)</string>', text, re.S))


def xml_escape(value):
    value = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    value = value.replace('"', '\\"')
    value = value.replace("'", "\\'")
    return value.replace("\n", "\\n").replace("\t", "\\t")


def unbrand(value):
    return value.replace("SUGARCANE", "SALT PLAYER").replace("Sugarcane", "Salt Player")


def translate_strings_xml(path, mapping):
    text = path.read_text()
    seen = set()

    def repl(match):
        name = match.group(1)
        if name in mapping:
            seen.add(name)
            return f'<string name="{name}"{match.group(2)}>{mapping[name]}</string>'
        return match.group(0)

    path.write_text(
        re.sub(r'<string name="([^"]+)"([^>]*)>(.*?)</string>', repl, text, flags=re.S)
    )
    return seen


def normalize_surrogates(value):
    try:
        return value.encode("utf-16", "surrogatepass").decode("utf-16")
    except Exception:
        return value


def decode_literal(raw):
    inner = raw[1:-1]
    inner = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), inner)
    inner = (
        inner.replace(r"\n", "\n").replace(r"\t", "\t").replace(r"\r", "\r")
        .replace(r"\'", "'").replace(r"\"", '"').replace(r"\\", "\\")
    )
    return normalize_surrogates(inner)


def encode_literal(value):
    value = normalize_surrogates(value)
    out = '"'
    for char in value:
        code = ord(char)
        if char == '"':
            out += '\\"'
        elif char == "\\":
            out += "\\\\"
        elif char == "\n":
            out += "\\n"
        elif char == "\t":
            out += "\\t"
        elif char == "\r":
            out += "\\r"
        elif 32 <= code < 127:
            out += char
        elif code > 0xFFFF:
            code -= 0x10000
            out += f"\\u{0xD800 + (code >> 10):04x}\\u{0xDC00 + (code & 0x3FF):04x}"
        else:
            out += f"\\u{code:04x}"
    return out + '"'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workdir", type=pathlib.Path)
    parser.add_argument("--source-dir", default="source", help="decoded apktool directory name")
    args = parser.parse_args()
    src = args.workdir / args.source_dir
    if not (src / "res/values/strings.xml").is_file():
        parser.error(f"{src} is not an apktool-decoded Salt Player tree")

    english = {k: unbrand(v) for k, v in parse_raw(DATA / "english-12.9.0-strings.xml").items()}
    translations = json.loads((DATA / "translations-13.0.0.json").read_text())
    translations.update(json.loads((DATA / "translations-13.1.0.json").read_text()))
    for key, value in translations.items():
        english[key] = xml_escape(value)

    seen = translate_strings_xml(src / "res/values/strings.xml", english)
    print("default strings replaced:", len(seen))
    remaining = [(k, v) for k, v in parse_raw(src / "res/values/strings.xml").items() if CJK.search(v)]
    print("default remaining CJK:", len(remaining))
    for key, value in remaining:
        print("  REMAIN", key, repr(value[:160]))

    # values-ug: CJK values -> English default
    ug_path = src / "res/values-ug/strings.xml"
    defaults = parse_raw(src / "res/values/strings.xml")
    ug_map = {}
    cjk_ug = 0
    if ug_path.is_file():
        for key, value in parse_raw(ug_path).items():
            if CJK.search(value):
                cjk_ug += 1
                if key in defaults:
                    ug_map[key] = defaults[key]
                else:
                    print("UG CJK no default!", key, value[:80])
        translate_strings_xml(ug_path, ug_map)
    print("ug CJK values replaced:", cjk_ug)
    if ug_path.is_file():
        print("ug remaining CJK:", sum(1 for v in parse_raw(ug_path).values() if CJK.search(v)))

    # remove Chinese locale overrides
    zhdir = src / "res/values-zh"
    if zhdir.exists():
        shutil.rmtree(zhdir)
        print("removed res/values-zh")
    compose_zh = (
        src / "assets/composeResources/com.moriafly.salt.ui.generated.resources/values-zh"
    )
    if compose_zh.exists():
        shutil.rmtree(compose_zh)
        print("removed compose values-zh")

    # legal terms (English, unbranded until the branding stage)
    terms = unbrand((DATA / "terms-12.9.0-en.txt").read_text())
    (src / "assets/src/en/terms_of_use_for_software.txt").write_text(terms)
    (src / "assets/src/zh-CN/terms_of_use_for_software.txt").write_text(terms)
    print("terms written", len(terms))

    # DEX literals
    pairs = json.loads((DATA / "dex-literals-12.9.0.json").read_text())
    pairs.update(json.loads((DATA / "dex-literals-13.1.0.json").read_text()))
    pairs = {normalize_surrogates(k): normalize_surrogates(v) for k, v in pairs.items()}
    pairs["椒盐音乐 Salt Player"] = "Salt Player"
    print("dex pairs total", len(pairs))

    total = 0
    unmatched = {}
    for sub in ("smali", "smali_classes2", "smali_classes3"):
        for path in sorted((src / sub).rglob("*.smali")):
            original = path.read_text()

            def repl_lit(match, path=path):
                nonlocal total
                raw = match.group(0)
                value = decode_literal(raw)
                if value in pairs:
                    total += 1
                    return encode_literal(pairs[value])
                if CJK.search(value):
                    unmatched.setdefault(value, []).append(str(path.relative_to(src)))
                return raw

            patched = re.sub(r'"(?:[^"\\]|\\.)*"', repl_lit, original)
            if patched != original:
                path.write_text(patched)
    print("dex literals replaced:", total)
    print("unmatched CJK unique:", len(unmatched))
    for value, locations in unmatched.items():
        print(f"  UNMATCHED len={len(value)} loc={locations[0]} :: {value[:100]!r}")

    settings = src / "smali/androidx/media3/Ⴖ.smali"
    if settings.is_file():
        digest = hashlib.sha256(settings.read_bytes()).hexdigest()
        print("Settings class sha after preparation:", digest)


if __name__ == "__main__":
    main()
