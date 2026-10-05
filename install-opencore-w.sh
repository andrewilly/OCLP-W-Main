#!/bin/bash
# =============================================================================
#  install-opencore-w.sh — Installa/aggiorna OpenCore-W.app + Helper Tool
# =============================================================================
#  Utilizzo:
#    sudo bash install-opencore-w.sh [percorso/OpenCore-W.app]
#
#  Il percorso può essere:
#    - una cartella che contiene OpenCore-W.app (cercato automaticamente)
#    - il percorso diretto all'app
#    - omesso: cerca in cartella corrente, ./dist/, /tmp/
#
#  Esempi:
#    sudo bash install-opencore-w.sh
#    sudo bash install-opencore-w.sh /Volumi/USB/OpenCore-W.app
#    sudo bash install-opencore-w.sh /Users/condiviso/OpenCore-W.app
# =============================================================================

set -euo pipefail

# ── Colori ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

info()   { printf "${CYAN}ℹ️  %s${NC}\n" "$*"; }
ok()     { printf "${GREEN}✅ %s${NC}\n" "$*"; }
warn()   { printf "${YELLOW}⚠️  %s${NC}\n" "$*"; }
err()    { printf "${RED}❌ %s${NC}\n" "$*"; exit 1; }
header() { printf "\n${CYAN}══════════════════════════════════════════════════════════════${NC}\n"; }
subhdr() { printf "${CYAN}─── %s ───${NC}\n" "$*"; }

# ── Path costanti ───────────────────────────────────────────────────────────
HELPER_NAME="com.dortania.opencore-legacy-patcher.privileged-helper"
HELPER_DEST="/Library/PrivilegedHelperTools/$HELPER_NAME"
HELPER_SRC_DIR="ci_tooling/privileged_helper_tool"   # relativo alla root del progetto
APP_DEST="/Library/Application Support/Dortania/OpenCore-W.app"
APP_SYMLINK="/Applications/OpenCore-W.app"

# ── Root check ──────────────────────────────────────────────────────────────
if [ "$EUID" -ne 0 ]; then
    err "Questo script deve essere eseguito con sudo:\n    sudo bash $0 [percorso/OpenCore-W.app]"
fi

# ── Trova l'app ─────────────────────────────────────────────────────────────
APP_SRC="${1:-}"

if [ -z "$APP_SRC" ]; then
    SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
    for candidate in "$SCRIPT_DIR/OpenCore-W.app" "$SCRIPT_DIR/dist/OpenCore-W.app" "/tmp/OpenCore-W.app"; do
        if [ -d "$candidate" ]; then
            APP_SRC="$candidate"
            break
        fi
    done
fi

if [ -z "$APP_SRC" ] || [ ! -d "$APP_SRC" ]; then
    err "Impossibile trovare OpenCore-W.app.
Specifica il percorso come argomento:
    sudo bash $0 /path/to/OpenCore-W.app"
fi

APP_SRC="$(cd "$(dirname "$APP_SRC")" && pwd)/$(basename "$APP_SRC")"

# Determina la root del progetto (cartella che contiene ci_tooling/)
PROJECT_ROOT=""
if [ -d "$(dirname "$APP_SRC")/ci_tooling" ]; then
    PROJECT_ROOT="$(dirname "$APP_SRC")"
elif [ -d "$(dirname "$(dirname "$APP_SRC")")/ci_tooling" ]; then
    PROJECT_ROOT="$(dirname "$(dirname "$APP_SRC")")"
fi

header
echo -e "  ${CYAN}OpenCore-W Installer${NC}"
echo -e "  Sorgente app: ${YELLOW}$APP_SRC${NC}"
[ -n "$PROJECT_ROOT" ] && echo -e "  Progetto:     ${YELLOW}$PROJECT_ROOT${NC}" || echo -e "  Progetto:     ${YELLOW}(non trovato)${NC}"
echo -e "  Data:         $(date '+%Y-%m-%d %H:%M')"
header

# =============================================================================
#  1. VERIFICA APP
# =============================================================================
subhdr "Verifica app sorgente"

[ ! -f "$APP_SRC/Contents/Info.plist" ] && err "Manca Info.plist — non è un'app valida"

APP_VER=$(plutil -p "$APP_SRC/Contents/Info.plist" 2>/dev/null \
    | grep CFBundleShortVersionString | awk -F'"' '{print $4}' || echo "???")

