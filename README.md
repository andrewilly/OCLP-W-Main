# OpenCore-W

**Unofficial fork of [OpenCore Legacy Patcher](https://github.com/dortania/OpenCore-Legacy-Patcher)**

> [!CAUTION]
> OpenCore-W is an independent community fork. It is **not affiliated with, maintained by or endorsed by
> Dortania**. It is provided "as is", without warranty of any kind — use it at your own risk.
> For the official project, support and documentation, see
> [Dortania's OpenCore Legacy Patcher](https://github.com/dortania/OpenCore-Legacy-Patcher) and the
> [official documentation](https://dortania.github.io/OpenCore-Legacy-Patcher/).

## What this is

OpenCore-W starts from Dortania's OpenCore Legacy Patcher 3.0.0 line and follows its `main` branch,
keeping the upstream patch sets, payloads and documentation while adding a set of fixes and tooling
improvements developed locally.

Current line: **3.0.0+w9** — based on OpenCore Legacy Patcher `3.0.0-rc.6`, with merges of `dortania/main`
up to commit `9970665` (December 25, 2026). See [CHANGELOG.md](CHANGELOG.md) for the per-release details.

## What this fork adds

### Installer creation and downloads
- **Chunked macOS installer downloader** with per-chunk retry and resume.
- **KDK chainloading into the USB installer** looks for a local copy first (installed `.kdk`, local `.pkg`
  backups, local disk images) before falling back to the network, so an installer can be prepared offline.
- **The patcher checks for a locally available KDK before showing any download UI** (installed in
  `/Library/Developer/KDKs`, or restorable from a `.pkg` backup); the "Downloading…" frame appears only
  when a download is really needed.
- **KDKs for macOS 27 "Golden Gate" and newer are refused** with a clear message instead of attempting a
  pointless download (those releases require Apple Silicon).
- **Installer list shows the newest macOS release at the top** (the AppleDB catalogue is sorted oldest to
  newest) and tolerates entries without a release date.

### Kernel patches
- **`opencore_legacy_patcher/support/kernel_patch_check.py`** probes the booted system's kernel
  collections and verifies whether a byte-precise kernel patch (honouring OpenCore's `Find`/`Mask`
  semantics) can actually apply.
- If the byte-precise IOHIDFamily patch does not match the running kernel, the patcher automatically
  enables a **symbol-based variant** instead of silently shipping a no-op.

### Build and validation guards
- **`ci_tooling/check_components.py`** — compares OpenCore / PatcherSupportPkg / kext versions with upstream.
- **`ci_tooling/check_config.py`** — validates `config.plist` with OpenCore's own `ocvalidate`.
- **`ci_tooling/check_kernel_patches.py`** — reports whether the enabled kernel patches will apply,
  and which variant will be used.
- **`rebuild.sh`** — one-shot local build: payload image → PyInstaller → icons → ad-hoc signature.

### Payload handling and GUI robustness
- Payload disk image mounting **retries with progressive backoff** and cleans up partial mounts.
- **Stale payload images left behind by earlier sessions are detached before mounting.** A hung
  `hdiutil attach` could otherwise block "Build and Install OpenCore" indefinitely; mounts now have a
  timeout and are validated before use.
- Automatic patching **waits for the payloads to be ready** and aborts cleanly instead of writing inside
  the signed app bundle.
- Installer creation **no longer shows dialogs from a worker thread**, and restores the sleep settings on
  error.

Plus every upstream change up to `dortania/main` at `9970665`, including the rootless Wi-Fi setup,
the revised 3802 Metal patch set and PatcherSupportPkg 2.0.14.

## Credits and attribution

> This product includes software developed by Dortania and OpenCore Legacy Patcher contributors.

- **Dortania — OpenCore Legacy Patcher** (Dhinak G, Mykola Grymalyuk and contributors) — the project this
  fork is derived from: <https://github.com/dortania/OpenCore-Legacy-Patcher>
- **BridgePatcher** (Albert Steinhof and contributors) — <https://github.com/bridgepatcher/BridgePatcher>:
  the payload-mount retry and guards, the macOS 27 KDK guard, the installer list ordering and the
  installer-creation fixes were ported from their work.
- **OCLP-CustoMac** (kgp-macPro) — <https://github.com/kgp-macPro/OCLP-CustoMac>: comparison and
  inspiration for several improvements.
- **Acidanthera** — OpenCorePkg, Lilu, WhateverGreen, AppleALC and the other kexts bundled by OCLP:
  <https://github.com/acidanthera>
- **Dortania** — PatcherSupportPkg, KdkSupportPkg, MetallibSupportPkg and the build repository.
- **AppleDB** — the macOS installer catalogue used by the "Create macOS Installer" flow:
  <https://github.com/appledb-project>

Thanks to everyone who contributes to these projects.

## Component versions

OpenCore **1.0.7** (1.0.8 is excluded: known boot regression), PatcherSupportPkg **2.0.14** and the
upstream kext set. The exact versions live in `opencore_legacy_patcher/constants.py`.

## Supported systems

macOS Tahoe (26.x) on legacy Macs, as supported by OpenCore Legacy Patcher 3.0.0.
macOS 27 "Golden Gate" and newer are **not** supported: Apple dropped Intel Macs in those releases.

## Building from source

Requirements: macOS, Python 3.11 and the packages listed in `requirements.txt`.

```bash
python3.11 -m pip install -r requirements.txt
bash rebuild.sh
```

`rebuild.sh` rebuilds the payload image, runs PyInstaller, embeds the app icons and re-signs the bundle
ad-hoc; the result is `dist/OpenCore-W.app`.
Individual steps can be skipped with `--skip-components`, `--skip-config-check`, `--skip-kernel-check`.

## License

See [LICENSE.txt](LICENSE.txt). Redistribution and use are permitted under its terms, which require
keeping the copyright notice and the acknowledgement above, and prohibit using the names
"OpenCore Legacy Patcher", "Dortania", "Dhinak G" or "Mykola Grymalyuk" to endorse derived products.

## Links

- Upstream project: <https://github.com/dortania/OpenCore-Legacy-Patcher>
- Upstream documentation: <https://dortania.github.io/OpenCore-Legacy-Patcher/>
- Upstream releases: <https://github.com/dortania/OpenCore-Legacy-Patcher/releases>
- Fork changelog: [CHANGELOG.md](CHANGELOG.md)
