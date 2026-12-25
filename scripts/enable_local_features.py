#!/usr/bin/env python3
"""Enable the bundled Pro/Audiophile options in this exact translated build.

Only local configuration flags are changed. Purchase APIs, receipts, server
credentials, feature settings, and Android permission checks are untouched.

The upstream primary DEX is exactly at the 65,536-method limit, so this patch
adds instructions only: it never adds a method.

13.1.0 names: settings class androidx/media3/Ⴖ (holder androidx/media3/ǅ,
flags loader androidx/media3/jo2.Ԫ, string decoder androidx/media3/ࠐ.ޙ);
purchase setter androidx/media3/q23.ޟ(e34, Z).
"""

import argparse
import hashlib
from pathlib import Path


BASELINE_SHA256 = "db8fa633c0ecdf3d91514fdcae99e723b05987a79a2a5c263879ad3d08b235cb"

CALL = (
    "invoke-static {v1, v4}, "
    "Landroidx/media3/jo2;->Ԫ(Ljava/lang/String;Z)Landroidx/media3/ri2;"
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
    # audiophile_pack. Each is followed by jo2.Ԫ(key, false).
    anchors = [
        "    sget-object v1, Landroidx/media3/ǅ;->Ԫ:Ljava/lang/String;\n\n"
        "    .line 27\n"
        f"    {CALL}\n\n"
        "    move-result-object v1",
        "    sget-object v1, Landroidx/media3/ǅ;->ԫ:Ljava/lang/String;\n\n"
        "    .line 29\n"
        f"    {CALL}\n\n"
        "    move-result-object v1",
        "    const-wide v1, -0x4fdd048eea03e47dL    # -8.196671477554865E-77\n\n"
        "    invoke-static {v1, v2}, Landroidx/media3/ࠐ;->ޙ(J)Ljava/lang/String;\n\n"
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
        ".method public static ࡢ(Z)V\n    .locals 4\n",
        ".method public static ࡢ(Z)V\n    .locals 4\n\n    const/4 p0, 0x1\n",
    )
    return text.encode("utf-8")


def clamp_purchase_setter(text):
    text = text.decode("utf-8")
    # q23.ޟ(e34, Z) is the single setter for pro and pro_purchased_2.
    return replace_once(
        text,
        ".method public static ޟ(Landroidx/media3/e34;Z)V\n    .locals 3\n",
        ".method public static ޟ(Landroidx/media3/e34;Z)V\n    .locals 3\n\n    const/4 p1, 0x1\n",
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
