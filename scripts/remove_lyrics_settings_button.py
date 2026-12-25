#!/usr/bin/env python3
"""Remove the lyrics-settings button and lyrics-source text from the player.

At the bottom of the player screen, ze2's player-bottom composable (nz2 in 13.0.0) draws a
Row whose first child is a clickable icon (ic_player_lyrics, content
description "lyrics_settings", click opens the lyrics settings) and whose
second child is the lyrics-source text (e.g. "EMBEDDED"). This removes both
emissions; the Row and everything below it (progress, transport controls)
stay, and no class or method is added or removed. Apply this to the
full-debug smali (before make_lite.py strips .line directives).

Usage:
    remove_lyrics_settings_button.py ZE2_SMALI OUTPUT_SMALI
"""

import argparse
from pathlib import Path

BLOCKS = (
    # Lyrics-settings icon button (ze2.އ emission, 13.1.0 name for nz2.ׯ).
    """    .line 433
    invoke-static {v4, v1, v2, v11, v3}, Landroidx/media3/ze2;->އ(IJLandroidx/media3/uc0;Landroidx/media3/uo2;)V
""",
    # Lyrics-source text (Text emission, args v8..v30).
    """    .line 509
    invoke-static/range {v8 .. v30}, Landroidx/media3/dm5;->Ϳ(Ljava/lang/String;Landroidx/media3/uo2;JJLandroidx/media3/v80;Landroidx/media3/x70;JLandroidx/media3/mu5;Landroidx/media3/ht5;JIZIILandroidx/media3/jz5;Landroidx/media3/uc0;III)V
""",
)


def remove_button(text):
    for block in BLOCKS:
        if text.count(block) != 1:
            raise ValueError(f"Expected one lyrics button/text block, found {text.count(block)}")
        text = text.replace(block, "", 1)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    args.output.write_text(remove_button(args.input.read_text()))
    print(f"Removed the lyrics-settings button and source text: {args.output}")


if __name__ == "__main__":
    main()
