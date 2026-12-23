#!/usr/bin/env bash
set -euo pipefail
# Build, align, and sign a prepared apktool tree.
#
# usage: scripts/build_apk.sh WORKDIR [OUTPUT_APK]
#
# WORKDIR must contain the decoded tree in WORKDIR/source. Set APKTOOL_JAR to
# use `java -jar "$APKTOOL_JAR"`; otherwise the `apktool` command is used.

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKDIR="${1:?usage: build_apk.sh WORKDIR [OUTPUT_APK]}"
OUT="${2:-$WORKDIR/Sugarcane-signed.apk}"
SOURCE_DIR="${SOURCE_DIR:-source}"

cd "$WORKDIR"
if [[ -n "${APKTOOL_JAR:-}" ]]; then
  APKTOOL=(java -jar "$APKTOOL_JAR")
else
  APKTOOL=(apktool)
fi

"${APKTOOL[@]}" b -f -o stage-unsigned.apk "$SOURCE_DIR"
python3 - << 'PY'
import zipfile
src = 'stage-unsigned.apk'
dst = 'stage-fixed100.apk'
placeholder = b'dex\n035\x00'
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, 'w') as zout:
    for item in zin.infolist():
        data = placeholder if item.filename == 'classes100.dex' else zin.read(item.filename)
        zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
        zi.compress_type = item.compress_type
        zi.external_attr = item.external_attr
        zi.internal_attr = item.internal_attr
        zi.create_system = item.create_system
        zout.writestr(zi, data)
print('classes100 fixed')
PY
rm -f stage-aligned.apk
zipalign -f -p 4 stage-fixed100.apk stage-aligned.apk
zipalign -c -p 4 stage-aligned.apk
apksigner sign --ks "$REPO/salt.keystore" --ks-key-alias salt \
  --ks-pass pass:saltpass --key-pass pass:saltpass \
  --v1-signing-enabled false --v2-signing-enabled true --v3-signing-enabled true \
  --out "$OUT" stage-aligned.apk
apksigner verify --print-certs "$OUT" | head -n 4
sha256sum "$OUT"
