"""
check_components.py: Verifica componenti aggiornati prima di una build.

Mostra un report (versione attuale -> ultima disponibile) per:
  - OpenCorePkg (acidanthera/OpenCorePkg, releases/latest)
  - PatcherSupportPkg (dortania, releases/latest)
  - kext Acidanthera (catalogo CI dortania/build-repo)

Poi, solo su conferma, applica gli aggiornamenti usando le funzioni di
ci_tooling/build_modules/version_check.py (che aggiornano constants.py e i payloads).

Uso:
    python3.11 ci_tooling/check_components.py            # report + conferma interattiva
    python3.11 ci_tooling/check_components.py --check-only
    python3.11 ci_tooling/check_components.py --yes      # applica senza chiedere

Exit code: 0 se tutto ok (anche senza rete: il chiamante prosegue la build),
           1 solo in caso di errore imprevisto.
"""

import sys
import json
import argparse
import urllib.request
import urllib.error

from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from packaging.version import Version, InvalidVersion

from ci_tooling.build_modules import version_check as vc


def _fetch_json(url: str, timeout: int = 15):
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as e:
        print(f"  [!] Impossibile contattare {url}: {e}")
        return None


# Componenti volutamente bloccati a una versione massima (regressioni note).
# OpenCore 1.0.8: su MacBookPro9,2 provoca panic USB all'avvio
# (page fault in IOUSBHostHIDDevice::start); 1.0.7 avvia correttamente.
OPENCORE_PINNED_MAX = "1.0.7"


def _is_newer(latest: str, current: str) -> bool:
    try:
        return Version(latest) > Version(current)
    except (InvalidVersion, TypeError):
        return False


def collect_report() -> tuple[list, bool]:
    """
    Ritorna (righe_report, rete_disponibile)
    """

    from opencore_legacy_patcher import constants
    c = constants.Constants()

    rows = []
    network_ok = True

    # --- OpenCorePkg (con pin di sicurezza) ---
    data = _fetch_json(vc.GITHUB_API_OPENCRCORE)
    if data is None:
        network_ok = False
        rows.append(("OpenCorePkg", c.opencore_version, "?", False))
    else:
        latest = (data.get("tag_name") or "").lstrip("v")
        # Bloccato se la release disponibile supera la versione massima consentita
        blocked = _is_newer(latest, OPENCORE_PINNED_MAX) and _is_newer(latest, c.opencore_version)
        rows.append((
            "OpenCorePkg",
            c.opencore_version,
            f"{latest} (bloccato: regressione nota)" if blocked else latest,
            False if blocked else _is_newer(latest, c.opencore_version),
        ))

    # --- PatcherSupportPkg ---
    data = _fetch_json(vc.GITHUB_API_PATCHER_SUPPORT)
    if data is None:
        network_ok = False
        rows.append(("PatcherSupportPkg", c.patcher_support_pkg_version, "?", False))
    else:
        latest = (data.get("tag_name") or "").lstrip("v")
        rows.append(("PatcherSupportPkg", c.patcher_support_pkg_version, latest or "?", _is_newer(latest, c.patcher_support_pkg_version)))

    # --- kext Acidanthera (catalogo CI Dortania) ---
    catalog = _fetch_json(vc.DORTANIA_BUILDS_URL)
    if catalog is None:
        network_ok = False
    else:
        for attr_name, (_, kext_name, asset_suffix) in vc.KEXT_MAP.items():
            if asset_suffix == "-Navi-RELEASE.zip":
                continue  # variante custom, non confrontabile con le release
            product = vc.KEXT_TO_PRODUCT.get(kext_name)
            if not product or product not in catalog:
                continue
            latest = vc._find_latest_release(catalog[product].get("versions", []))
            if not latest:
                continue
            tag = latest["version"].lstrip("v")
            current = getattr(c, attr_name, "")
            rows.append((kext_name, current, tag, _is_newer(tag, current)))

    return rows, network_ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica componenti aggiornati prima della build")
    parser.add_argument("--check-only", action="store_true", help="mostra solo il report, non applica nulla")
    parser.add_argument("--yes", action="store_true", help="applica senza chiedere conferma")
    args = parser.parse_args()

    print("=== Verifica componenti (OpenCore / PatcherSupportPkg / kext) ===")

    try:
        rows, network_ok = collect_report()
    except Exception as e:
        print(f"  [!] Errore imprevisto durante la verifica: {e}")
        return 1

    stale = [r for r in rows if r[3]]

    width = max((len(r[0]) for r in rows), default=10)
    for name, current, latest, is_stale in rows:
        marker = "  <-- aggiornabile" if is_stale else ""
        print(f"  {name.ljust(width)}  {current}  ->  {latest}{marker}")

    if not network_ok:
        print("  [!] Rete non disponibile: verifica parziale, proseguo senza aggiornare")
        return 0

    if not stale:
        print("  Tutti i componenti sono aggiornati")
        return 0

    print(f"  {len(stale)} componente/i aggiornabile/i")

    if args.check_only:
        print("  --check-only: nessuna modifica applicata")
        return 0

    apply_now = args.yes
    if not apply_now:
        if not sys.stdin.isatty():
            print("  Nessun terminale interattivo: non applico (usa --yes per applicare)")
            return 0
        answer = input("  Applicare gli aggiornamenti? [s/N] ").strip().lower()
        apply_now = answer in ("s", "si", "y", "yes")

    if not apply_now:
        print("  Aggiornamenti NON applicati")
        return 0

    print("  Applico gli aggiornamenti...")
    try:
        vc.check_opencore()
        vc.check_patcher_support_pkg()
        vc.check_kexts()
    except Exception as e:
        print(f"  [!] Errore durante l'applicazione: {e}")
        return 1

    print("  Fatto: constants.py e payloads aggiornati")
    return 0


if __name__ == "__main__":
    sys.exit(main())
