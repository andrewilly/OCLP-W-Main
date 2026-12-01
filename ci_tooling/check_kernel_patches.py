#!/usr/bin/env python3
"""
check_kernel_patches.py: Verifica se le patch kernel byte-precise possono essere applicate
sul kernel del sistema in uso.

Una patch OpenCore con Find/Mask che non combacia non produce alcun errore: viene
semplicemente saltata. Questo controllo rende esplicito il risultato prima della build,
confrontando il pattern (rispettando la maschera) con le kernel collection del sistema.

Uso:  python3.11 ci_tooling/check_kernel_patches.py
"""

import sys

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import plistlib

from opencore_legacy_patcher.support import kernel_patch_check as kpc


def main() -> int:
    template = Path(__file__).resolve().parent.parent / "payloads" / "Config" / "config.plist"
    try:
        config = plistlib.load(template.open("rb"))
    except (OSError, plistlib.InvalidFileException) as e:
        print(f"Impossibile leggere {template}: {e}")
        return 1

    print("=== Verifica patch kernel byte-precise ===")

    if not kpc.PROBE.available():
        print("  kernel collections non leggibili: verifica non eseguibile")
        return 0

    precise = None
    symbol = None
    for patch in config.get("Kernel", {}).get("Patch", []):
        if patch.get("Comment") == kpc.IOHID_PRECISE_COMMENT:
            precise = patch
        elif patch.get("Comment") == kpc.IOHID_SYMBOL_COMMENT:
            symbol = patch

    if precise is None:
        print("  patch 'IOHIDFamily USB topcase panic' non presente nel template")
        return 0

    find = bytes(precise.get("Find") or b"")
    mask = bytes(precise.get("Mask") or b"")
    base = precise.get("Base", "")

    matches = kpc.PROBE.pattern_count(find, mask) if find else 0
    has_symbol = kpc.PROBE.symbol_present(base) if base else False

    print(f"  pattern preciso ({len(find)} byte): {matches} occorrenze")
    print(f"  simbolo {base}: {'presente' if has_symbol else 'assente'}")

    variant = kpc.iohid_topcase_variant(config)
    if variant == "precise":
        print("  => verra' usata la patch byte-precisa")
        return 0

    if variant == "symbol":
        print("  => la patch precisa NON si applica: verra' usata la variante per simbolo")
        if symbol is None:
            print("  ATTENZIONE: variante per simbolo assente dal template")
            return 1
        return 0

    print("  ATTENZIONE: nessuna variante applicabile (ne' pattern ne' simbolo)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
