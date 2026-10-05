"""
autopkg_assets.py: Risoluzione e generazione locale di AutoPkg-Assets.pkg

La OCLP upstream scarica AutoPkg-Assets.pkg dalla release GitHub di Dortania
corrispondente alla versione del patcher. Questo fork e' solo locale, quindi
quell'URL non esiste (404) e il download fallisce.

Questo modulo rende l'app pienamente autonoma, in ordine di preferenza:
  1. riuso di un asset locale gia' presente:
       - payloads montati (download precedente)
       - cache stabile  ~/Library/Application Support/OpenCore-W/AutoPkg-Assets.pkg
       - accanto all'app  (<cartella dell'app>/AutoPkg-Assets.pkg, es. chiavetta)
  2. generazione locale con /usr/bin/pkgbuild dai file che l'app gia' possiede:
       - il bundle dell'app in esecuzione
       - il plist Launch Services auto-patch (payloads)
       - il privileged helper (payloads/PrivilegedHelperTool)
  3. solo se entrambe falliscono, il chiamante ricade sugli URL di rete

Il pkg generato rispetta il layout dell'AutoPkg-Assets.pkg upstream:
  /Library/Application Support/Dortania/OpenCore-W.app
  /Library/LaunchAgents/com.andrerizzo.opencore-w-patcher.auto-patch.plist
  /Library/PrivilegedHelperTools/com.dortania.opencore-legacy-patcher.privileged-helper
"""

import logging
import subprocess
import sys
import tempfile

from pathlib import Path
from typing import Optional

from .. import constants


# Sanity check: un asset valido pesa centinaia di MB (evita file parziali)
MIN_VALID_ASSET_SIZE: int = 32 * 1024 * 1024


def running_app_bundle() -> Optional[Path]:
    """
    Restituisce il bundle .app in esecuzione, o None se non siamo in un bundle
    (es. esecuzione dal sorgente).
    """

    try:
        executable = Path(sys.executable).resolve()
    except Exception:
        return None

    for parent in [executable] + list(executable.parents):
        if parent.suffix == ".app":
            return parent

    return None


class AutoPkgAssets:
    """
    Risolve AutoPkg-Assets.pkg localmente, o lo genera con pkgbuild
    """

    def __init__(self, global_constants: constants.Constants) -> None:
        self.constants: constants.Constants = global_constants


    def candidates(self):
        """
        Sorgenti locali in ordine di preferenza: (path, etichetta)
        """

        yield Path(self.constants.installer_pkg_path), "payloads montati"
        yield Path(self.constants.autopkg_assets_cache_path), "cache locale"

        bundle = running_app_bundle()
        if bundle is not None:
            yield bundle.parent / Path("AutoPkg-Assets.pkg"), "accanto all'app"


    def resolve_existing(self) -> Optional[Path]:
        """
        Primo asset locale valido, o None
        """

        for candidate, label in self.candidates():
            try:
                if candidate.exists() and candidate.stat().st_size >= MIN_VALID_ASSET_SIZE:
                    logging.info(f"- AutoPkg-Assets.pkg trovato ({label}): {candidate}")
                    return candidate
            except OSError as e:
                logging.warning(f"- AutoPkg-Assets: impossibile leggere {candidate}: {e}")

        return None


    def build_locally(self, output_path: Optional[Path] = None) -> Optional[Path]:
        """
        Genera AutoPkg-Assets.pkg con pkgbuild a partire dal bundle in esecuzione.

        Parameters:
            output_path (Path): destinazione (default: cache stabile)

        Returns:
            Path del pkg generato, o None in caso di errore
        """

        output_path = Path(output_path) if output_path else Path(self.constants.autopkg_assets_cache_path)

        bundle = running_app_bundle()
        if bundle is None:
            logging.info("- AutoPkg-Assets: app non in bundle, generazione locale non possibile")
            return None

        auto_patch_plist = Path(self.constants.auto_patch_launch_agent_path)
        helper = Path(self.constants.autopkg_assets_helper_path)

        for required, label in ((auto_patch_plist, "plist auto-patch"), (helper, "privileged helper")):
            if not required.exists():
                logging.warning(f"- AutoPkg-Assets: {label} mancante ({required})")
                return None

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            logging.warning(f"- AutoPkg-Assets: impossibile creare {output_path.parent}: {e}")
            return None

        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp) / "root"

            destinations = (
                (bundle,           stage / "Library/Application Support/Dortania" / bundle.name),
                (auto_patch_plist, stage / "Library/LaunchAgents" / auto_patch_plist.name),
                (helper,           stage / "Library/PrivilegedHelperTools" / helper.name),
            )
            for source, destination in destinations:
                destination.parent.mkdir(parents=True, exist_ok=True)
                if self._copy(source, destination) is False:
                    return None

            logging.info(f"- AutoPkg-Assets: generazione locale ({output_path})")
            result = subprocess.run(
                [
                    "/usr/bin/pkgbuild",
                    "--root", str(stage),
                    "--identifier", "com.andrerizzo.pkg.AutoPkg-Assets",
                    "--version", str(self.constants.patcher_version),
                    "--install-location", "/",
                    str(output_path),
                ],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT
            )
            if result.returncode != 0:
                logging.warning(f"- AutoPkg-Assets: pkgbuild fallito: {result.stdout.decode('utf-8', 'ignore').strip()}")
                return None

        if output_path.exists() and output_path.stat().st_size >= MIN_VALID_ASSET_SIZE:
            logging.info(f"- AutoPkg-Assets generato: {output_path} ({output_path.stat().st_size} bytes)")
            return output_path

        logging.warning("- AutoPkg-Assets: pkg generato non valido (dimensione insufficiente)")
        return None


    def _copy(self, source: Path, destination: Path) -> bool:
        """
        Copia preservando metadati e firma (ditto, obbligatorio per i bundle .app)
        """

        result = subprocess.run(
            ["/usr/bin/ditto", str(source), str(destination)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        if result.returncode != 0:
            logging.warning(f"- AutoPkg-Assets: copia fallita {source}: {result.stdout.decode('utf-8', 'ignore').strip()}")
            return False

        return True
