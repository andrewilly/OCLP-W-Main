<div align="center">

<img src="docs/images/OC-W.png" alt="OpenCore-W" width="160" />

# OpenCore-W

**An independent community fork of [OpenCore Legacy Patcher](https://github.com/dortania/OpenCore-Legacy-Patcher)**

Bringing macOS 26 Tahoe to Macs Apple no longer supports — with a focus on reliability and verifiable patches.

[![Version](https://img.shields.io/badge/version-3.0.0%2Bw9-blue)](CHANGELOG.md)
[![License](https://img.shields.io/badge/license-BSD--3--Clause%20%2B%20attribution-lightgrey)](LICENSE.txt)
[![Platform](https://img.shields.io/badge/platform-macOS%2026%20Tahoe-black)](https://github.com/dortania/OpenCore-Legacy-Patcher)
[![Upstream](https://img.shields.io/badge/upstream-dortania%2FOpenCore--Legacy--Patcher-orange)](https://github.com/dortania/OpenCore-Legacy-Patcher)

</div>

---

> [!CAUTION]
> **Unofficial fork.** OpenCore-W is an independent community project. It is **not affiliated with,
> maintained by or endorsed by Dortania**. It is provided "as is", without warranty of any kind — use
> it at your own risk, and keep a backup of your data.
> For the official project, support and documentation, see
> [Dortania's OpenCore Legacy Patcher](https://github.com/dortania/OpenCore-Legacy-Patcher) and the
> [official documentation](https://dortania.github.io/OpenCore-Legacy-Patcher/).

---

## What is OpenCore-W?

OpenCore-W starts from Dortania's OpenCore Legacy Patcher 3.0.0 line and follows its `main` branch. It
keeps the upstream patch sets, payloads and documentation, and adds a set of fixes and tooling
improvements developed locally.

The goal is not to replace upstream, but to make the parts that fail *quietly* — a kernel patch that
does not match, a missing Kernel Debug Kit, a payload image that refuses to mount — either **work** or
**say so out loud**.

**Current line:** `3.0.0+w9` — based on OpenCore Legacy Patcher `3.0.0-rc.6`, with merges of
`dortania/main` up to [`9970665`](https://github.com/dortania/OpenCore-Legacy-Patcher/commit/9970665)
(December 25, 2026).

## Highlights

### Kernel patches you can trust

OpenCore kernel patches that use `Find`/`Mask` never fail loudly: if the bytes do not match, the patch
is silently skipped — and the protection it was meant to provide is simply gone.

OpenCore-W checks whether the byte-precise IOHIDFamily patch actually matches the kernel that is
booting (`opencore_legacy_patcher/support/kernel_patch_check.py`):

- the kernel collections are searched with full support for OpenCore's `Mask` semantics (bit set = must
  match, bit clear = wildcard);
- if the byte pattern is not found, a **symbol-based variant** is enabled automatically instead of
  shipping a no-op;
- the same check runs before every build (`ci_tooling/check_kernel_patches.py`, step `0c` of
  `rebuild.sh`) and prints exactly which variant will be used.

### Local-first Kernel Debug Kit handling

- The patcher looks for a usable KDK **before** showing any download UI: installed in
  `/Library/Developer/KDKs`, or restorable from a local `.pkg` backup.
- The "Downloading…" frame appears only when a download is really required.
- When building an installer USB, the KDK chainload also prefers local copies — an installed `.kdk`,
  local `.pkg` backups, local disk images — so an offline installer can be prepared.
- KDKs for macOS 27 "Golden Gate" and newer are refused with a clear message: those releases require
  Apple Silicon, so downloading one would only waste time.

### Installer creation and downloads

- **Chunked macOS installer downloader** with per-chunk retry and resume.
- **Installer list shows the newest macOS release at the top** — the AppleDB catalogue is sorted oldest
  to newest, which makes it easy to pick an outdated macOS by mistake — and tolerates entries without
  a release date instead of failing the whole list.
- Installer creation no longer shows dialogs from a worker thread, and restores the sleep settings on
  error.

### Payload handling that does not hang

- Payload disk image mounting **retries with progressive backoff**.
- **Stale payload images left behind by an earlier session are detached before mounting.** A hung
  `hdiutil attach` on an already-attached image used to block "Build and Install OpenCore" forever; it
  now has a timeout, and a mount is only considered good after it has been validated.
- Automatic patching waits for the payloads to be ready and aborts cleanly, instead of writing inside
  the signed app bundle (which breaks the signature and triggers repeated password prompts).

### Build and validation guards

| Script | Purpose |
| --- | --- |
| `ci_tooling/check_components.py` | Compares OpenCore / PatcherSupportPkg / kext versions against upstream |
| `ci_tooling/check_config.py` | Validates `config.plist` with OpenCore's own `ocvalidate` |
| `ci_tooling/check_kernel_patches.py` | Reports whether the enabled kernel patches will apply, and which variant is used |
| `rebuild.sh` | One-shot local build: payload image → PyInstaller → icons → ad-hoc signature |

## How it compares to upstream

As of OpenCore Legacy Patcher `3.0.0-rc.6`:

| Area | Upstream OCLP | OpenCore-W |
| --- | --- | --- |
| Byte-precise kernel patches | Applied as shipped; no match means no patch, silently | Probed against the booted kernel, with a symbol-based fallback |
| KDK availability check | Download UI shown before the local state is known | Local KDK (installed or backup) detected first; no network when it is present |
| Installer KDK chainload | Downloads from the network | Local-first, falls back to the network |
| macOS 27+ KDKs | Attempted | Refused with an explicit message |
| Payload image mount | Single attempt | Retry + backoff, stale-image cleanup, timeout, validation |
| Installer list order | Oldest first (AppleDB order) | Newest first, preselected |
| Build guards | — | Component, config and kernel-patch checks integrated in `rebuild.sh` |

Everything else — patch sets, payloads, documentation — is upstream's work, and it is where most of the
credit belongs. See [CHANGELOG.md](CHANGELOG.md) for the full, per-release list of fork changes.

## Component versions

| Component | Version |
| --- | --- |
| OpenCore | **1.0.7** (1.0.8 is excluded: known boot regression) |
| PatcherSupportPkg | **2.0.14** |
| Kexts | upstream set, tracked in `opencore_legacy_patcher/constants.py` |

## Supported systems

macOS Tahoe (26.x) on legacy Macs, to the extent that OpenCore Legacy Patcher 3.0.0 supports them.
CURRENTLY TESTED ON: **MacBookPro9,2** (MacBook Pro 13", mid-2012), macOS 26.7.x.

macOS 27 "Golden Gate" and newer are **not** supported: Apple dropped Intel Macs in those releases.

> [!NOTE]
> A clean install of macOS Tahoe from a USB installer is not possible on Macs whose GPU driver was
> removed from the installer environment (for example Intel HD 4000): the installer cannot initialise
> the display. Use *System Settings → Software Update* for updates, or install to a second APFS volume
> from a running system. This is an upstream limitation, not something this fork changes.

## Building from source

Requirements: macOS, Python 3.11 and the packages in [`requirements.txt`](requirements.txt).

```bash
python3.11 -m pip install -r requirements.txt
bash rebuild.sh
```

`rebuild.sh` rebuilds the payload image, runs PyInstaller, embeds the app icons and re-signs the bundle
ad-hoc. The result is `dist/OpenCore-W.app`.

Individual steps can be skipped with `--skip-components`, `--skip-config-check` and
`--skip-kernel-check`.

### Prebuilt release

See [Releases](https://github.com/andrewilly/OCLP-W-Main/releases/latest) for the latest packages:

- `OpenCore-Patcher.pkg` — installer (app + privileged helper + payloads)
- `OpenCore-Patcher-Uninstaller.pkg` — uninstaller

The packages are **ad-hoc signed** (no Developer ID, not notarized): on first launch macOS will ask for
confirmation — right-click the app → **Open**, or run:

```bash
xattr -dr com.apple.quarantine "/Applications/OpenCore-W.app"
```

## Repository layout

| Path | Contents |
| --- | --- |
| `opencore_legacy_patcher/` | The patcher application: EFI builder, system volume patching, GUI, support libraries |
| `payloads/` | Kexts, OpenCore binaries, USB maps, configuration template and icons |
| `ci_tooling/` | Build, packaging and validation tooling (including the guard scripts above) |
| `docs/` | Upstream documentation sources |
| `CHANGELOG.md` | Fork changelog, release by release |
| `rebuild.sh` | Local build script |

## Credits and attribution

> This product includes software developed by Dortania and OpenCore Legacy Patcher contributors.

- **Dortania — OpenCore Legacy Patcher** (Dhinak G, Mykola Grymalyuk and contributors) — the project
  this fork is derived from: <https://github.com/dortania/OpenCore-Legacy-Patcher>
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

## License

See [LICENSE.txt](LICENSE.txt). Redistribution and use are permitted under its terms, which require
keeping the copyright notice and the acknowledgement above, and prohibit using the names
"OpenCore Legacy Patcher", "Dortania", "Dhinak G" or "Mykola Grymalyuk" to endorse derived products.

## Links

- Upstream project: <https://github.com/dortania/OpenCore-Legacy-Patcher>
- Upstream documentation: <https://dortania.github.io/OpenCore-Legacy-Patcher/>
- Upstream releases: <https://github.com/dortania/OpenCore-Legacy-Patcher/releases>
- Fork changelog: [CHANGELOG.md](CHANGELOG.md)
