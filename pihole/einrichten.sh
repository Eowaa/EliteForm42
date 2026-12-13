#!/bin/bash
# Pi-hole v6 neu installieren und als DHCP-/DNS-Server fürs Heimnetz einrichten.
#
#   bash einrichten.sh               Neuinstallation (alter Container wird gesichert und entfernt)
#   bash einrichten.sh --dhcp-an     Pi-hole verteilt Adressen  -> DANACH im Router DHCPv4 aus
#   bash einrichten.sh --dhcp-aus    Rückweg: Pi-hole-DHCP aus  -> DANACH im Router DHCPv4 an
#   bash einrichten.sh --status      Zustand anzeigen
#   --trockenlauf                    zeigt nur, was passieren würde (mit jeder Aktion kombinierbar)
#   --neu                            auch eine bestehende Installation aus diesem Ordner neu aufsetzen
#
# Feste Werte (bei Bedarf vor dem Aufruf setzen): PI_IP, ROUTER_IP, PREFIX
set -euo pipefail
# Gegen SSH-Abbruch mitten in der Installation: in tmux starten (siehe ANLEITUNG.md).
# Zusätzlich: SIGHUP ignorieren und alle Ausgaben über tee auch nach einrichten.log
# schreiben. tee schreibt bei toter Verbindung weiter in die Datei, statt das Skript
# mit einem Schreibfehler zu beenden.
trap '' HUP

PI_IP="${PI_IP:-192.168.0.139}"
ROUTER_IP="${ROUTER_IP:-192.168.0.1}"
PREFIX="${PREFIX:-24}"
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CT=pihole
AKTION=installieren
TROCKEN=0
NEU=0

for a in "$@"; do
  case "$a" in
    --dhcp-an) AKTION=dhcp_an ;;
    --dhcp-aus|--zurueck) AKTION=dhcp_aus ;;
    --status) AKTION=status ;;
    --trockenlauf) TROCKEN=1 ;;
    --neu) NEU=1 ;;
    -h|--hilfe|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "Unbekannte Option: $a (siehe --hilfe)" >&2; exit 2 ;;
  esac
done

if [ "$TROCKEN" = 0 ] && [ "$AKTION" != status ]; then
  touch "$DIR/einrichten.log" && chmod 600 "$DIR/einrichten.log"   # enthält ggf. das neue Passwort
  exec > >(tee -a --output-error=warn "$DIR/einrichten.log") 2>&1
  echo "--- $(date '+%F %T') einrichten.sh $AKTION ---"
fi

rot()  { printf '\033[31m%s\033[0m\n' "$*" >&2; }
gruen(){ printf '\033[32m%s\033[0m\n' "$*"; }
gelb() { printf '\033[33m%s\033[0m\n' "$*"; }
schritt(){ printf '\n\033[1m== %s\033[0m\n' "$*"; }
abbruch(){ rot "ABBRUCH: $*"; exit 1; }

# Ändernde Befehle laufen über tu(); im Trockenlauf werden sie nur angezeigt.
tu() {
  if [ "$TROCKEN" = 1 ]; then printf '  [trockenlauf] %s\n' "$*" >&2; else "$@"; fi
}

# docker ohne sudo, wenn der Benutzer in der Gruppe docker ist
if docker info >/dev/null 2>&1; then D=(docker); else D=(sudo docker); fi
dc() { "${D[@]}" compose --project-directory "$DIR" -f "$DIR/docker-compose.yml" "$@"; }

laeuft() { [ "$("${D[@]}" inspect -f '{{.State.Running}}' "$CT" 2>/dev/null || true)" = true ]; }

dns_test() {   # $1 = Domain; gibt die Antwort von Pi-hole aus
  "${D[@]}" exec "$CT" dig +short +time=2 +tries=1 @127.0.0.1 "$1" 2>/dev/null | head -1 || true
}

