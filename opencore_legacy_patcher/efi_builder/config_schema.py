"""
config_schema.py: Adeguamento della config.plist alle diverse versioni di OpenCore.

Il fork nasce con una config template per OpenCore 1.0.7; quando si aggiorna
OpenCore possono essere introdotte chiavi obbligatorie nuove e la config va
aggiornata, altrimenti il bootloader non deserializza la configurazione e l'avvio
si interrompe.

Le chiavi vengono aggiunte SOLO quando la versione di OpenCore in uso le
richiede, cosi' la stessa template funziona con piu' versioni.

NOTA IMPORTANTE (2026-09-30): OpenCore **1.0.8** ha introdotto la chiave
obbligatoria `HideVerbose` nei driver, ma con questa config provoca un
**panic USB all'avvio** su MacBookPro9,2 (page fault in IOUSBHostHIDDevice::start)
che non si verifica con 1.0.7. La versione in uso e' quindi tenuta a 1.0.7 finche'
la combinazione 1.0.8 non viene validata.

Il modulo e' puro (nessuna dipendenza dal resto dell'app) cosi' puo' essere usato
sia dal builder sia dagli strumenti di build (ci_tooling/check_config.py).
"""

import logging

from typing import Optional


# Chiavi obbligatorie per versione minima di OpenCore: chiave -> (versione, default)
SCHEMA_KEYS: dict = {
    "HideVerbose": ((1, 0, 8), False),
}


def version_tuple(value: Optional[str]) -> tuple:
    """
    Converte "1.0.8" in (1, 0, 8); valori non convertibili diventano (0,)
    """

    try:
        return tuple(int(part) for part in str(value).split(".")[:3])
    except (ValueError, AttributeError):
        return (0,)


def upgrade_config_schema(config: dict, opencore_version: Optional[str] = None) -> int:
    """
    Adegua la config alla versione di OpenCore in uso.

    Parameters:
        config (dict): config.plist caricato con plistlib
        opencore_version (str): versione OpenCore in uso (es. "1.0.7")

    Returns:
        int: numero di chiavi aggiunte
    """

    current = version_tuple(opencore_version) if opencore_version else (0,)
    drivers = config.get("UEFI", {}).get("Drivers", [])
    updated = 0

    for driver in drivers:
        for key, (since, default) in SCHEMA_KEYS.items():
            if current >= since and key not in driver:
                driver[key] = default
                updated += 1

    if updated:
        logging.info(f"- Adeguamento config per OpenCore {opencore_version}: aggiunte {updated} chiavi ai driver")

    return updated
