"""
reroute_payloads.py: Reroute binaries to tmp directory, and mount a disk image of the payloads
Implements a shadowfile to avoid direct writes to the dmg
"""

import atexit
import plistlib
import tempfile
import subprocess
import time

import logging

from pathlib import Path

from . import subprocess_wrapper

from .. import constants


# Attesa progressiva prima di ritentare il mount di payloads.dmg.
# All'avvio (LaunchAgent --auto_patch) diskarbitrationd puo' essere ancora occupato
# e hdiutil fallisce in modo transitorio.
PAYLOADS_MOUNT_RETRY_DELAYS = (2, 4, 6, 8, 10)


def payloads_in_app_bundle(global_constants: constants.Constants) -> bool:
    """
    True quando payload_path punta ancora dentro il bundle firmato dell'app,
    cioe' payloads.dmg non e' stato montato nell'overlay temporaneo.
    """

    if global_constants.wxpython_variant is not True or global_constants.launcher_script:
        return False
    bundle_payloads = Path(global_constants.original_path) / "payloads"
    current_payloads = Path(global_constants.payload_path)
    try:
        return current_payloads.resolve() == bundle_payloads.resolve()
    except OSError:
        return current_payloads == bundle_payloads


def payloads_ready(global_constants: constants.Constants) -> bool:
    """
    True quando i payload sono utilizzabili: sorgente diretta, oppure payloads.dmg
    montato fuori dal bundle firmato per le build compilate.
    """

    if global_constants.wxpython_variant is not True or global_constants.launcher_script:
        return True
    if payloads_in_app_bundle(global_constants):
        return False
    try:
        return Path(global_constants.payload_kexts_path).exists()
    except (OSError, TypeError, AttributeError):
        return False


def wait_for_payloads(global_constants: constants.Constants, timeout: int = 30) -> bool:
    """
    Attende che il mount dei payload sia pronto, fino a 'timeout' secondi.

    Serve ai percorsi che non passano dalla GUI (es. --auto_patch), dove nessuno
    attende esplicitamente il thread di scompattamento.
    """

    if payloads_ready(global_constants):
        return True

    thread = getattr(global_constants, "unpack_thread", None)
    deadline = time.monotonic() + max(0, timeout)
    while time.monotonic() < deadline:
        if payloads_ready(global_constants):
            return True
        if thread is not None and not thread.is_alive():
            # Il thread e' finito: un ultimo controllo e poi si esce
            return payloads_ready(global_constants)
        time.sleep(0.5)

    return payloads_ready(global_constants)


class RoutePayloadDiskImage:

    def __init__(self, global_constants: constants.Constants) -> None:
        self.constants: constants.Constants = global_constants

        self._setup_tmp_disk_image()


    def _setup_tmp_disk_image(self) -> None:
        """
        Initialize temp directory and mount payloads.dmg
        Create overlay for patcher to write to

        Currently only applicable for GUI variant and not running from source
        """

        if self.constants.wxpython_variant is True and not self.constants.launcher_script:
            logging.info("Running in compiled binary, switching to tmp directory")
            self.temp_dir = tempfile.TemporaryDirectory()
            logging.info(f"New payloads location: {self.temp_dir.name}")
            logging.info("Creating payloads directory")
            Path(self.temp_dir.name / Path("payloads")).mkdir(parents=True, exist_ok=True)
            self._unmount_active_dmgs(unmount_all_active=False)

            output = None
            for attempt, delay in enumerate((0,) + PAYLOADS_MOUNT_RETRY_DELAYS, start=1):
                if delay:
                    logging.info(f"Retrying payloads.dmg mount in {delay}s (attempt {attempt})")
                    time.sleep(delay)
                output = subprocess.run(
                    [
                        "/usr/bin/hdiutil", "attach", "-noverify", f"{self.constants.payload_path_dmg}",
                        "-mountpoint", Path(self.temp_dir.name / Path("payloads")),
                        "-nobrowse",
                        "-shadow", Path(self.temp_dir.name / Path("payloads_overlay")),
                        "-passphrase", "password"
                    ],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT
                )
                if output.returncode == 0:
                    break

            if output is not None and output.returncode == 0:
                logging.info("Mounted payloads.dmg")
                self.constants.current_path = Path(self.temp_dir.name)
                self.constants.payload_path = Path(self.temp_dir.name) / Path("payloads")
                atexit.register(self._unmount_active_dmgs, unmount_all_active=False)
            else:
                # Mount fallito: non lasciare l'app con payload dentro il bundle firmato
                # (le scritture romperebbero la firma e causerebbero richieste di password).
                logging.info("Failed to mount payloads.dmg")
                if output is not None:
                    subprocess_wrapper.log(output)
                self._cleanup_failed_mount()


    def _cleanup_failed_mount(self) -> None:
        """Rimuove mount parziali, overlay e cartella temporanea dopo un attach fallito."""

        try:
            self._unmount_active_dmgs(unmount_all_active=False)
        except (OSError, subprocess.SubprocessError, plistlib.InvalidFileException, KeyError):
            pass

        try:
            Path(self.temp_dir.name, "payloads_overlay").unlink(missing_ok=True)
        except OSError:
            pass

        try:
            self.temp_dir.cleanup()
        except OSError as e:
            logging.warning(f"Failed to clean up temporary payloads directory: {e}")


    def _unmount_active_dmgs(self, unmount_all_active: bool = True) -> None:
        """
        Unmounts disk images associated with OCLP

        Finds all DMGs that are mounted, and forcefully unmount them
        If our disk image was previously mounted, we need to unmount it to use again
        This can happen if we crash during a previous secession, however 'atexit' class should hopefully avoid this

        Parameters:
            unmount_all_active (bool): If True, unmount all active DMGs, otherwise only unmount our own DMG
        """

        try:
            dmg_info = subprocess.run(
                ["/usr/bin/hdiutil", "info", "-plist"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15
            )
            if dmg_info.returncode != 0 or not dmg_info.stdout:
                logging.warning("Could not query attached disk images")
                return
            dmg_info = plistlib.loads(dmg_info.stdout)
        except (OSError, subprocess.SubprocessError, plistlib.InvalidFileException) as e:
            logging.warning(f"Failed to query attached disk images: {e}")
            return


        for variant in ["DortaniaInternalResources.dmg", "Universal-Binaries.dmg", "payloads.dmg"]:
            for image in dmg_info["images"]:
                if image["image-path"].endswith(variant):
                    if unmount_all_active is False:
                        # Check that only our personal payloads.dmg is unmounted
                        if "shadow-path" in image:
                            if self.temp_dir.name in image["shadow-path"]:
                                logging.info(f"Unmounting personal {variant}")
                                subprocess.run(
                                    ["/usr/bin/hdiutil", "detach", image["system-entities"][0]["dev-entry"], "-force"],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT
                                )
                    else:
                        logging.info(f"Unmounting {variant} at: {image['system-entities'][0]['dev-entry']}")
                        subprocess.run(
                            ["/usr/bin/hdiutil", "detach", image["system-entities"][0]["dev-entry"], "-force"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT
                        )