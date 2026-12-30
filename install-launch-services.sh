#!/bin/bash
# Installa LaunchAgents e LaunchDaemons per OpenCore-W
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PAYLOADS="$SCRIPT_DIR/payloads/Launch Services"

echo "=== Installazione Launch Services per OpenCore-W ==="

# LaunchAgent (auto-patch al boot)
sudo cp "$PAYLOADS/com.andrerizzo.opencore-w-patcher.auto-patch.plist" \
      /Library/LaunchAgents/
sudo chmod 644 /Library/LaunchAgents/com.andrerizzo.opencore-w-patcher.auto-patch.plist
sudo chown root:wheel /Library/LaunchAgents/com.andrerizzo.opencore-w-patcher.auto-patch.plist
echo "[OK] LaunchAgent: auto-patch"

# LaunchDaemon (macOS update watcher)
sudo cp "$PAYLOADS/com.andrerizzo.opencore-w-patcher.macos-update.plist" \
      /Library/LaunchDaemons/
sudo chmod 644 /Library/LaunchDaemons/com.andrerizzo.opencore-w-patcher.macos-update.plist
sudo chown root:wheel /Library/LaunchDaemons/com.andrerizzo.opencore-w-patcher.macos-update.plist
echo "[OK] LaunchDaemon: macos-update"

# LaunchDaemon (OS caching watcher)
sudo cp "$PAYLOADS/com.andrerizzo.opencore-w-patcher.os-caching.plist" \
      /Library/LaunchDaemons/
sudo chmod 644 /Library/LaunchDaemons/com.andrerizzo.opencore-w-patcher.os-caching.plist
sudo chown root:wheel /Library/LaunchDaemons/com.andrerizzo.opencore-w-patcher.os-caching.plist
echo "[OK] LaunchDaemon: os-caching"

echo ""
echo "=== Verifica ==="
ls -la /Library/LaunchAgents/com.andrerizzo.opencore-w-patcher*
ls -la /Library/LaunchDaemons/com.andrerizzo.opencore-w-patcher*
echo ""
echo "=== FATTO ==="
echo "I plist puntano a: /Library/Application Support/Dortania/OpenCore-W.app"
echo "Assicurati che l'app sia installata li' o modifica i plist."
