#!/bin/bash
# Ergänzt configuration.yaml um die Einträge für das Wandpanel:
#   frontend.extra_module_url (card-mod + Schrift), homeassistant.packages,
#   lovelace.dashboards.panel-wand
# Legt vorher eine Sicherung an, prüft mit check_config und startet HA neu.
# Bei Fehlern wird die Sicherung zurückgespielt.
# Aufruf auf dem Pi:  bash config-pi.sh
set -euo pipefail

CT="${HA_CONTAINER:-homeassistant}"
CFG=$(sudo docker inspect "$CT" -f '{{range .Mounts}}{{if eq .Destination "/config"}}{{.Source}}{{end}}{{end}}' 2>/dev/null || true)
F="$CFG/configuration.yaml"
if [ -z "$CFG" ] || ! sudo test -f "$F"; then
  echo "FEHLER: configuration.yaml nicht gefunden (Container $CT)." >&2; exit 1
fi
echo "HA-Konfiguration: $CFG"

# Dateien aus install-pi.sh vorhanden?
for p in packages/panel.yaml dashboards/panel.yaml themes/panel_e.yaml www/panel-fonts.js; do
  sudo test -s "$CFG/$p" || { echo "FEHLER: $p fehlt – erst install-pi.sh ausführen." >&2; exit 1; }
done

# card-mod suchen (vom Marketplace installiert)
CMREL=$(sudo find "$CFG/www" -name 'card-mod.js' -printf '%P\n' 2>/dev/null || true)
if [ -z "$CMREL" ]; then
  echo "FEHLER: card-mod.js nicht gefunden. Erst im Marketplace Mushroom, card-mod und kiosk-mode installieren." >&2
  exit 1
fi
if [ "$(printf '%s\n' "$CMREL" | wc -l)" -gt 1 ]; then
  echo "ABBRUCH: card-mod.js mehrfach gefunden – bitte Screenshot an Claude:" >&2
  printf '  %s\n' $CMREL >&2; exit 1
fi
CM="/local/$CMREL"
echo "card-mod: $CM"

# Nur ergänzen, was es noch nicht gibt – sonst lieber von Hand.
for k in '^homeassistant:' '^lovelace:' 'extra_module_url' 'panel-wand'; do
  if sudo grep -qE "$k" "$F"; then
    echo "ABBRUCH: '$k' steht schon in configuration.yaml – bitte Screenshot an Claude, dann von Hand." >&2
    exit 1
  fi
done
if sudo grep -q $'\r' "$F"; then
  echo "ABBRUCH: configuration.yaml hat Windows-Zeilenenden – bitte von Hand." >&2; exit 1
fi
if sudo grep -qE '^frontend:[[:space:]]*[^[:space:]#]' "$F"; then
  echo "ABBRUCH: 'frontend:' hat einen Wert in derselben Zeile – bitte von Hand." >&2; exit 1
fi

CHECK() { sudo docker exec "$CT" python -m homeassistant --script check_config -c /config 2>&1; }
echo "Prüfe bestehende Konfiguration (bis ca. 1 Minute) ..."
if ! OUT=$(CHECK); then
  echo "$OUT" | tail -n 25
  echo "ABBRUCH: Die Konfiguration hat schon VOR der Änderung Fehler – nichts geändert. Screenshot an Claude." >&2
  exit 1
fi

TMP=$(mktemp)
STAMP=$(date +%Y%m%d-%H%M%S)
BAK="$F.bak-$STAMP"
sudo cp -p "$F" "$BAK"
echo "Sicherung: $BAK"
# Bei jedem Abbruch (Fehler, Strg+C, SSH-Verbindung weg) bis zur bestandenen Prüfung zurückrollen.
OK=0
cleanup() {
  if [ "$OK" != 1 ]; then sudo cp -p "$BAK" "$F" && echo "Alte configuration.yaml wiederhergestellt." >&2; fi
  rm -f "$TMP"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

# frontend: um extra_module_url ergänzen (oder Block neu anlegen)
sudo cat "$F" | awk -v cm="$CM" '
  { print }
  /^frontend:[[:space:]]*$/ && !done {
    print "  extra_module_url:"
    print "    - " cm
    print "    - /local/panel-fonts.js"
    done = 1
  }' > "$TMP"
if ! grep -q '^frontend:' "$TMP"; then
  printf '\nfrontend:\n  themes: !include_dir_merge_named themes\n  extra_module_url:\n    - %s\n    - /local/panel-fonts.js\n' "$CM" >> "$TMP"
fi
grep -q 'extra_module_url' "$TMP" || { echo "FEHLER: Einfügen unter frontend: hat nicht geklappt." >&2; exit 1; }
cat >> "$TMP" <<'EOF'

# --- Wandpanel (eingefügt von config-pi.sh) ---
homeassistant:
  packages: !include_dir_named packages

lovelace:
  dashboards:
    panel-wand:
      mode: yaml
      filename: dashboards/panel.yaml
      title: Panel
      icon: mdi:tablet-dashboard
      show_in_sidebar: true
EOF
sudo cp "$TMP" "$F"   # cp auf bestehende Datei: Besitzer und Rechte bleiben

echo "Prüfe neue Konfiguration (bis ca. 1 Minute) ..."
if ! OUT=$(CHECK); then
  echo "$OUT" | tail -n 25
  echo "FEHLER: Prüfung fehlgeschlagen. Bitte Screenshot an Claude (vorher auf Passwörter achten)." >&2
  exit 1
fi
OK=1
echo "Konfiguration OK."

echo "===== Neue Zeilen ====="
sudo grep -nE 'frontend:|themes:|extra_module_url|\.js$|^homeassistant:|packages:|^lovelace:|panel-wand|filename' "$F" || true

sudo docker restart "$CT" >/dev/null
echo "===== FERTIG – Home Assistant startet neu (ca. 1–2 Minuten) ====="