ok "App: $APP_VER, $(du -sh "$APP_SRC" | cut -f1)"

# Verifica integrità minima
MISSING=""
[ ! -f "$APP_SRC/Contents/MacOS/OpenCore-W" ] && MISSING="$MISSING MacOS/OpenCore-W"
[ ! -f "$APP_SRC/Contents/Resources/Python" ] && [ ! -f "$APP_SRC/Contents/Frameworks/Python" ] && MISSING="$MISSING Python"
if [ -n "$MISSING" ]; then
    warn "File mancanti:$MISSING — l'app potrebbe non funzionare"
else
    ok "Integrità verificata"
fi

# =============================================================================
#  2. PULISCI INSTALLAZIONI PRECEDENTI
# =============================================================================
subhdr "Pulizia installazioni precedenti"

# Originale Dortania in /Applications
if [ -L /Applications/OpenCore-Patcher.app ]; then
    rm /Applications/OpenCore-Patcher.app && ok "Rimosso symlink /Applications/OpenCore-Patcher.app"
elif [ -d /Applications/OpenCore-Patcher.app ]; then
    rm -rf /Applications/OpenCore-Patcher.app && ok "Rimossa app /Applications/OpenCore-Patcher.app"
else
    info "Nessuna app originale in /Applications"
fi

# Originale Dortania in Application Support
if [ -d "/Library/Application Support/Dortania/OpenCore-Patcher.app" ]; then
    rm -rf "/Library/Application Support/Dortania/OpenCore-Patcher.app"
    ok "Rimossa app originale da Application Support"
else
    info "Nessuna app originale in Application Support"
fi

# Nostra app precedente in /Applications
if [ -L "$APP_SYMLINK" ]; then
    rm "$APP_SYMLINK" && ok "Rimosso vecchio symlink OpenCore-W in /Applications"
elif [ -d "$APP_SYMLINK" ]; then
    rm -rf "$APP_SYMLINK" && ok "Rimossa vecchia copia OpenCore-W in /Applications"
fi

# Nostra app precedente in Application Support
if [ -d "$APP_DEST" ]; then
    rm -rf "$APP_DEST" && ok "Rimossa vecchia OpenCore-W da Application Support"
fi

# =============================================================================
#  3. INSTALLA APP
# =============================================================================
subhdr "Installazione OpenCore-W.app"

mkdir -p "/Library/Application Support/Dortania"

echo "Copia in corso... ($(du -sh "$APP_SRC" | cut -f1))"
cp -R "$APP_SRC" "$APP_DEST"

chown -R root:admin "$APP_DEST"
chmod -R 755 "$APP_DEST"

ok "App installata in $APP_DEST"

# =============================================================================
#  4. CREA SYMLINK
# =============================================================================
ln -s "$APP_DEST" "$APP_SYMLINK"
ok "Symlink creato: $APP_SYMLINK → $APP_DEST"

# =============================================================================
#  5. PRIVILEGED HELPER TOOL
# =============================================================================
subhdr "Privileged Helper Tool"

install_helper_from_source() {
    local src_dir="$1"
    local makefile="$src_dir/Makefile"
    local main_m="$src_dir/main.m"

    if [ ! -f "$makefile" ] || [ ! -f "$main_m" ]; then
        return 1
    fi

    if ! xcode-select -p &>/dev/null; then
        warn "Xcode Command Line Tools non installati — impossibile compilare"
        return 1
    fi

    echo "Compilazione helper in modalità DEBUG..."
    make -C "$src_dir" debug 2>&1
    return $?
}

helper_install_needed=true

# Se già installato e funzionante, salta
if [ -f "$HELPER_DEST" ]; then
    # Tenta di eseguire una verifica rapida (--version esce con 0)
    if "$HELPER_DEST" --version &>/dev/null; then
        # Controlla se la data è recente
        INSTALLED_MTIME=$(stat -f "%m" "$HELPER_DEST" 2>/dev/null || echo 0)
        NOW=$(date +%s)
        AGE=$(( (NOW - INSTALLED_MTIME) / 86400 ))
        ok "Helper già installato (${AGE} giorni fa)"
        helper_install_needed=false
    fi
fi

