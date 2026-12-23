#!/usr/bin/env python3
"""Replace the Chinese-character lyrics icons with a neutral music-note icon.

The upstream drawables are literally the Chinese character 词 (some with a
checkmark). They read as untranslated text in an English build, especially in
the media notification actions.

Usage:
    fix_lyrics_icons.py DECODED_ROOT
"""

import argparse
import re
from pathlib import Path

NOTE = (
    "M12,3v10.55c-0.59,-0.34 -1.27,-0.55 -2,-0.55 -2.21,0 -4,1.79 -4,4"
    "s1.79,4 4,4 4,-1.79 4,-4V7h4V3h-6z"
)

# name -> (width, height, tint)
ICONS = {
    "ic_desktop_lyrics_open": ("25.0dip", "25.0dip", None),
    "ic_desktop_lyrics_v2": ("25.0dip", "25.0dip", None),
    "ic_hyper_os_desktop_lyrics": ("40.0dip", "40.0dip", None),
    "ic_hyper_os_desktop_lyrics_open": ("40.0dip", "40.0dip", None),
    "ic_player_lyrics": ("56.0dip", "56.0dip", None),
    "ic_settings_lyrics": ("24.0dip", "24.0dip", "#ff32c85a"),
    "ic_flyme_status_bar_lyrics": ("12.0dip", "12.0dip", None),
}


def vector(width, height, tint):
    tint_attr = f' android:tint="{tint}"' if tint else ""
    return f'''<?xml version="1.0" encoding="utf-8"?>
<vector android:height="{height}" android:width="{width}"{tint_attr} android:viewportWidth="24.0" android:viewportHeight="24.0"
  xmlns:android="http://schemas.android.com/apk/res/android">
    <path android:fillColor="#ff000000" android:pathData="{NOTE}" />
</vector>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="apktool-decoded root")
    args = parser.parse_args()
    drawable = args.root / "res/drawable"
    for name, (width, height, tint) in ICONS.items():
        path = drawable / f"{name}.xml"
        if not path.is_file():
            parser.error(f"missing drawable: {path}")
        path.write_text(vector(width, height, tint))
        print(f"replaced {path}")


if __name__ == "__main__":
    main()