warte_auf_pihole() {
  [ "$TROCKEN" = 1 ] && { echo "  [trockenlauf] warte auf DNS-Antwort von Pi-hole"; return 0; }
  for _ in $(seq 1 60); do
    if [ -n "$(dns_test pi-hole.net)" ]; then return 0; fi
    sleep 2
  done
  return 1
}

dhcp_setzen() {   # $1 = true|false
  laeuft || abbruch "Container $CT läuft nicht."
  tu "${D[@]}" exec "$CT" pihole-FTL --config dhcp.active "$1" >/dev/null
  tu "${D[@]}" restart "$CT" >/dev/null
  warte_auf_pihole || abbruch "Pi-hole antwortet nach dem Neustart nicht (${D[*]} logs $CT)."
  [ "$TROCKEN" = 1 ] && return 0
  local ist
  ist="$("${D[@]}" exec "$CT" pihole-FTL --config dhcp.active 2>/dev/null | tr -d '[:space:]')"
  [ "$ist" = "$1" ] || abbruch "dhcp.active ist '$ist' statt '$1'."
}

port_belegt() {   # $1 = udp|tcp, $2 = Port -> Zeilen der fremden Prozesse
  local opt=-lntp; [ "$1" = udp ] && opt=-lnup
  sudo ss "$opt" "sport = :$2" 2>/dev/null | tail -n +2 | grep -v 'pihole-FTL' || true
}

# Wichtig: immer mit -readonly abfragen. Ohne legt sqlite3 eine LEERE gravity.db an,
# falls Pi-hole sie noch nicht erzeugt hat – Pi-hole hält diese dann für kaputt.
gravity_kaputt() {   # wahr nur, wenn gravity.db existiert, aber 0 Byte groß ist (nie bei echten Daten)
  "${D[@]}" exec "$CT" test -e /etc/pihole/gravity.db 2>/dev/null &&
    ! "${D[@]}" exec "$CT" test -s /etc/pihole/gravity.db 2>/dev/null
}

# ---------------------------------------------------------------- Status
if [ "$AKTION" = status ]; then
  schritt "Status"
  "${D[@]}" ps -a --filter "name=^${CT}$" --filter "name=^pihole-uebersicht$" --format '{{.Names}}: {{.Status}}'
  if laeuft; then
    echo "DHCP aktiv:      $("${D[@]}" exec "$CT" pihole-FTL --config dhcp.active 2>/dev/null)"
    N="$("${D[@]}" exec "$CT" pihole-FTL sqlite3 -readonly /etc/pihole/gravity.db 'select count(*) from gravity' 2>/dev/null || true)"
    echo "Blockliste:      ${N:-0} Einträge"
    ! gravity_kaputt || gelb "gravity.db ist leer (0 Byte) – 'bash einrichten.sh' repariert sie (ANLEITUNG, Störungen)."
    echo "Test pi-hole.net: $(dns_test pi-hole.net)"
    echo "DHCP-Leases:     $("${D[@]}" exec "$CT" sh -c 'wc -l < /etc/pihole/dhcp.leases' 2>/dev/null || echo 0)"
  fi
  exit 0
fi

# ---------------------------------------------------------------- DHCP an/aus
if [ "$AKTION" = dhcp_an ]; then
  schritt "Pi-hole-DHCP einschalten"
  laeuft || abbruch "Pi-hole läuft nicht – erst 'bash einrichten.sh'."
  [ "$TROCKEN" = 1 ] || [ -n "$(dns_test pi-hole.net)" ] || abbruch "Pi-hole beantwortet keine DNS-Anfragen."
  # Läuft schon ein anderer DHCP-Server auf dem Pi?
  [ -z "$(port_belegt udp 67)" ] || abbruch "Port 67/udp ist auf dem Pi belegt: $(port_belegt udp 67)"
  dhcp_setzen true
  gruen "Pi-hole verteilt jetzt Adressen (192.168.0.150–250, Gateway $ROUTER_IP, DNS $PI_IP)."
  gelb  "JETZT SOFORT im Router (http://$ROUTER_IP): Seite 'Parameter des DHCP-Servers' → Schalter 'Lokaler DHCPv4-Server' AUS → Anwenden."
  gelb  "Dann am Handy WLAN aus/an und prüfen: DNS = $PI_IP. Details: ANLEITUNG.md, Schritt 5."
  exit 0
