#!/usr/bin/env python3
"""Hide the desktop-lyrics button in the media notification.

The notification builder (kt2.run in 13.1.0; kq2 in 13.0.0) adds a desktop-lyrics action — left of
the previous-track action — only when the
"show_notification_desktop_lyrics_button" MMKV setting is on, and it picks
the compact-view action indices from a second read of the same setting:
{1, 2, 3} (previous/play/next) when on, {0, 1, 2} when off. Deleting the
addAction call without fixing those indices leaves an out-of-range index.

Instead, force both reads to false and let the app's own setting-off path
run: no action is added and the {0, 1, 2} indices stay correct. No class
or method is added or removed. Apply this to the full-debug smali (before
make_lite.py strips .line directives).

Usage:
    remove_notification_desktop_lyrics_button.py KT2_SMALI OUTPUT_SMALI
"""

import argparse
from pathlib import Path

PATCHES = (
    (
        """    invoke-virtual {v3, v8, v10}, Lcom/tencent/mmkv/MMKV;->ԫ(Ljava/lang/String;Z)Z

    .line 393
    .line 394
    .line 395
    move-result v3
""",
        """    invoke-virtual {v3, v8, v10}, Lcom/tencent/mmkv/MMKV;->ԫ(Ljava/lang/String;Z)Z

    .line 393
    .line 394
    .line 395
    move-result v3
    const/4 v3, 0x0
""",
    ),
    (
        """    invoke-virtual {v1, v8, v10}, Lcom/tencent/mmkv/MMKV;->ԫ(Ljava/lang/String;Z)Z

    .line 680
    .line 681
    .line 682
    move-result v1
""",
        """    invoke-virtual {v1, v8, v10}, Lcom/tencent/mmkv/MMKV;->ԫ(Ljava/lang/String;Z)Z

    .line 680
    .line 681
    .line 682
    move-result v1
    const/4 v1, 0x0
""",
    ),
)


def hide_button(text):
    for old, new in PATCHES:
        if text.count(old) != 1:
            raise ValueError(
                f"Expected one desktop-lyrics setting read, found {text.count(old)}"
            )
        text = text.replace(old, new, 1)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    args.output.write_text(hide_button(args.input.read_text()))
    print(f"Hid the notification desktop-lyrics button: {args.output}")


if __name__ == "__main__":
    main()
