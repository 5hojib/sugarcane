# Sugarcane 12.9.0

English-localized and Sugarcane-branded rebuild of Salt Player, based on:

- Original APK: `12.9.0-2026121004-official-arm64-v8a.apk`
- SHA-256: `46de8ba326a6fb8356a19a5b9fccaa4ff68611655b200a2604ae3f216f54fbf8`

## Downloads

APK binaries are published in the
[v12.9.0-stable release](https://github.com/5hojib/sugarcane/releases/tag/v12.9.0-stable)
rather than stored on the default branch.

The package ID remains `com.salt.music`, and the public test signing key remains
unchanged, so this APK updates the previous stable English build without data
loss. Its version code (`2026121004`) is higher than the 12.6.0 build's
(`2026110201`).

| Release asset | Notes |
| --- | --- |
| [`Sugarcane-12.9.0-2026121004-stable.apk`](https://github.com/5hojib/sugarcane/releases/download/v12.9.0-stable/Sugarcane-12.9.0-2026121004-stable.apk) | Stable build with bundled Pro and Audiophile options locally available |

SHA-256:

- Sugarcane stable build: `3a43417a6be2b09735a1cb6fbfcf0743165fdd4f08024dc29903c9f294206ad2`

`salt.keystore` remains in the source tree for reproducible rebuilds (alias
`salt`, store/key password `saltpass`). Treat it as a public test key.

## Startup validation fix

The first English rebuild installed successfully but was rejected when opened.
`AudioConfig.getCacheVersion()` in `lib/arm64-v8a/libexp82464.so` still returned
the original certificate's Android `Signature.hashCode()` (`0xba4870d3`), while
the rebuild's certificate hash is `0x64219e6c`. In 12.9.0 the library bytes
changed (a new build ID; SHA-256
`0ab41b04ec73aa65dbc2f4d2469d12cf726f05fd8bef1312fbb401cb71dd0de9`), but the
getter and the two constant-load instructions are at the same offsets with the
same expected upstream hash.

The startup-validation fix itself changes only the two native instructions that
load that expected value. It does not disable validation or change paid-feature
logic; the Sugarcane branding changes are documented separately below.

It uses the same package and signing key as the previous English build (with
the 12.9.0 version code), so **install it over that build to preserve app
data**. The signing key was published with the first rebuild; treat it as a
public test key, not a private or official developer credential.

## Local-feature availability

The Sugarcane APK initializes these three local configuration flags as enabled
before the app loads them:

- `salt_player_pro`
- `salt_player_pro_purchased_2`
- `audiophile_pack`

Their setters also clamp the values to `true`, so purchase refresh or a UI
deactivation action cannot switch the local availability flags off. This makes
the bundled Pro UI/effects and Audiophile Pack gates (including Morvanium and
USB DAC controls) locally available on fresh installs and upgrades.

This does **not** fabricate a store receipt, account, server entitlement, or
payment record, and it cannot grant access to services enforced by a remote
server. Feature settings remain under user control: Morvanium auto-mix, USB
exclusive output, reverse playback, visual effects, and similar options are
available but are not forcibly switched on. Android permissions, device support,
privacy consent, and hardware checks are also unchanged.

## What changed

- Translated Chinese UI/format strings in `resources.arsc` to English (886 keys
  reused from the 12.6.0 English build, two Honor strings re-translated after
  upstream wording changes, and 75 new keys translated manually in 12.9.0).
- Rewrote hardcoded Chinese string literals inside `classes.dex`, `classes2.dex`,
  and `classes3.dex` (340 unique literals, 379 occurrences; in 12.9.0 all of them
  are in the primary DEX).
- Removed the `zh` resource/config locale directories, including the Compose
  `values-zh` asset, so Chinese locales fall back to the default English
  resources.
- Replaced Chinese legal text under `assets/src/zh-CN/` with English (the upstream
  text is unchanged since 12.6.0).
- Cleaned Chinese values out of the `values-ug` (Uyghur) resource set, which
  previously contained untranslated Chinese (280 values in 12.9.0).
- Changed the launcher/app label to **Sugarcane** in every packaged locale.
- Replaced human-facing Salt Player branding in resources, legal assets,
  hardcoded DEX strings, and native display text.

Preserved as-is: Japanese song titles, the Japanese language label, and three
encrypted DEX string pools. Native-library text and encrypted runtime strings
were not comprehensively localized; the earlier plaintext scans did not cover
them. Compatibility identifiers, the package ID, signing certificate, format
markers, and working upstream URLs intentionally retain their original values.

## Verification

- `apksigner verify`: v2 and v3 signatures valid.
- `zipalign -c -p 4`: aligned.
- Apktool/baksmali re-decodes all DEX files of the final APK without errors.
- Plaintext resource/asset and DEX scans found no untranslated Chinese in the
  scanned text, excluding the preserved Japanese text and encrypted pools (the
  only remaining CJK literals are the two Japanese song titles, the Japanese
  language label, and the three encrypted pools).
- Seven ARM64 regression tests execute the native hash getter with Unicorn,
  reproduce the previous certificate mismatch, and confirm the fixed getter
  matches the rebuild certificate while differing from other certificates.
- Native regression checks confirm the certificate getter still matches the
  rebuild certificate after the branding-only native text update.
- Eight local-feature tests confirm the three availability flags initialize to
  true on fresh installs and upgrades, cannot be disabled through their setters,
  and do not alter unrelated preferences or consent values.
- Eight Sugarcane branding regression tests confirm the app label, visible-string
  replacement, unchanged package manifest and secondary DEX files, local-feature
  defaults, DEX 037 format (preserved from upstream by the apktool assembly),
  signing certificate, and native startup validation.
- Stage payload checks confirm the startup fix changes only
  `lib/arm64-v8a/libexp82464.so`, the local-feature patch changes only
  `classes.dex`, and the branding patch changes only `classes.dex`,
  `resources.arsc`, the native library, and the legal assets.

**Limit:** the 12.9.0 rebuild was not run through an emulator launch (no
emulator or device was available in the build environment); the 12.6.0 base
build previously passed an Android 11 startup smoke test. Static APK checks
and CPU emulation separately verify the final payload and native validation
routine.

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
zipalign, and sign with the **same** key. Then install `unicorn==2.1.4` in a Python
environment and run:

```sh
python3 scripts/test_apk_validation.py original.apk fixed-english.apk previous-english.apk
```

### Reproduce the local-feature patch and tests

After apktool-decodes the standard translated APK, patch its exact
`androidx/media3/ō.smali` baseline (class `Landroidx/media3/ō;`, keys in
`Landroidx/media3/ම;`, AppConfig setters `ފ`/`ދ`/`ޏ`) and reassemble it:

```sh
python3 scripts/enable_local_features.py AppConfig-original.smali AppConfig-patched.smali
```

Replace the class in the disassembly tree with the patched output, assemble
`classes.dex`, rebuild, zipalign, and sign with the same key. To test the rebuilt
variant (after installing `unicorn==2.1.4`):

```sh
python3 scripts/test_local_features.py \
  fixed-english.apk local-features.apk \
  AppConfig-original.smali AppConfig-redecoded-from-local-features.smali
```

## Rebuild summary

1. `apktool d` (full decode, smali 3.0.9) of the upstream APK.
2. Merge/translate `res/values*/strings.xml` (961 keys: 886 reused from the
   12.6.0 English build, 2 re-translated after upstream wording changes, 75 new
   keys translated manually; 280 Chinese `values-ug` fallbacks replaced with the
   English defaults, `values-zh` removed).
3. Patch 340 unique hardcoded DEX literals (379 occurrences) in the baksmali
   output, preserving the Japanese titles/label and the encrypted string pools.
   The local-feature and branding stages are then applied in sequence as
   described above, rebuilding and signing an intermediate APK at each stage.
4. Rebuild with apktool 2.11.1 (restoring the original 8-byte `classes100.dex`
   placeholder, which apktool otherwise fills with a duplicate of the primary
   DEX), `zipalign -p 4`, `apksigner` (v1 disabled, v2/v3 enabled).

## Install note

The APK cannot upgrade an official installation because its signing key differs.
Back up app data before uninstalling the official app. It updates the previous
English/local-features rebuild because the package and signing key are unchanged
(the 12.9.0 version code is higher than 12.6.0's).
