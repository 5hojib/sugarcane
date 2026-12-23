#!/usr/bin/env python3
"""Remove the lyrics-settings button from the bottom of the player screen.

The button is the first child of the bottom Row in nz2's player-bottom
composable: a clickable icon (ic_player_lyrics) whose content description is
the "lyrics_settings" string and whose click sets a Boolean state that opens
the lyrics settings. It sits immediately before the lyrics-source text
(e.g. "EMBEDDED") above the progress bar. Its icon is drawn by nz2.ׯ().

Only that emission is removed; the surrounding Row and the source text stay,
and no class or method is added or removed. Apply this to the full-debug
smali (before make_lite.py strips .line directives).

Usage:
    remove_lyrics_settings_button.py NZ2_SMALI OUTPUT_SMALI
"""

import argparse
from pathlib import Path

BLOCK = """    .line 434
    invoke-static {v6, v1, v2, v11, v3}, Landroidx/media3/nz2;->ׯ(IJLandroidx/media3/ab0;Landroidx/media3/sl2;)V
"""


def remove_button(text):
    if text.count(BLOCK) != 1:
        raise ValueError(f"Expected one lyrics-settings button block, found {text.count(BLOCK)}")
    return text.replace(BLOCK, "", 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    args.output.write_text(remove_button(args.input.read_text()))
    print(f"Removed the lyrics-settings button: {args.output}")


if __name__ == "__main__":
    main()