fi

if [ "$AKTION" = dhcp_aus ]; then
  schritt "Rückweg: Pi-hole-DHCP ausschalten"
  if laeuft; then dhcp_setzen false; gruen "Pi-hole-DHCP ist aus."; else gelb "Pi-hole läuft nicht – nichts auszuschalten."; fi
  gelb "Jetzt im Router (http://$ROUTER_IP) Schalter 'Lokaler DHCPv4-Server' wieder EIN → Anwenden."
  gelb "Geräte holen sich spätestens beim nächsten WLAN-Neuverbinden wieder eine Adresse vom Router."
  exit 0
fi

# ---------------------------------------------------------------- Neuinstallation
schritt "1/6 Vorprüfung"
command -v docker >/dev/null || abbruch "docker fehlt."
"${D[@]}" compose version >/dev/null 2>&1 || abbruch "'docker compose' (v2) fehlt."
IFACE="$(ip -4 route show default | awk '{print $5; exit}')"
[ -n "$IFACE" ] || abbruch "Keine Standardroute gefunden."
IST_IP="$(ip -4 -o addr show dev "$IFACE" | awk '{print $4}' | cut -d/ -f1 | head -1)"
echo "Netzwerk: $IFACE mit $IST_IP (Soll $PI_IP), Gateway $(ip -4 route show default | awk '{print $3; exit}')"
[ "$IST_IP" = "$PI_IP" ] || abbruch "Der Pi hat $IST_IP statt $PI_IP. PI_IP=$IST_IP setzen oder IP prüfen (Pi-hole-DHCP-Bereich ist .150–.250)."

schritt "2/6 Passwörter (.env)"
if [ ! -f "$DIR/.env" ]; then
  PW="$(head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 20)"
  if [ "$TROCKEN" = 1 ]; then echo "  [trockenlauf] .env mit neuem Admin-Passwort anlegen"
  else
    sed "s/^PIHOLE_PASSWORT=''/PIHOLE_PASSWORT='$PW'/" "$DIR/.env.beispiel" > "$DIR/.env"
    chmod 600 "$DIR/.env"
    NEUES_PW="$PW"
  fi
else
  echo ".env vorhanden – wird verwendet."
  grep -q "^PIHOLE_PASSWORT='..*'" "$DIR/.env" || abbruch "PIHOLE_PASSWORT in .env ist leer oder nicht in einfachen Anführungszeichen ('...')."
fi

schritt "Neues Image laden (vor dem Entfernen, damit ein Download-Fehler nichts kaputt macht)"
tu dc pull

schritt "3/6 Alte Installation sichern und entfernen"
STAMP="$(date +%Y%m%d-%H%M%S)"
SICH="$DIR/sicherung/$STAMP"
ALT="$("${D[@]}" ps -a --format '{{.Names}} {{.Image}}' | awk '$1=="pihole" || $2 ~ /^pihole\/pihole/ {print $1}' | sort -u)"
EIGEN=""
if laeuft || "${D[@]}" inspect "$CT" >/dev/null 2>&1; then
  WD="$("${D[@]}" inspect "$CT" --format '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' 2>/dev/null || true)"
  [ "$WD" = "$DIR" ] && EIGEN=1
fi
if [ -n "$EIGEN" ] && [ "$NEU" = 0 ]; then
  echo "Installation aus diesem Ordner gefunden – nur aktualisieren (für komplett neu: --neu)."
  ALT=""
fi
if [ -z "$ALT" ]; then
  echo "Kein alter Pi-hole-Container zu entfernen."
