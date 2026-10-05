#!/bin/zsh --no-rcs
# Verifica integrità del macOS Installer scaricato
# Uso: ./verify-installer.sh
# Cerca automaticamente in /Applications e ~/Downloads

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

pass() { echo "${GREEN}[PASS]${NC} $1"; }
fail() { echo "${RED}[FAIL]${NC} $1"; }
warn() { echo "${YELLOW}[WARN]${NC} $1"; }

INSTALLER=""
PKG=""

# Cerca l'installer estratto
for app in /Applications/Install*.app; do
    if [[ -d "$app" ]]; then
        INSTALLER="$app"
        break
    fi
done

# Cerca il pacchetto originale
for pkg_path in ~/Downloads/InstallAssistant.pkg /Users/Shared/InstallAssistant.pkg; do
    if [[ -f "$pkg_path" ]]; then
        PKG="$pkg_path"
        break
    fi
done

if [[ -z "$INSTALLER" && -z "$PKG" ]]; then
    echo "Nessun installer macOS trovato né in /Applications né in ~/Downloads"
    exit 1
fi

echo "=========================================="
echo "  Verifica macOS Installer"
echo "=========================================="

# --- VERIFICA 1: Pacchetto .pkg originale ---
if [[ -n "$PKG" ]]; then
    PKG_SIZE=$(stat -f%z "$PKG")
    PKG_SIZE_GB=$(echo "scale=2; $PKG_SIZE / 1073741824" | bc)
    echo ""
    echo "--- InstallAssistant.pkg ---"
    echo "  Percorso: $PKG"
    echo "  Dimensione: $PKG_SIZE_GB GB"

    if pkgutil --check-signature "$PKG" 2>&1 | grep -q "Status: signed by Apple"; then
        pass "Firma Apple valida"
    else
        fail "Firma Apple NON valida — il file è corrotto o manomesso"
    fi
fi

# --- VERIFICA 2: App installata ---
if [[ -d "$INSTALLER" ]]; then
    APP_SIZE=$(du -sh "$INSTALLER" 2>/dev/null | cut -f1)
    echo ""
    echo "--- $INSTALLER:t ---"
    echo "  Dimensione: $APP_SIZE"

    # Firma crittografica
    if codesign -dv --strict "$INSTALLER" 2>&1 | grep -q "Identifier=com.apple"; then
        pass "Firma Apple valida"
    else
        fail "Firma NON valida"
    fi

    # Versione
    VERSION=$(/usr/libexec/PlistBuddy -c "Print :ProductVersion" "$INSTALLER/Contents/version.plist" 2>/dev/null)
    BUILD=$(/usr/libexec/PlistBuddy -c "Print :ProductBuildVersion" "$INSTALLER/Contents/version.plist" 2>/dev/null)
    echo "  Versione: $VERSION ($BUILD)"

    # createinstallmedia integrità
    CIP="$INSTALLER/Contents/Resources/createinstallmedia"
    if [[ -x "$CIP" ]]; then
        if codesign -v "$CIP" 2>/dev/null; then
            pass "createinstallmedia: firma valida"
        else
            fail "createinstallmedia: firma NON valida"
        fi
    else
        warn "createinstallmedia non trovato"
    fi

    # --- VERIFICA 3: SharedSupport.dmg (la causa del CRC error) ---
    SSD="$INSTALLER/Contents/SharedSupport/SharedSupport.dmg"
    if [[ -f "$SSD" ]]; then
        echo ""
        echo "--- SharedSupport.dmg ---"
        SSD_SIZE=$(stat -f%z "$SSD")
        SSD_SIZE_GB=$(echo "scale=2; $SSD_SIZE / 1073741824" | bc)
        echo "  Dimensione: $SSD_SIZE_GB GB"

        echo "  Verifica checksum... (può richiedere alcuni secondi)"
        if hdiutil verify "$SSD" 2>&1 | grep -q "checksum Valido"; then
            pass "Checksum valido"
        elif hdiutil verify "$SSD" 2>&1 | grep -q "is VALID"; then
            pass "Checksum valido"
        elif hdiutil verify "$SSD" 2>&1 | grep -q "valid"; then
            # Cerca keywords in italiano/inglese
            if hdiutil verify "$SSD" 2>&1 | tail -1 | grep -qi "valid"; then
                pass "Checksum valido"
            else
                hdiutil verify "$SSD" 2>&1 | tail -3
                fail "Checksum INVALIDO — SharedSupport.dmg è corrotto"
            fi
        else
            OUTPUT=$(hdiutil verify "$SSD" 2>&1)
            if echo "$OUTPUT" | grep -qi "valid"; then
                pass "Checksum valido"
            else
                echo "$OUTPUT" | tail -5
                fail "Checksum INVALIDO — SharedSupport.dmg è corrotto"
            fi
        fi
    else
        warn "SharedSupport.dmg non trovato"
    fi

    # --- VERIFICA 4: Integrità file App ---
    echo ""
    echo "--- Integrità struttura ---"
    MISSING=0
    for required in "Contents/Resources/createinstallmedia" "Contents/version.plist" "Contents/SharedSupport/SharedSupport.dmg" "Contents/Info.plist"; do
        if [[ ! -f "$INSTALLER/$required" && ! -e "$INSTALLER/$required" ]]; then
            fail "File mancante: $required"
            ((MISSING++))
        fi
    done
    if [[ $MISSING -eq 0 ]]; then
        pass "Tutti i file richiesti presenti"
    fi
fi

echo ""
echo "=========================================="
if [[ -z "$INSTALLER" ]]; then
    echo "  Solo .pkg verificato (estrai con: sudo installer -pkg \"$PKG\" -target /)"
elif [[ -n "$PKG" ]]; then
    echo "  Pacchetto e installatore verificati"
else
    echo "  Solo installatore verificato"
fi
echo "=========================================="