if [ "$helper_install_needed" = true ]; then
    # 5a. Tenta compilazione da sorgente
    COMPILED=false
    if [ -n "$PROJECT_ROOT" ]; then
        HELPER_SRC="$PROJECT_ROOT/$HELPER_SRC_DIR"
        if install_helper_from_source "$HELPER_SRC"; then
            # Sposta il binario compilato
            if [ -f "$HELPER_SRC/$HELPER_NAME" ]; then
                cp -f "$HELPER_SRC/$HELPER_NAME" "$HELPER_DEST"
                COMPILED=true
                ok "Helper compilato da sorgente"
            fi
        fi
    fi

    # 5b. Se la compilazione non è riuscita, cerca un pre-compilato
    if [ "$COMPILED" = false ]; then
        # Cerca il binario pre-compilato nel progetto
        for p in "$PROJECT_ROOT/$HELPER_SRC_DIR/$HELPER_NAME" \
                 "$(dirname "$APP_SRC")/$HELPER_NAME" \
                 "/tmp/$HELPER_NAME"; do
            if [ -f "$p" ] && file "$p" | grep -q "Mach-O"; then
                cp -f "$p" "$HELPER_DEST"
                COMPILED=true
                ok "Helper copiato da: $p"
                break
            fi
        done
    fi

    # 5c. Installazione permessi
    if [ "$COMPILED" = true ]; then
        chown root:wheel "$HELPER_DEST"
        chmod 4755 "$HELPER_DEST"
        ok "Helper installato: $HELPER_DEST (setuid 4755, root:wheel)"

        # Verifica
        if [ -x "$HELPER_DEST" ]; then
            ok "Helper eseguibile — pronto all'uso"
        else
            warn "Helper non eseguibile — verifica i permessi"
        fi
    else
        warn "=== Helper NON installato ==="
        echo ""
        echo "  Per installarlo manualmente:"
        echo ""
        echo "  1. Sul Mac di sviluppo, compila la versione DEBUG:"
        echo "     cd $HELPER_SRC_DIR"
        echo "     make debug"
        echo ""
        echo "  2. Copia il binario su QUESTO Mac e installa:"
        echo "     sudo cp com.dortania.opencore-legacy-patcher.privileged-helper \\"
        echo "           $HELPER_DEST"
        echo "     sudo chown root:wheel $HELPER_DEST"
        echo "     sudo chmod 4755 $HELPER_DEST"
        echo ""
        echo "  (Il binario release dà errore 166 su Mac senza il"
        echo "  Team ID di Dortania nella firma del codice)"
    fi
fi

# =============================================================================
#  6. VERIFICA FINALE
# =============================================================================
header
echo -e "  ${GREEN}Riepilogo installazione${NC}"
header

echo ""
echo -e "  ${CYAN}OpenCore-W.app${NC}"
echo -e "    Versione:  ${YELLOW}$APP_VER${NC}"
echo -e "    Path:      ${GREEN}$APP_DEST${NC}"
echo -e "    Symlink:   ${GREEN}$APP_SYMLINK${NC}"
echo -e "    Dimensione: $(du -sh "$APP_DEST" | cut -f1)"
echo ""

if [ -f "$HELPER_DEST" ]; then
    echo -e "  ${CYAN}Privileged Helper Tool${NC}"
    echo -e "    Path:      ${GREEN}$HELPER_DEST${NC}"
    echo -e "    Permessi:  $(stat -f "%Sp %OLp" "$HELPER_DEST" 2>/dev/null || echo '?')"
    echo -e "    Proprietà: $(stat -f "%Su:%Sg" "$HELPER_DEST" 2>/dev/null || echo '?')"
else
    echo -e "  ${YELLOW}⚠️  Privileged Helper Tool NON installato${NC}"
    echo -e "     L'app funziona, ma alcune operazioni (patching, mount)"
    echo -e "     potrebbero richiedere l'inserimento manuale della password."
fi
echo ""

# Verifica symlink
if [ -f "$APP_SYMLINK/Contents/Info.plist" ]; then
    ok "App raggiungibile via symlink — tutto OK!"
else
    err "Problema: l'app non è raggiungibile via symlink"
fi

echo ""
echo -e "  ${CYAN}Per avviare l'app:${NC}"
echo -e "    open /Applications/OpenCore-W.app"
echo ""
echo -e "  ${CYAN}Per installare i driver OpenCore su EFI:${NC}"
echo -e "    (dall'app) → OpenCore Legacy Patcher → Build and Install OpenCore"
echo ""