else
  tu mkdir -p "$SICH"
  for c in $ALT; do
    echo "Sichere $c …"
    if [ "$TROCKEN" = 1 ]; then echo "  [trockenlauf] docker inspect $c > $SICH/$c.inspect.json"
    else "${D[@]}" inspect "$c" > "$SICH/$c.inspect.json"; fi
    "${D[@]}" inspect "$c" --format '{{range .Mounts}}{{.Source}}{{"\n"}}{{end}}' | while read -r q; do
      [ -n "$q" ] || continue
      case "$q" in /|/etc|/home|/root|/var|/usr) gelb "  überspringe ungewöhnliche Quelle $q"; continue ;; esac
      n="$(echo "$q" | tr '/' '_' | sed 's/^_//')"
      tu sudo tar -czf "$SICH/$c.$n.tar.gz" -C "$(dirname "$q")" "$(basename "$q")"
    done
    tu "${D[@]}" rm -f "$c" >/dev/null
    gruen "  $c gesichert und entfernt."
  done
  [ "$TROCKEN" = 1 ] || sudo chown -R "$(id -u):$(id -g)" "$SICH"
  echo "Sicherung: $SICH"
  [ -n "$EIGEN" ] || echo "Hinweis: Die alten Datenordner bleiben unangetastet liegen (Pfade in .inspect.json). Erst nach erfolgreichem Test von Hand löschen."
fi
if [ -n "$EIGEN" ] && [ "$NEU" = 1 ] && [ -d "$DIR/etc-pihole" ]; then
  # Container ist oben schon gesichert und entfernt (inkl. etc-pihole als tar.gz)
  tu sudo rm -rf "$DIR/etc-pihole"
  gruen "Bisherige Daten aus diesem Ordner gelöscht (Sicherung liegt in $SICH) – Pi-hole startet leer."
fi

schritt "4/6 Ports prüfen"
FREMD=""
for p in "udp 53" "tcp 53" "tcp 8080" "tcp 8090"; do
  # shellcheck disable=SC2086
  b="$(port_belegt $p)"
  # Nur auf 8090 ist ein python-Prozess erlaubt (die eigene Übersicht bei Wiederholung)
  if [ -n "$b" ] && ! { [ "$p" = "tcp 8090" ] && echo "$b" | grep -q 'python'; }; then FREMD+="  $p: $b"$'\n'; fi
done
if [ -n "$FREMD" ]; then
  if [ "$TROCKEN" = 1 ]; then gelb "Belegt (im Trockenlauf nur Hinweis):"; printf '%s' "$FREMD"
  else rot "Belegte Ports:"; printf '%s' "$FREMD" >&2; abbruch "Ports freimachen (z. B. dnsmasq/systemd-resolved) und neu starten."; fi
else
  echo "53, 8080, 8090 frei."
fi

schritt "5/6 Feste IP für den Pi"
if command -v nmcli >/dev/null; then
  CON="$(nmcli -g GENERAL.CONNECTION device show "$IFACE" 2>/dev/null | head -1)"
  [ -n "$CON" ] || abbruch "Keine NetworkManager-Verbindung für $IFACE gefunden."
  METH="$(nmcli -g ipv4.method connection show "$CON")"
  if [ "$METH" = manual ] && nmcli -g ipv4.addresses connection show "$CON" | grep -q "$PI_IP/"; then
    echo "Verbindung '$CON' ist schon fest auf $PI_IP."
  else
    echo "Stelle Verbindung '$CON' ($IFACE) von '$METH' auf fest $PI_IP/$PREFIX um (IP bleibt gleich; SSH kann kurz haken)."
    tu sudo nmcli connection modify "$CON" ipv4.method manual ipv4.addresses "$PI_IP/$PREFIX" \
      ipv4.gateway "$ROUTER_IP" ipv4.dns "127.0.0.1 9.9.9.9" ipv4.ignore-auto-dns yes
    # reapply statt "connection up": Verbindung wird nicht abgebaut, SSH bleibt stehen
    tu sudo nmcli device reapply "$IFACE" >/dev/null || gelb "reapply fehlgeschlagen – Einstellung greift beim nächsten Neustart."
  fi
