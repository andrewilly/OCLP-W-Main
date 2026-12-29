#!/bin/bash
#===============================================================================
# rebuild.sh — Build completa di OpenCore-W
#
# 0. Verifica componenti aggiornati (OpenCore / PatcherSupportPkg / kext)
#    e li applica su conferma (salta con --skip-components o SKIP_COMPONENT_CHECK=1)
# 0b. Valida la config.plist con l'ocvalidate di OpenCore incluso
#    (blocca la build se incompatibile; salta con --skip-config-check)
# 0c. Verifica che le patch kernel byte-precise si applichino sul kernel in uso
#    (una patch che non combacia viene saltata in silenzio; salta con --skip-kernel-check)
# 1. Ricostruisce payloads.dmg da ./payloads/
# 2. Esegue PyInstaller
# 3. Copia le icone macOS in Contents/Resources/
# 4. Ri-firma ad-hoc (l'embed delle icone invalida la firma di PyInstaller)
#
# Variabili: PYTHON_BIN (default python3.11), SKIP_COMPONENT_CHECK=1, SKIP_CONFIG_CHECK=1
#===============================================================================

set -euo pipefail
cd "$(dirname "$0")"

PYTHON_BIN="${PYTHON_BIN:-python3.11}"
SKIP_COMPONENT_CHECK="${SKIP_COMPONENT_CHECK:-0}"
SKIP_CONFIG_CHECK="${SKIP_CONFIG_CHECK:-0}"
SKIP_KERNEL_CHECK="${SKIP_KERNEL_CHECK:-0}"
for arg in "$@"; do
    case "$arg" in
        --skip-components) SKIP_COMPONENT_CHECK=1 ;;
        --skip-config-check) SKIP_CONFIG_CHECK=1 ;;
        --skip-kernel-check) SKIP_KERNEL_CHECK=1 ;;
    esac
done

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║         OpenCore-W — Full Rebuild                            ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Step 0: verifica componenti (rete; se offline prosegue senza aggiornare)
echo "=== 0/5: Verifica componenti aggiornati ==="
if [ "$SKIP_COMPONENT_CHECK" = "1" ]; then
    echo "⏭️  Verifica saltata (--skip-components)"
else
    "$PYTHON_BIN" ci_tooling/check_components.py || echo "⚠️  Verifica non completata, proseguo con i componenti attuali"
fi
echo ""

# Step 0b: validazione config OpenCore (blocca la build se incompatibile)
echo "=== 0b/5: Validazione config OpenCore ==="
if [ "$SKIP_CONFIG_CHECK" = "1" ]; then
    echo "⏭️  Validazione config saltata (--skip-config-check)"
else
    "$PYTHON_BIN" ci_tooling/check_config.py
fi
echo ""

# Step 0c: verifica applicabilita' delle patch kernel byte-precise
echo "=== 0c/5: Verifica patch kernel ==="
if [ "$SKIP_KERNEL_CHECK" = "1" ]; then
    echo "⏭️  Verifica saltata (--skip-kernel-check)"
else
    "$PYTHON_BIN" ci_tooling/check_kernel_patches.py || echo "⚠️  Verifica patch kernel: nessuna variante applicabile"
fi
echo ""

# Step 1: DMG
echo "=== 1/5: Ricostruzione payloads.dmg ==="
rm -f payloads.dmg
/usr/bin/hdiutil create ./payloads.dmg \
    -megabytes 32000 -format UDZO -ov \
    -volname 'OpenCore Patcher Resources (Base)' \
    -fs HFS+ -layout NONE \
    -srcfolder ./payloads \
    -passphrase password -encryption
echo "✅ payloads.dmg ricostruito"
echo ""

# Step 2: PyInstaller
echo "=== 2/5: PyInstaller ==="
"$PYTHON_BIN" -m PyInstaller OpenCore-Patcher-GUI.spec --noconfirm
echo "✅ PyInstaller completato"
echo ""

# Step 3: Icone in Contents/Resources/
echo "=== 3/5: Embed icone ==="
APP="dist/OpenCore-W.app"
for icon in payloads/Icon/AppIcons/*.icns; do
    [ -f "$icon" ] && cp -f "$icon" "$APP/Contents/Resources/"
done
echo "✅ $(ls "$APP/Contents/Resources/"*.icns 2>/dev/null | wc -l | tr -d ' ') icone embeddate"
echo ""

# Step 4: Ri-firma ad-hoc dopo l'embed delle icone
# L'aggiunta di risorse dopo la firma di PyInstaller rompe il sigillo del bundle
echo "=== 4/5: Ri-firma ad-hoc ==="
codesign --force --deep --sign - "$APP"
echo "✅ App ri-firmata"
codesign -v "$APP"
echo "✅ Firma verificata"
echo ""

# Step 5: riepilogo componenti inclusi
echo "=== 5/5: Componenti inclusi ==="
grep -E "opencore_version|lilu_version|whatevergreen_version|applealc_version|patcher_support_pkg_version" opencore_legacy_patcher/constants.py | sed 's/^ *//' | head -6
echo ""

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  Build completata!                                          ║"
echo "║  $APP                                                        ║"
echo "║  Versione: $(plutil -p $APP/Contents/Info.plist 2>/dev/null | grep CFBundleVersion | cut -d\" -f4 || echo 'N/D')"
echo "╚══════════════════════════════════════════════════════════════╝"
