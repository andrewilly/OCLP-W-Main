"""
kernel_patch_check.py: Verify whether a byte-precise kernel patch can apply on the
kernel collections of the booted system.

OpenCore kernel patches that use Find/Mask never fail loudly: when the bytes do not
match, the patch is silently skipped. That makes a patch built against one macOS
build a no-op on the next one, without any diagnostic.

This module lets the patcher probe the kernel collections of the running system and
choose a version-tolerant fallback instead of shipping a silent no-op.
"""

import logging

from pathlib import Path


KERNEL_COLLECTION_PATHS = (
    "/System/Library/KernelCollections/BootKernelExtensions.kc",
    "/System/Library/KernelCollections/BaseSystemKernelExtensions.kc",
)

# Commenti delle due varianti della patch HID in payloads/Config/config.plist
IOHID_PRECISE_COMMENT = "IOHIDFamily USB topcase panic"
IOHID_SYMBOL_COMMENT = "IOHIDFamily USB topcase panic (symbol)"


class KernelPatchProbe:
    """
    Probe the booted system's kernel collections.

    Results are cached: the kernel collections are large (tens of MB) and the
    same file may be probed several times during a build.
    """

    def __init__(self) -> None:
        self._data: dict = {}
        self._pattern_cache: dict = {}

    def _collections(self) -> list:
        return [Path(path) for path in KERNEL_COLLECTION_PATHS if Path(path).is_file()]

    def _read(self, path: Path) -> bytes:
        if path not in self._data:
            try:
                self._data[path] = path.read_bytes()
            except OSError as e:
                logging.warning(f"Could not read {path}: {e}")
                self._data[path] = b""
        return self._data[path]

    def available(self) -> bool:
        """True when at least one kernel collection could be read."""
        return any(self._read(p) for p in self._collections())

    @staticmethod
    def _anchor_length(find: bytes, mask: bytes) -> int:
        """
        Length of the leading run of fully-specified bytes.

        OpenCore treats a Mask bit of 0 as "don't care", so only the leading bytes
        whose mask is 0xFF can be used as a fast literal anchor.
        """
        if not mask:
            return len(find)
        length = 0
        for byte in mask:
            if byte != 0xFF:
                break
            length += 1
        return length

    def pattern_count(self, find: bytes, mask: bytes = b"") -> int:
        """
        Count occurrences of a (possibly masked) byte pattern in the kernel collections.

        Returns:
            int: number of matches; 0 means the patch would not apply anywhere.
        """
        if not find:
            return 0

        key = (find, mask)
        if key in self._pattern_cache:
            return self._pattern_cache[key]

        anchor_len = self._anchor_length(find, mask)
        anchor = find[:anchor_len] if anchor_len >= 4 else b""
        total = 0

        for path in self._collections():
            data = self._read(path)
            if not data:
                continue

            if not mask:
                total += data.count(find)
                continue

            if anchor:
                start = data.find(anchor)
                while start != -1:
                    if self._matches_at(data, start, find, mask):
                        total += 1
                    start = data.find(anchor, start + 1)
            else:
                # Nessun ancoraggio utile: scansione completa (caso raro)
                for start in range(0, len(data) - len(find) + 1):
                    if self._matches_at(data, start, find, mask):
                        total += 1

        self._pattern_cache[key] = total
        return total

    @staticmethod
    def _matches_at(data: bytes, start: int, find: bytes, mask: bytes) -> bool:
        if start + len(find) > len(data):
            return False
        chunk = data[start:start + len(find)]
        for i, expected in enumerate(find):
            if mask[i] != 0xFF and ((chunk[i] ^ expected) & mask[i]) != 0:
                return False
        return True

    def symbol_present(self, symbol: str) -> bool:
        """True when the given symbol name appears in the kernel collections."""
        needle = symbol.encode()
        return any(needle in self._read(p) for p in self._collections())


PROBE = KernelPatchProbe()


def _get_patch(config: dict, comment: str):
    for patch in config.get("Kernel", {}).get("Patch", []):
        if patch.get("Comment") == comment:
            return patch
    return None


def iohid_topcase_variant(config: dict) -> str:
    """
    Decide which IOHIDFamily topcase patch variant should be enabled for this system.

    The byte-precise patch (upstream) is surgical but only matches the exact kernel
    build it was authored against. The symbol-based variant stubs
    IOHIDDevice::didTerminate and therefore works on any build that still exports
    that symbol.

    Returns:
        str: "precise", "symbol" or "unavailable" when the probe cannot run.
    """

    precise = _get_patch(config, IOHID_PRECISE_COMMENT)
    symbol = _get_patch(config, IOHID_SYMBOL_COMMENT)

    if precise is None and symbol is None:
        return "unavailable"

    if not PROBE.available():
        logging.warning("Kernel collections unavailable, using the symbol-based IOHID patch")
        return "symbol"

    if precise is not None:
        find = bytes(precise.get("Find") or b"")
        mask = bytes(precise.get("Mask") or b"")
        if find and PROBE.pattern_count(find, mask) > 0:
            logging.info("IOHID precise patch matches the booted kernel")
            return "precise"

    base = (symbol or precise or {}).get("Base", "")
    if base and PROBE.symbol_present(base):
        logging.info("IOHID precise patch not applicable, falling back to the symbol-based patch")
        return "symbol"

    logging.warning("IOHID patch not applicable: neither the byte pattern nor the symbol were found")
    return "unavailable"
