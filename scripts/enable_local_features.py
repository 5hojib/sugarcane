#!/usr/bin/env python3
"""Enable the bundled Pro/Audiophile options in this exact translated build.

Only local configuration flags are changed. Purchase APIs, receipts, server
credentials, feature settings, and Android permission checks are untouched.

The upstream primary DEX is exactly at the 65,536-method limit, so this patch
adds instructions only: it never adds a method.
"""

import argparse
import hashlib
from pathlib import Path


BASELINE_SHA256 = "27e6ae5b561f75db820b78d3a3fddab2f30423b71c2e1bc33623fdf4b866f4be"

CALL = (
    "invoke-static {v1, v4}, "
    "Landroidx/media3/hl2;->Ԫ(Ljava/lang/String;Z)Landroidx/media3/fw;"
)
FORCED = (
    "const/4 v4, 0x1\n\n"
    f"    {CALL}\n\n"
    "    move-result-object v1\n\n"
    "    const/4 v4, 0x0"
)


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one patch anchor, found {text.count(old)}: {old[:80]!r}")
    return text.replace(old, new, 1)


def enable_local_features(original):
    if hashlib.sha256(original).hexdigest() != BASELINE_SHA256:
        raise ValueError("Unexpected settings baseline; refusing to patch another build")
    text = original.decode("utf-8")
    # The three availability entries: salt_player_pro, salt_player_pro_purchased_2,
    # audiophile_pack. Each is followed by hl2.Ԫ(key, false).
    anchors = [
        "    sget-object v1, Landroidx/media3/ܛ;->Ԫ:Ljava/lang/String;\n\n"
        "    .line 27\n"
        f"    {CALL}\n\n"
        "    move-result-object v1",
        "    sget-object v1, Landroidx/media3/ܛ;->ԫ:Ljava/lang/String;\n\n"
        "    .line 29\n"
        f"    {CALL}\n\n"
        "    move-result-object v1",
        "    const-wide v1, -0x40d39c615d35L\n\n"
        "    invoke-static {v1, v2}, Landroidx/media3/y5;->ޙ(J)Ljava/lang/String;\n\n"
        "    move-result-object v1\n\n"
        f"    {CALL}\n\n"
        "    move-result-object v1",
    ]
    for anchor in anchors:
        text = replace_once(
            text,
            anchor,
            anchor.replace(
                f"    {CALL}\n\n    move-result-object v1", f"    {FORCED}"
            ),
        )

    # Clamp the audiophile setter on.
    text = replace_once(
        text,
        ".method public static ࡠ(Z)V\n    .locals 4\n",
        ".method public static ࡠ(Z)V\n    .locals 4\n\n    const/4 p0, 0x1\n",
    )
    return text.encode("utf-8")


def clamp_purchase_setter(text):
    text = text.decode("utf-8")
    # u41.ޠ(uz3, Z) is the single setter for pro and pro_purchased_2.
    return replace_once(
        text,
        ".method public static ޠ(Landroidx/media3/uz3;Z)V\n    .locals 3\n",
        ".method public static ޠ(Landroidx/media3/uz3;Z)V\n    .locals 3\n\n    const/4 p1, 0x1\n",
    ).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("settings_smali", type=Path)
    parser.add_argument("purchase_setter_smali", type=Path)
    parser.add_argument("output_settings", type=Path)
    parser.add_argument("output_purchase_setter", type=Path)
    args = parser.parse_args()
    for out in (args.output_settings, args.output_purchase_setter):
        if out.exists():
            parser.error(f"Output already exists: {out}")
    args.output_settings.write_bytes(enable_local_features(args.settings_smali.read_bytes()))
    args.output_purchase_setter.write_bytes(
        clamp_purchase_setter(args.purchase_setter_smali.read_bytes())
    )
    print(f"Patched local availability defaults: {args.output_settings}")
    print(f"Patched purchase setter: {args.output_purchase_setter}")


if __name__ == "__main__":
    main()
