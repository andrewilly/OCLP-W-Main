import re
import sys
import json
import urllib.request
import urllib.error

from pathlib import Path
from packaging.version import Version


GITHUB_API_OPENCRCORE = "https://api.github.com/repos/acidanthera/OpenCorePkg/releases/latest"
GITHUB_API_PATCHER_SUPPORT = "https://api.github.com/repos/dortania/PatcherSupportPkg/releases/latest"

CONSTANTS_FILE = Path(__file__).parent.parent.parent / "opencore_legacy_patcher" / "constants.py"


def _fetch_latest_release(api_url: str) -> dict | None:
    try:
        req = urllib.request.Request(api_url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as e:
        print(f"  Impossibile contattare GitHub API: {e}")
        return None


def _update_constants_value(key: str, new_value: str) -> bool:
    content = CONSTANTS_FILE.read_text()
    pattern = rf'(self\.{key}:.*?str\s*=\s*)"[^"]*"'
    if not re.search(pattern, content):
        print(f"  Chiave '{key}' non trovata in constants.py")
        return False
    content = re.sub(pattern, rf'\1"{new_value}"', content)
    CONSTANTS_FILE.write_text(content)
    return True


def check_opencore() -> bool:
    from opencore_legacy_patcher.constants import OCLP_NVRAM_UUID
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    from opencore_legacy_patcher import constants

    current = constants.Constants().opencore_version
    print(f"OpenCore: versione attuale {current}")

    data = _fetch_latest_release(GITHUB_API_OPENCRCORE)
    if data is None:
        return False

    latest = data.get("tag_name", "").lstrip("v")
    if not latest:
        print("  Impossibile determinare l'ultima versione")
        return False

    print(f"  Ultima release GitHub: {latest}")

    try:
        if Version(latest) <= Version(current):
            print("  Già all'ultima versione")
            return False
    except Exception:
        print(f"  Versione non confrontabile: {latest}")
        return False

    print(f"  Nuova versione disponibile! Aggiorno a {latest}")
    _update_constants_value("opencore_version", latest)

    update_script = Path(__file__).parent.parent.parent / "payloads" / "OpenCore" / "Update-OpenCore.command"
    if not update_script.exists():
        print("  Script Update-OpenCore.command non trovato")
        return False

    import subprocess
    result = subprocess.run([sys.executable, str(update_script)], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  Errore durante l'aggiornamento: {result.stderr}")
        return False

    print(f"  OpenCore aggiornato a {latest}")
    return True


def check_patcher_support_pkg() -> bool:
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    from opencore_legacy_patcher import constants

    current = constants.Constants().patcher_support_pkg_version
    print(f"PatcherSupportPkg: versione attuale {current}")

    data = _fetch_latest_release(GITHUB_API_PATCHER_SUPPORT)
    if data is None:
        return False

    latest = data.get("tag_name", "").lstrip("v")
    if not latest:
        print("  Impossibile determinare l'ultima versione")
        return False

    print(f"  Ultima release GitHub: {latest}")

    try:
        if Version(latest) <= Version(current):
            print("  Già all'ultima versione")
            return False
    except Exception:
        return False

    print(f"  Nuova versione disponibile! Aggiorno a {latest}")

    if _update_constants_value("patcher_support_pkg_version", latest):
        from .disk_images import GenerateDiskImages
        print("  Scarico nuove Universal-Binaries...")
        gen = GenerateDiskImages(reset_dmg_cache=True)
        gen._delete_extra_binaries()
        gen._download_resources()
        print(f"  PatcherSupportPkg aggiornato a {latest}")
        return True

    return False


# Mappatura manuale completa: nome attributo → (repo GitHub, nome kext, suffisso asset)
KEXT_MAP: dict[str, tuple[str, str, str]] = {
    "lilu_version":              ("acidanthera/Lilu",              "Lilu",              "-RELEASE.zip"),
    "whatevergreen_version":     ("acidanthera/WhateverGreen",     "WhateverGreen",     "-RELEASE.zip"),
    "whatevergreen_navi_version":("acidanthera/WhateverGreen",     "WhateverGreen",     "-Navi-RELEASE.zip"),
    "applealc_version":          ("acidanthera/AppleALC",          "AppleALC",          "-RELEASE.zip"),
    "restrictevents_version":    ("acidanthera/RestrictEvents",    "RestrictEvents",    "-RELEASE.zip"),
    "cpufriend_version":         ("acidanthera/CPUFriend",         "CPUFriend",         "-RELEASE.zip"),
    "nvmefix_version":           ("acidanthera/NVMeFix",           "NVMeFix",           "-RELEASE.zip"),
    "featureunlock_version":     ("acidanthera/FeatureUnlock",     "FeatureUnlock",     "-RELEASE.zip"),
    "bluetool_version":          ("acidanthera/BrcmPatchRAM",      "BlueToolFixup",     "-RELEASE.zip"),
    "cryptexfixup_version":      ("acidanthera/CryptexFixup",      "CryptexFixup",      "-RELEASE.zip"),
    "airportbcrmfixup_version":  ("acidanthera/AirportBrcmFixup",  "AirportBrcmFixup",  "-RELEASE.zip"),
    "debugenhancer_version":     ("acidanthera/DebugEnhancer",    "DebugEnhancer",     "-RELEASE.zip"),
}


def _download_asset(download_url: str, dest_path: Path) -> bool:
    import subprocess
    try:
        result = subprocess.run(
            ["/usr/bin/curl", "-fL", "-o", str(dest_path), download_url],
            capture_output=True, text=True, timeout=300
        )
        return result.returncode == 0
    except Exception:
        return False


DORTANIA_BUILDS_URL = "https://raw.githubusercontent.com/dortania/build-repo/builds/config.json"

# Mappa nome kext → nome prodotto in config.json di Dortania
KEXT_TO_PRODUCT: dict[str, str] = {
    "Lilu":                "Lilu",
    "WhateverGreen":       "WhateverGreen",
    "AppleALC":            "AppleALC",
    "RestrictEvents":      "RestrictEvents",
    "CPUFriend":           "CPUFriend",
    "NVMeFix":             "NVMeFix",
    "FeatureUnlock":       "FeatureUnlock",
    "BlueToolFixup":       "BrcmPatchRAM",
    "CryptexFixup":        "CryptexFixup",
    "AirportBrcmFixup":    "AirportBrcmFixup",
    "DebugEnhancer":       "DebugEnhancer",
}


def _find_latest_release(versions: list) -> dict | None:
    for v in versions:
        if isinstance(v, dict) and v.get("version") and v.get("links", {}).get("release"):
            return v
    return None


def check_kexts() -> int:
    """
    Usa il database builds.dortania.github.io per trovare e scaricare
    l'ultima versione di ogni kext. Una singola richiesta HTTP.
    """
    payload_kexts = Path(__file__).parent.parent.parent / "payloads" / "Kexts"
    updated = 0

    print("  Scarico catalogo builds di Dortania...")
    try:
        req = urllib.request.Request(DORTANIA_BUILDS_URL, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            catalog = json.loads(resp.read().decode())
    except Exception as e:
        print(f"  Errore scaricando catalogo: {e}")
        return 0

    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    from opencore_legacy_patcher import constants as const_mod
    c = const_mod.Constants()

    for attr_name, (_, kext_name, asset_suffix) in KEXT_MAP.items():
        product = KEXT_TO_PRODUCT.get(kext_name)
        if not product or product not in catalog:
            continue

        latest = _find_latest_release(catalog[product].get("versions", []))
        if not latest:
            continue

        tag = latest["version"].lstrip("v")
        current = getattr(c, attr_name, "")

        print(f"{kext_name}: {current} → {tag}", end="")

        try:
            if Version(tag) <= Version(current):
                print(" (già aggiornato)")
                continue
        except Exception:
            pass

        asset_url = latest["links"]["release"]

        # Per WhateverGreen, controlla se esiste anche variante Navi
        if kext_name == "WhateverGreen" and asset_suffix == "-Navi-RELEASE.zip":
            navi_url = None
            for extra_name, extra_url in latest.get("extras", {}).items():
                if "Navi" in extra_name and extra_url:
                    navi_url = extra_url
                    break
            if not navi_url:
                print(" (nessuna variante Navi)")
                continue
            asset_url = navi_url

        dest_file = payload_kexts / "Acidanthera" / f"{kext_name}-v{tag}{asset_suffix}"
        dest_file.parent.mkdir(parents=True, exist_ok=True)

        for old in dest_file.parent.glob(f"{kext_name}-v*{asset_suffix}"):
            old.unlink()

        print(f" → scarico...", end="")
        if not _download_asset(asset_url, dest_file):
            print(" ERRORE")
            continue

        if _update_constants_value(attr_name, tag):
            print(" OK")
            updated += 1

    return updated