else
  gelb "nmcli fehlt – feste IP bitte von Hand setzen ($PI_IP/$PREFIX, Gateway $ROUTER_IP). Weiter ohne."
fi

schritt "6/6 Pi-hole starten"
tu mkdir -p "$DIR/etc-pihole"
tu dc up -d --remove-orphans
echo "Warte, bis Pi-hole antwortet und die Blockliste geladen ist (meist 1–3 min, höchstens etwa 10) …"
warte_auf_pihole || abbruch "Pi-hole antwortet nicht. Log: ${D[*]} logs $CT"
if [ "$TROCKEN" = 0 ]; then
  for versuch in 1 2; do
    for _ in $(seq 1 90); do
      N="$("${D[@]}" exec "$CT" pihole-FTL sqlite3 -readonly /etc/pihole/gravity.db 'select count(*) from gravity' 2>/dev/null || echo 0)"
      [ "${N:-0}" -gt 0 ] 2>/dev/null && break; sleep 2
    done
    # Beschädigte gravity.db (Datei da, aber keine Tabellen): einmal löschen und neu anlegen lassen
    if [ "$versuch" = 1 ] && ! [ "${N:-0}" -gt 0 ] 2>/dev/null && gravity_kaputt; then
      gelb "gravity.db ist leer (0 Byte) – wird beiseitegelegt und neu angelegt."
      "${D[@]}" stop "$CT" >/dev/null || abbruch "Pi-hole lässt sich nicht stoppen."
      sudo mv "$DIR/etc-pihole/gravity.db" "$DIR/etc-pihole/gravity.db.leer-$(date +%Y%m%d-%H%M%S)"
      sudo rm -f "$DIR/etc-pihole/gravity.db_temp"
      "${D[@]}" start "$CT" >/dev/null || abbruch "Pi-hole startet nicht wieder – sofort: ${D[*]} start $CT"
      warte_auf_pihole || abbruch "Pi-hole antwortet nach dem Neuanlegen nicht. Log: ${D[*]} logs $CT"
    else
      break
    fi
  done
  TESTDOM="$("${D[@]}" exec "$CT" pihole-FTL sqlite3 -readonly /etc/pihole/gravity.db 'select domain from gravity limit 1' 2>/dev/null || true)"
  if [ -n "$TESTDOM" ] && [ "$(dns_test "$TESTDOM")" = "0.0.0.0" ]; then
    gruen "DNS läuft, Blockliste mit ${N} Einträgen aktiv (Test: $TESTDOM → 0.0.0.0)."
  else
    gelb "DNS läuft, Blockliste noch nicht bestätigt – in einer Minute 'bash einrichten.sh --status'."
  fi
fi

echo
if [ "$TROCKEN" = 0 ] && [ "$("${D[@]}" exec "$CT" pihole-FTL --config dhcp.active 2>/dev/null | tr -d '[:space:]')" = true ]; then
  gruen "Fertig. Pi-hole beantwortet DNS und verteilt Adressen (DHCP an)."
else
  gruen "Fertig. Pi-hole beantwortet DNS, verteilt aber noch KEINE Adressen (DHCP aus)."
fi
echo "  Weboberfläche: http://$PI_IP:8080/admin"
echo "  Übersicht:     http://$PI_IP:8090"
if [ -n "${NEUES_PW:-}" ]; then
  echo "  Admin-Passwort: $NEUES_PW   (steht nur in $DIR/.env – notieren)"
fi
echo "Weiter mit ANLEITUNG.md, Schritt 4 (App-Passwort) und Schritt 5 (--dhcp-an + Router)."
