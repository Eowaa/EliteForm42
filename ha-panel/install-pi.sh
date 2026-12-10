#!/bin/bash
# Kopiert die Panel-Dateien (Theme, Dashboard, Package, Schrift) in die
# Home-Assistant-Konfiguration auf dem Pi. configuration.yaml wird NICHT
# geändert; es werden nur die dafür relevanten Zeilen angezeigt.
# Aufruf auf dem Pi:  bash install-pi.sh
set -euo pipefail

# Fester Stand im Repo (Commit), damit spätere Änderungen nicht ungeprüft mitkommen.
REF="${PANEL_REF:-50e56d758e6a03fd21973a383fd2970671a62aad}"
BASE="https://raw.githubusercontent.com/eowaa/eliteform42/$REF/ha-panel"
FILES="themes/panel_e.yaml dashboards/panel.yaml packages/panel.yaml www/panel-fonts.js www/fonts/inter-latin.woff2"

CT="${HA_CONTAINER:-homeassistant}"
CFG=$(sudo docker inspect "$CT" -f '{{range .Mounts}}{{if eq .Destination "/config"}}{{.Source}}{{end}}{{end}}' 2>/dev/null || true)
if [ -z "$CFG" ] || ! sudo test -f "$CFG/configuration.yaml"; then
  echo "FEHLER: HA-Konfigurationsordner nicht gefunden (Container $CT)." >&2
  exit 1
fi
echo "HA-Konfiguration: $CFG"

# 1) Erst alles in einen Temp-Ordner laden; bricht ein Download ab, bleibt HA unberührt.
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
for f in $FILES; do
  mkdir -p "$TMP/$(dirname "$f")"
  curl -fsSL --retry 3 -o "$TMP/$f" "$BASE/$f"
  [ -s "$TMP/$f" ] || { echo "FEHLER: $f ist leer." >&2; exit 1; }
done
echo "Download OK ($REF)."

# 2) Sichern und installieren.
STAMP=$(date +%Y%m%d-%H%M%S)
for f in $FILES; do
  sudo mkdir -p "$CFG/$(dirname "$f")"
  if sudo test -f "$CFG/$f"; then
    sudo cp "$CFG/$f" "$CFG/$f.bak-$STAMP"
    echo "Sicherung: $f.bak-$STAMP"
  fi
  sudo install -m 644 "$TMP/$f" "$CFG/$f"
  echo "OK: $f"
done

# 3) Nur relevante Zeilen zeigen: Top-Level-Schlüssel ohne Wert + Panel-Zeilen.
echo
echo "===== configuration.yaml (relevante Zeilen) ====="
sudo grep -nE '^[a-z_]+:|packages|themes|extra_module_url|\.js\b|resource_mode|dashboards|panel-wand|filename' \
  "$CFG/configuration.yaml" | sed -E 's/^([0-9]+:[a-z_]+:).*/\1/' || true
echo "===== Karten im www-Ordner ====="
sudo find "$CFG/www" \( -name 'card-mod.js*' -o -name 'mushroom.js*' -o -name 'kiosk-mode.js*' \) -printf '%P\n' 2>/dev/null || true
echo "===== FERTIG – bitte Screenshot ab 'configuration.yaml' schicken ====="
