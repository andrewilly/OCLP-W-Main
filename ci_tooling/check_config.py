"""
check_config.py: Valida la config.plist con l'ocvalidate di OpenCore incluso.

Serve a intercettare PRIMA della build le incompatibilità di schema tra la config
del fork e la versione di OpenCore inclusa nei payloads (es. la chiave obbligatoria
`HideVerbose` introdotta in OpenCore 1.0.8, che bloccava l'avvio).

La config viene prima adeguata con lo stesso modulo usato dal builder
(opencore_legacy_patcher/efi_builder/config_schema.py), poi validata.

Uso:
    python3.11 ci_tooling/check_config.py

Exit code: 0 = config valida, 1 = errori (bloccanti per la build)
"""

import sys
import importlib.util
import plistlib
import subprocess
import tempfile

from pathlib import Path

ROOT = Path(__file__).parent.parent
CONFIG_TEMPLATE = ROOT / "payloads/Config/config.plist"
OCVALIDATE = ROOT / "payloads/OpenCore/ocvalidate"
SCHEMA_MODULE = ROOT / "opencore_legacy_patcher/efi_builder/config_schema.py"

# Avvisi attesi (dipendono dal modello/hardware e vengono risolti dal builder):
# la lista driver della template non include OpenRuntime.efi, che viene abilitato
# in fase di build per il modello di destinazione.
BENIGN_MARKERS = [
    "RequestBootVarRouting is enabled, but OpenRuntime.efi is not loaded",
]


def _load_schema_module():
    spec = importlib.util.spec_from_file_location("oclp_config_schema", SCHEMA_MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _opencore_version() -> str:
    try:
        sys.path.insert(0, str(ROOT))
        from opencore_legacy_patcher import constants
        return constants.Constants().opencore_version
    except Exception:
        return "?"


def main() -> int:
    parser_flags = [a for a in sys.argv[1:]]
    no_schema_upgrade = "--no-schema-upgrade" in parser_flags

    if not CONFIG_TEMPLATE.exists():
        print(f"[!] Config template non trovata: {CONFIG_TEMPLATE}")
        return 1
    if not OCVALIDATE.exists():
        print(f"[!] ocvalidate non trovato: {OCVALIDATE}")
        return 1

    version = _opencore_version()
    print(f"=== Validazione config.plist (OpenCore {version}) ===")

    with open(CONFIG_TEMPLATE, "rb") as f:
        config = plistlib.load(f)

    schema = _load_schema_module()
    where = ""
    if not no_schema_upgrade:
        updated = schema.upgrade_config_schema(config, version)
        if updated:
            print(f"  Config adeguata: {updated} chiavi aggiunte")
    else:
        where = " (senza adeguamento schema: test)"
        print("  --no-schema-upgrade: adeguamento schema disattivato")

    with tempfile.NamedTemporaryFile(suffix=".plist", delete=False) as tmp:
        plistlib.dump(config, tmp, sort_keys=True)
        tmp_path = tmp.name

    result = subprocess.run([str(OCVALIDATE), tmp_path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output = result.stdout.decode("utf-8", "ignore")
    Path(tmp_path).unlink(missing_ok=True)

    errors = []
    for line in output.splitlines():
        line = line.strip()
        if not line:
            continue
        if "ocvalidate" in line and "only compatible" in line:
            continue
        if line.startswith("Completed validating"):
            continue
        if any(marker in line for marker in BENIGN_MARKERS):
            print(f"  (avviso atteso, ignorato) {line[:110]}")
            continue
        # righe di riepilogo del tipo "CheckUefi returns N error!": il dettaglio
        # viene valutato più sotto, il riepilogo non aggiunge informazione
        if line.startswith("Check") and "returns" in line:
            continue
        if line.startswith(("OCS:", "OCC:", "OCT:")) or "->" in line or "Serialisation" in line:
            errors.append(line)

    if errors:
        print("  ERRORE: la config non è compatibile con questa versione di OpenCore:")
        for line in errors[:15]:
            print(f"    {line}")
        print(f"  ({len(errors)} problemi rilevati){where}")
        return 1

    print(f"  Config valida per OpenCore {version}{where}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
