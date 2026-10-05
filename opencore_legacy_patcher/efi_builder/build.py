"""
build.py: Class for generating OpenCore Configurations tailored for Macs
"""

import shutil
import logging
import zipfile
import plistlib

from pathlib import Path
from datetime import date

from ..constants import OCLP_NVRAM_UUID
from .. import constants

from ..support import utilities

from .networking import (
    wired,
    wireless
)
from . import (
    bluetooth,
    firmware,
    graphics_audio,
    support,
    storage,
    smbios,
    security,
    misc
)
from . import config_schema


def rmtree_handler(func, path, exc_info) -> None:
    if exc_info[0] == FileNotFoundError:
        return
    raise  # pylint: disable=misplaced-bare-raise


class BuildOpenCore:
    """
    Core Build Library for generating and validating OpenCore EFI Configurations
    compatible with genuine Macs
    """

    def __init__(self, model: str, global_constants: constants.Constants) -> None:
        self.model: str = model
        self.config: dict = None
        self.constants: constants.Constants = global_constants

        self._build_opencore()


    def _build_efi(self) -> None:
        """
        Build EFI folder
        """

        utilities.cls()
        logging.info(f"Building Configuration {'for external' if self.constants.custom_model else 'on model'}: {self.model}")

        self._generate_base()
        self._set_revision()

        # Set Lilu and co.
        support.BuildSupport(self.model, self.constants, self.config).enable_kext("Lilu.kext", self.constants.lilu_version, self.constants.lilu_path)
        self.config["Kernel"]["Quirks"]["DisableLinkeditJettison"] = True

        # macOS Sequoia support for Lilu plugins
        self.config["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]["boot-args"] += " -lilubetaall"

        # Call support functions
        for function in [
            firmware.BuildFirmware,
            wired.BuildWiredNetworking,
            wireless.BuildWirelessNetworking,
            graphics_audio.BuildGraphicsAudio,
            bluetooth.BuildBluetooth,
            storage.BuildStorage,
            smbios.BuildSMBIOS,
            security.BuildSecurity,
            misc.BuildMiscellaneous
        ]:
            function(self.model, self.constants, self.config)

        # OpenCore 1.0.7+ natively handles bootmgfw.efi as a blessed entry
        # Only needed for older OpenCore versions
        if self.constants.validate is False:
            oc_version = self.constants.opencore_version
            needs_bless = True
            try:
                from packaging.version import Version
                if Version(oc_version) >= Version("1.0.7"):
                    needs_bless = False
            except Exception:
                pass
            if needs_bless:
                logging.info("- Adding bootmgfw.efi BlessOverride")
                self.config["Misc"]["BlessOverride"] += ["\\EFI\\Microsoft\\Boot\\bootmgfw.efi"]


    def _generate_base(self) -> None:
        """
        Generate OpenCore base folder and config
        """

        if not Path(self.constants.build_path).exists():
            logging.info("Creating build folder")
            Path(self.constants.build_path).mkdir()
        else:
            logging.info("Build folder already present, skipping")

        if Path(self.constants.opencore_zip_copied).exists():
            logging.info("Deleting old copy of OpenCore zip")
            Path(self.constants.opencore_zip_copied).unlink()
        if Path(self.constants.opencore_release_folder).exists():
            logging.info("Deleting old copy of OpenCore folder")
            shutil.rmtree(self.constants.opencore_release_folder, onerror=rmtree_handler, ignore_errors=True)

        logging.info("")
        logging.info(f"- Adding OpenCore v{self.constants.opencore_version} {'DEBUG' if self.constants.opencore_debug is True else 'RELEASE'}")
        shutil.copy(self.constants.opencore_zip_source, self.constants.build_path)
        zipfile.ZipFile(self.constants.opencore_zip_copied).extractall(self.constants.build_path)

        # Setup config.plist for editing
        logging.info("- Adding config.plist for OpenCore")
        shutil.copy(self.constants.plist_template, self.constants.oc_folder)
        self.config = plistlib.load(Path(self.constants.plist_path).open("rb"))
        self._upgrade_config_schema()


    def _upgrade_config_schema(self) -> None:
        """
        Adequa la config alla versione di OpenCore in uso (vedi config_schema.py).

        OpenCore 1.0.8 ha reso obbligatoria la chiave 'HideVerbose' in ogni voce di
        UEFI/Drivers: senza di essa il bootloader non deserializza la configurazione
        e si ferma all'avvio (la config del fork e' nata per la 1.0.7).
        """

        config_schema.upgrade_config_schema(self.config, self.constants.opencore_version)


    def _set_revision(self) -> None:
        """
        Set revision information in config.plist
        """

        self.config["#Revision"]["Build-Version"] = f"{self.constants.patcher_version} - {date.today()}"
        if not self.constants.custom_model:
            self.config["#Revision"]["Build-Type"] = "OpenCore Built on Target Machine"
            self.config["#Revision"]["Hardware-Probe"] = plistlib.dumps(self._computer_to_plist(self.constants.computer))
        else:
            self.config["#Revision"]["Build-Type"] = "OpenCore Built for External Machine"
        self.config["#Revision"]["OpenCore-Version"] = f"{self.constants.opencore_version} - {'DEBUG' if self.constants.opencore_debug is True else 'RELEASE'}"
        self.config["#Revision"]["Original-Model"] = self.model
        self.config["NVRAM"]["Add"][OCLP_NVRAM_UUID]["OCLP-Version"] = f"{self.constants.patcher_version}"
        self.config["NVRAM"]["Add"][OCLP_NVRAM_UUID]["OCLP-Model"] = self.model


    @staticmethod
    def _computer_to_plist(computer) -> dict:
        from dataclasses import fields, is_dataclass
        def _to_dict(obj):
            if obj is None:
                return None
            if isinstance(obj, (str, int, float, bool)):
                return obj
            if isinstance(obj, (list, tuple)):
                converted = [_to_dict(v) for v in obj]
                return [v for v in converted if v is not None] or None
            if isinstance(obj, dict):
                result = {}
                for k, v in obj.items():
                    val = _to_dict(v)
                    if val is not None:
                        result[str(k)] = val
                return result or None
            if is_dataclass(obj):
                result = {}
                for f in fields(obj):
                    if f.name == "ioregistry":
                        continue
                    try:
                        raw = getattr(obj, f.name)
                    except AttributeError:
                        continue
                    val = _to_dict(raw)
                    if val is not None:
                        result[f.name] = val
                return result or None
            if isinstance(obj, bytes):
                try:
                    return obj.decode("utf-8")
                except (UnicodeDecodeError, UnicodeError):
                    return obj.hex()
            return str(obj)
        result = _to_dict(computer)
        return result if result is not None else {}

    def _save_config(self) -> None:
        """
        Save config.plist to disk
        """

        plistlib.dump(self.config, Path(self.constants.plist_path).open("wb"), sort_keys=True)


    def _build_opencore(self) -> None:
        """
        Kick off the build process

        This is the main function:
        - Generates the OpenCore configuration
        - Cleans working directory
        - Signs files
        - Validates generated EFI
        """

        # Generate OpenCore Configuration
        self._build_efi()
        if self.constants.allow_oc_everywhere is False or self.constants.allow_native_spoofs is True or (self.constants.custom_serial_number != "" and self.constants.custom_board_serial_number != ""):
            smbios.BuildSMBIOS(self.model, self.constants, self.config).set_smbios()
        support.BuildSupport(self.model, self.constants, self.config).cleanup()
        self._save_config()

        # Post-build handling
        support.BuildSupport(self.model, self.constants, self.config).sign_files()
        support.BuildSupport(self.model, self.constants, self.config).validate_pathing()

        logging.info("")
        logging.info(f"Your OpenCore EFI for {self.model} has been built at:")
        logging.info(f"    {self.constants.opencore_release_folder}")
        logging.info("")
