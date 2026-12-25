# Sugarcane 13.1.0

English-localized and Sugarcane-branded rebuild of Salt Player, based on:

- Original APK: `13.1.0-2026122401-official-arm64-v8a.apk`
- SHA-256: `c2353bb3ba39495aaa7061607b12a314a5885e73a715fccde1af60d059566a46`

## Downloads

APK binaries are published in the
[v13.1.0-stable release](https://github.com/5hojib/sugarcane/releases/tag/v13.1.0-stable)
rather than stored on the default branch.

The package ID remains `com.salt.music`, and the public test signing key remains
unchanged, so this APK updates the previous stable English build without data
loss. Its version code (`2026122501`) is higher than the 13.0.0 build's
(`2026122313`), and it reports the version name `13.1.0-sugarcane` so the
installed build can be identified in the app's About screen.

| Release asset | Notes |
| --- | --- |
| `Sugarcane-13.1.0-2026122501-stable.apk` | Stable lite build (see below) with bundled Pro and Audiophile options locally available; player lyrics button/source text removed, notification desktop-lyrics button hidden |

SHA-256:

- Sugarcane stable build: `55c979825b99c52acf85a7deef1328475e43f52eb1877e76f3702f655c8c5a59`

`salt.keystore` remains in the source tree for reproducible rebuilds (alias
`salt`, store/key password `saltpass`). Treat it as a public test key.

## Startup validation fix

The first English rebuild installed successfully but was rejected when opened.
`AudioConfig.getCacheVersion()` in `lib/arm64-v8a/libexp82464.so` still returned
the original certificate's Android `Signature.hashCode()` (`0xba4870d3`), while
the rebuild's certificate hash is `0x64219e6c`. In 13.1.0 the library bytes
are unchanged from 13.0.0 (SHA-256
`6b9058ba43320403787fad9b46dca5f4fd9903cd20d7c5dd7918c6fe571e8d00`), but the
getter and the two constant-load instructions are at the same offsets
(`0x1a1c`/`0x1a24`) with the same expected upstream hash.

The startup-validation fix itself changes only the two native instructions that
load that expected value. It does not disable validation or change paid-feature
logic; the Sugarcane branding changes are documented separately below.

It uses the same package and signing key as the previous English build (with
the 13.1.0 version code), so **install it over that build to preserve app
data**. The signing key was published with the first rebuild; treat it as a
public test key, not a private or official developer credential.

## Local-feature availability

The Sugarcane APK initializes these three local configuration flags as enabled
when they are loaded:

- `salt_player_pro`
- `salt_player_pro_purchased_2`
- `audiophile_pack`

Their setters are also clamped on, so purchase refresh or a UI deactivation
action cannot switch the local availability flags off. This makes the bundled
Pro UI/effects and Audiophile Pack gates (including Morvanium and USB DAC
controls) locally available on fresh installs and upgrades.

The upstream primary DEX is exactly at the 65,536-method limit, so this patch
adds instructions only and never adds a method. It does **not** fabricate a
store receipt, account, server entitlement, or payment record, and it cannot
grant access to services enforced by a remote server. Feature settings remain
under user control: Morvanium auto-mix, USB exclusive output, reverse playback,
visual effects, and similar options are available but are not forcibly switched
on. Android permissions, device support, privacy consent, and hardware checks
are also unchanged.

## Lite build

The published APK is a lite build (15.07 MiB instead of 15.30 MiB):

- `.line` debug directives were stripped from the smali before assembly. The
  app behaves the same, but crash stack traces no longer contain source line
  numbers.

The Kuromoji IPADIC dictionaries are kept: removing them makes Japanese songs
crash with `Missing IPADIC resource` when the lyrics tokenizer initializes.

`scripts/make_lite.py` reproduces the line stripping (and can optionally drop
the AutoEQ catalog). The full-debug tree is kept separately, so the validation
tests still run against the unmodified smali.

## What changed

- Translated Chinese UI/format strings in `resources.arsc` to English: 936
  keys reused unchanged from the 12.9.0 English build, 10 re-translated after
  upstream wording changes, 411 new keys translated manually in 13.0.0, and
  31 further new keys translated manually in 13.1.0 (1,388 keys total; no
  13.0.0 values changed upstream).
- Rewrote 191 unique hardcoded Chinese string literals inside the DEX files
  (213 occurrences), reusing the previous English mapping plus one new
  literal. All of them are in the primary DEX in 13.1.0.
- Removed the `zh` resource/config locale directories, including the Compose
  `values-zh` asset, so Chinese locales fall back to the default English
  resources.
- Replaced Chinese legal text under `assets/src/zh-CN/` with English (the
  upstream text is unchanged since 12.9.0 apart from line endings).
- Cleaned Chinese values out of the `values-ug` (Uyghur) resource set, which
  previously contained untranslated Chinese (272 values in 13.0.0).
- Changed the launcher/app label to **Sugarcane** in every packaged locale.
- Replaced the Chinese-character lyrics icons (词) with a neutral music-note
  icon in the notification, player, and settings.
- Replaced human-facing Salt Player branding in resources, legal assets,
  hardcoded DEX strings, and native display text.
- Removed the lyrics-settings button and the lyrics-source text (e.g.
  "EMBEDDED") at the bottom of the player screen, and hid the desktop-lyrics
  button in the media notification (left of Previous) by forcing its
  show-setting off in the notification builder (see the build recipe below).

Preserved as-is: Japanese song titles, the Japanese language label, the
encrypted DEX string pools, shader source, and Chinese aliases/regexes used by
the lyric metadata parsers (translating those would stop Chinese-tagged lyric
files from parsing). The one remaining CJK resource value is a reverse-playback
example that quotes Japanese and Chinese song titles. Native-library text and
encrypted runtime strings were not comprehensively localized. Compatibility
identifiers, the package ID, signing certificate, format markers, and working
upstream URLs intentionally retain their original values.

## Known issues

Deleting the desktop-lyrics notification action outright caused crashes in
earlier attempts; this build hides it by forcing its show-setting off, which
keeps the compact-view indices correct. The stable build was not run through
an emulator launch, so the player and notification removals still benefit
from on-device confirmation.

## Verification

- `apksigner verify`: v2 and v3 signatures valid.
- `zipalign -c -p 4`: aligned.
- Apktool/baksmali re-decodes all DEX files of the final APK without errors.
- Resource strings: 1,388 keys, one remaining CJK value (the reverse-playback
  example with song titles); `values-ug` has no remaining CJK values.
- Five ARM64 regression tests execute the native hash getter with Unicorn,
  reproduce the previous certificate mismatch, and confirm the fixed getter
  matches the rebuild certificate while differing from other certificates.
- Five local-feature tests confirm the three availability flags are forced on
  at load, their setters cannot turn them off, the patch is reproducible from
  the pinned baseline, and no method is added or removed.
- Seven Sugarcane branding regression tests confirm the app label, visible
  string replacement, unchanged manifest and DEX class inventory, the 65,536
  method count, DEX 037 output, signing certificate, native startup validation,
  and native branding replacement.
- The primary DEX keeps `method_ids_size` at 65,536; upstream is DEX 035 and
  the apktool output is DEX 037 (supported by the app's minSdk 24).

**Limit:** the 13.1.0 rebuild was not run through an emulator launch (no
emulator or device was available in the build environment); the 12.6.0 base
build previously passed an Android 11 startup smoke test. Static APK checks
and CPU emulation separately verify the final payload and native validation
routine.

## Building from these sources

The English base, translation overrides, DEX literal map, and legal text are
checked into `data/`, so a rebuild does not depend on another machine's work
directory:

| File | Purpose |
| --- | --- |
| `data/english-12.9.0-strings.xml` | previous English resource baseline |
| `data/translations-13.0.0.json` | 411 new and 10 changed 13.0.0 translations |
| `data/translations-13.1.0.json` | 31 new 13.1.0 translations |
| `data/dex-literals-12.9.0.json` | Chinese → English hardcoded DEX literals |
| `data/dex-literals-13.1.0.json` | one new 13.1.0 DEX literal |
| `data/terms-12.9.0-en.txt` | English legal text |

Prerequisites: Java 17+, apktool 2.11.1, Android build-tools (`zipalign`,
`apksigner`), Python 3.10+, and `unicorn==2.1.4` for the tests.

Typical rebuild:

```sh
mkdir -p work
apktool d -f -o work/source 13.1.0-2026122401-official-arm64-v8a.apk
python3 scripts/prepare_source.py work

python3 scripts/enable_local_features.py \
  work/source/smali/androidx/media3/Ⴖ.smali work/source/smali/androidx/media3/q23.smali \
  work/Ⴖ.smali work/q23.smali
cp work/Ⴖ.smali work/source/smali/androidx/media3/Ⴖ.smali
cp work/q23.smali work/source/smali/androidx/media3/q23.smali

python3 scripts/fix_apk_validation.py \
  work/source/lib/arm64-v8a/libexp82464.so previous-signed.apk work/libexp82464.so
cp work/libexp82464.so work/source/lib/arm64-v8a/libexp82464.so

python3 scripts/rebrand_sugarcane.py work/source work/source/smali

# Drop the lyrics-settings button and the lyrics-source text at the bottom
# of the player screen, and hide the desktop-lyrics notification button
# (left of Previous) by forcing its show-setting off in the notification
# builder. Included in the stable build; omit both steps for a plain build.
python3 scripts/remove_lyrics_settings_button.py \
  work/source/smali/androidx/media3/ze2.smali work/ze2-no-lyrics-button.smali
cp work/ze2-no-lyrics-button.smali work/source/smali/androidx/media3/ze2.smali
python3 scripts/remove_notification_desktop_lyrics_button.py \
  work/source/smali/androidx/media3/kt2.smali work/kt2-no-desktop-lyrics.smali
cp work/kt2-no-desktop-lyrics.smali work/source/smali/androidx/media3/kt2.smali

cp -a work/source work/source-lite
python3 scripts/make_lite.py work/source-lite --strip-lines
SOURCE_DIR=source-lite scripts/build_apk.sh work Sugarcane-signed.apk
```

For future upstream versions, `scripts/check_translations.py` reports missing
keys, placeholder mismatches, and remaining CJK text, and
`scripts/dex_strings.py` decrypts the obfuscated DEX string pool constants used
to locate feature-flag keys.

## Automated APK releases

The **Release APK from URL** workflow publishes an APK without committing the
binary to the branch. Open **Actions → Release APK from URL → Run workflow** and
provide:

- an HTTPS APK URL;
- a new release tag;
- optionally, the expected SHA-256, release title, asset filename, and
  prerelease flag.

The workflow validates the URL and filename, checks that the download is a ZIP
containing `AndroidManifest.xml` and `classes.dex`, verifies the optional digest,
and uploads both the APK and `SHA256SUMS.txt` to a new GitHub Release.

Automation can also send a `repository_dispatch` event of type
`release-apk-from-url` with matching fields in `client_payload`.

### Reproduce the Sugarcane branding patch

After decoding the stable local-features APK resources and primary DEX, run:

```sh
python3 scripts/rebrand_sugarcane.py decoded-resources decoded-smali
```

Rebuild resources, reassemble the DEX files, package, align, and sign with the
same key. Then run `scripts/test_sugarcane_branding.py` against the base and
final artifacts.

### Reproduce the startup fix and tests

`scripts/fix_apk_validation.py` takes the original native library, a verified APK
signed with the rebuild key, and a new output-library path:

```sh
python3 scripts/fix_apk_validation.py libexp82464-original.so previous-english.apk libexp82464-fixed.so
```

Replace that library in the translated apktool working directory, rebuild,
zipalign, and sign with the **same** key. Then install `unicorn==2.1.4` in a
Python environment and run:

```sh
python3 scripts/test_apk_validation.py original.apk fixed-english.apk
```

### Reproduce the local-feature patch and tests

After apktool-decodes the standard translated APK, patch the settings class and
the purchase-state setter:

```sh
python3 scripts/enable_local_features.py \
  Ⴖ-original.smali q23-original.smali Ⴖ-patched.smali q23-patched.smali
```

Replace both classes in the disassembly tree, assemble `classes.dex`, rebuild,
zipalign, and sign with the same key. To test the patch (after installing
`unicorn==2.1.4`):

```sh
python3 scripts/test_local_features.py \
  Ⴖ-original.smali Ⴖ-patched.smali q23-original.smali q23-patched.smali
```

## Rebuild summary

1. `apktool d` (full decode, smali 3.0.9) of the upstream APK.
2. Merge/translate `res/values*/strings.xml` (1,388 keys: 1,357 carried over
   from 13.0.0 plus 31 new in 13.1.0; 272 Chinese `values-ug` fallbacks
   replaced with the English defaults, `values-zh` removed).
3. Patch 191 unique hardcoded DEX literals (213 occurrences) in the baksmali
   output, preserving the Japanese titles/label, encrypted string pools, and
   lyric-parser aliases. The local-feature and branding stages are then applied
   in sequence.
4. Make the lite tree (`make_lite.py --strip-lines`), then rebuild with
   apktool 2.11.1 (restoring the original 8-byte `classes100.dex` placeholder,
   which apktool otherwise fills with a duplicate of the primary DEX),
   `zipalign -p 4`, `apksigner` (v1 disabled, v2/v3 enabled).

## Install note

The APK cannot upgrade an official installation because its signing key differs.
Back up app data before uninstalling the official app. It updates the previous
English/local-features rebuild because the package and signing key are unchanged
(the 13.1.0 version code is higher than 13.0.0's).
