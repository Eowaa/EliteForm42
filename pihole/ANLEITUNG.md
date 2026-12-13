# Pi-hole fürs Heimnetz – Anleitung

Pi-hole läuft auf dem Pi 5 (192.168.0.139) als Docker-Container im Host-Netz. Er übernimmt zwei Aufgaben:

- **DNS:** Er filtert Werbung und Tracking für alle Geräte.
- **DHCP:** Er verteilt die IP-Adressen. Bei der Ersteinrichtung war das nötig, weil der Vodafone Ultra Hub 7 keinen eigenen DNS-Server an die Geräte weitergeben konnte.

**Netzaufbau seit 13.12.2026:**

- Vodafone Ultra Hub 7: 192.168.1.1, WLAN aus. Er kündigt sich per IPv6 selbst als DNS an, und das lässt sich nicht abschalten.
- FRITZ!Box 7530 AX dahinter: Internet über LAN 1, Heimnetz 192.168.0.1/24, eigener DHCP aus, IPv6 im Heimnetz aus. Damit kommt die DNS-Ankündigung des Hubs nicht ins Heimnetz.
- Pi an LAN 2 der FRITZ!Box. Alle anderen Geräte hängen im FRITZ!Box-WLAN oder an der FRITZ!Box.
- Die Router-Schritte in 3, 5 und 6 beschreiben die erste Einrichtung am Hub. Heute ist der Router im Heimnetz die FRITZ!Box unter `http://192.168.0.1`.

| Was | Adresse |
|---|---|
| Pi-hole-Weboberfläche | `http://192.168.0.139:8080/admin` |
| Übersichtsseite (Glas & Messing) | `http://192.168.0.139:8090` |
| HA-Ansicht auf dem Wandpanel | `/panel-wand/netz` (Chip „… % geblockt“ auf der Startseite) |

Feste Werte (in `docker-compose.yml`):

- Adressbereich für Geräte: **192.168.0.150–192.168.0.250**
- Gateway: 192.168.0.1
- Lease-Dauer: 12 h
- Upstream-DNS: Quad9 (9.9.9.9 / 149.112.112.112)

## Dateien

| Datei | Zweck |
|---|---|
| `docker-compose.yml` | Pi-hole v6 + Übersichtsseite |
| `einrichten.sh` | Neuinstallation, DHCP an/aus, Status (mit `--trockenlauf`) |
| `.env.beispiel` | Vorlage für die Passwörter. Die echte `.env` liegt nur auf dem Pi. |
| `dashboard/` | Übersichtsseite: `index.html` und `server.py` (Python ohne Zusatzpakete, nur lesend) |
| `test/attrappe.py` | Nachgebaute Pi-hole-API für Tests am PC |

---

## 1. Dateien auf den Pi holen

```bash
cd ~
git clone https://github.com/eowaa/eliteform42.git EliteForm42   # nur beim ersten Mal
cd ~/EliteForm42
git checkout claude/focused-hypatia-lcqbsd   # nur solange die Änderungen nicht in main sind
git pull
cd pihole
```

## 2. Probelauf (ändert nichts)

```bash
bash einrichten.sh --trockenlauf
```

Das Skript zeigt an, was es tun würde:

- welcher alte Pi-hole-Container gesichert und entfernt wird,
- ob die Ports 53, 8080 und 8090 frei sind,
- ob die IP-Adresse des Pi auf fest umgestellt wird.

Bricht es mit **ABBRUCH** ab, steht der Grund dabei. Den Grund klären, bevor es weitergeht.

## 3. Neu installieren

**Vorher im Router** (`http://192.168.0.1`, Tabelle **„Statisches DHCP – Heimnetzwerk“**) den Pi mit seiner MAC-Adresse auf **192.168.0.139** eintragen und **Anwenden**. Das Skript stellt den Pi gleich auf eine feste IP um; ab dann fragt er den Router nicht mehr nach einer Adresse. Ohne Reservierung könnte der Router .139 bis Schritt 5 (und nach einem Rückweg) an ein anderes Gerät vergeben. Die MAC zeigt `ip link` auf dem Pi (Zeile `link/ether` der Netzwerkkarte, mit der der Pi verbunden ist).

Am besten in `tmux` starten. Reißt die SSH-Verbindung beim Umstellen der IP ab, läuft das Skript trotzdem zu Ende, und du holst die Ausgabe mit `tmux attach` zurück:

```bash
sudo apt install -y tmux   # falls noch nicht vorhanden
tmux
bash einrichten.sh
```

Was dabei passiert:

1. **Alten Pi-hole sichern und entfernen.**
   - Die Sicherung liegt danach unter `pihole/sicherung/<Datum>/`: Containerkonfiguration als JSON und die Datenordner als `.tar.gz`. Alle Ausgaben des Skripts stehen zusätzlich in `pihole/einrichten.log`.
   - Die alten Datenordner selbst bleiben liegen. Erst löschen, wenn alles läuft.
2. **Feste IP für den Pi** über NetworkManager: 192.168.0.139/24, Gateway 192.168.0.1.
   - Der Pi fragt selbst zuerst seinen Pi-hole (127.0.0.1), ersatzweise Quad9. Fällt der Pi-hole aus, findet HA trotzdem ins Internet.
   - Eine SSH-Verbindung kann dabei kurz hängen.
3. **Pi-hole starten und prüfen.**
   - Das Skript wartet, bis Pi-hole antwortet.
   - Dann prüft es mit einer Domain aus der Blockliste, ob diese geblockt wird (Antwort `0.0.0.0`).

Am Ende zeigt das Skript das **Admin-Passwort** an. Es steht nur in `pihole/.env`, also notieren.

**Zu diesem Zeitpunkt verteilt Pi-hole noch keine Adressen.** Im Netz ändert sich noch nichts.

Test von einem PC im Heimnetz:

```bash
nslookup pi-hole.net 192.168.0.139
```

## 4. App-Passwort für Übersicht und Home Assistant

Pi-hole v6 empfiehlt für Programme ein eigenes App-Passwort statt des Admin-Passworts.

1. `http://192.168.0.139:8080/admin` öffnen und anmelden.
2. **Settings → Web interface / API** öffnen. Oben rechts von **Basic** auf **Expert** umschalten.
3. **Configure app password** wählen, das Passwort kopieren und speichern.
4. Auf dem Pi in `pihole/.env` eintragen (in einfachen Anführungszeichen):
   ```bash
   nano .env      # PIHOLE_APP_PASSWORT='…'
   sudo docker compose up -d
   ```

Dasselbe App-Passwort brauchst du in Schritt 7 für Home Assistant.

## 5. Pi-hole übernimmt DHCP (Router-Umstellung)

**Vorher wissen:** Alle Geräte bekommen **neue IP-Adressen** aus 192.168.0.150–.250. Feste Zuordnungen im Router gelten dann nicht mehr. Was per IP angesprochen wird (z. B. Integrationen in Home Assistant, Drucker, Kameras), kann danach nicht mehr erreichbar sein.

**Vorbereitung (5 Minuten):**

1. Im Router die **Geräteliste** öffnen und abfotografieren (Name, IP, MAC). Das ist deine Liste der bisherigen Adressen.
2. Geräte, die ihre bisherige IP behalten sollen, in Pi-hole unter **Settings → DHCP → Static DHCP leases** eintragen: MAC und IP. Die IP darf auch außerhalb von .150–.250 liegen (z. B. die bisherige).

Danach die beiden folgenden Schritte direkt nacheinander machen, damit nicht zwei DHCP-Server gleichzeitig laufen.

```bash
bash einrichten.sh --dhcp-an
```

Sofort danach im Router `http://192.168.0.1`:

1. Die Seite mit **„Parameter des DHCP-Servers“** öffnen. Es ist dieselbe Seite wie die Netzwerk-Einstellungen mit Gateway 192.168.0.1.
2. Schalter **„Lokaler DHCPv4-Server“** auf **aus** stellen.
3. **Anwenden** tippen.

**Test am Handy:**

1. WLAN aus- und wieder einschalten.
2. iPhone: Einstellungen → WLAN → (i):
   - IP-Adresse liegt zwischen 192.168.0.150 und .250,
   - unter **DNS konfigurieren** steht 192.168.0.139.
3. Am Windows-PC: `ipconfig /all` muss „DHCP-Server … 192.168.0.139“ und „DNS-Server … 192.168.0.139“ zeigen.

**Alle anderen Geräte** holen sich ihre neue Adresse spätestens, wenn ihre alte Router-Lease abläuft. Schneller geht es, wenn du sie neu startest oder neu mit dem WLAN verbindest. Das gilt vor allem für Smart-Home-Geräte, Soundbar, Fernseher und den Drucker.

In der Übersicht unter **„Geräte im Netz“** tauchen die Geräte nach und nach auf.

> Hat ein Gerät eine **feste IP von Hand** zwischen .150 und .250? Dann diese IP ändern oder in Pi-hole unter Settings → DHCP als „static lease“ eintragen.

## 6. IPv6 prüfen (sonst kann Werbung durchrutschen)

Der Router kann Geräten zusätzlich **sich selbst als IPv6-DNS** mitteilen. Diese Geräte fragen dann teilweise am Pi-hole vorbei.

So prüfst du das:

- **Windows:** In `ipconfig /all` darf unter „DNS-Server“ **nur 192.168.0.139** stehen, keine Adresse wie `fe80::…` oder `2a02:…`.
- **iPhone:** Unter „DNS konfigurieren“ darf nur 192.168.0.139 stehen.

Steht dort eine IPv6-Adresse:

- Im Router nach **IPv6**-Einstellungen für das Heimnetz suchen (z. B. „IPv6“, „DHCPv6“, „Router Advertisement“) und den IPv6-DNS abschalten, falls das möglich ist.
- Lässt es sich nicht abschalten, bleibt eine Lücke. Viele Anfragen laufen trotzdem über den Pi-hole, aber nicht alle.

> Am Ultra Hub 7 ließ es sich nicht abschalten. Gelöst ist das über die FRITZ!Box als Router dahinter, mit IPv6 im Heimnetz aus (siehe Netzaufbau oben). Taucht wieder eine `fe80::`-DNS-Adresse auf, hängt das Gerät wahrscheinlich doch im Hub-Netz.

## 7. Home Assistant: Integration und Ansicht „Netz“

1. Gibt es in HA unter **Einstellungen → Geräte & Dienste** schon eine Pi-hole-Integration? Dann diese **löschen**, weil sich die Zugangsdaten geändert haben.
2. **Integration hinzufügen → Pi-hole** wählen und eintragen:

   | Feld | Wert |
   |---|---|
   | Host | `192.168.0.139` |
   | Port | `8080` |
   | Passwort | App-Passwort aus Schritt 4 |
   | SSL | aus |

3. Den Namen „Pi-hole“ lassen. Davon hängen die Entitäts-IDs ab, etwa `switch.pi_hole` und `sensor.pi_hole_dns_queries`. Heißen sie anders: Die Liste steht oben in der Ansicht „Netz“ in `ha-panel/dashboards/panel.yaml`.
4. Panel-Dateien neu kopieren und HA neu starten:
   ```bash
   cd ~/EliteForm42/ha-panel && bash install-pi.sh
   sudo docker restart homeassistant
   ```
   `packages/panel.yaml` enthält zwei Hilfssensoren für den Verlauf. Die Pi-hole-Sensoren haben verschiedene Einheiten (Anfragen und Werbung); mit gemeinsamer Einheit zeigt HA beide Kurven in einem Diagramm statt in zwei.
5. Auf dem Wandpanel führt der Chip **„… % geblockt“** zur Ansicht **Netz**. Dort gibt es:
   - die Kennzahlen,
   - den Verlauf über 24 h,
   - den Schalter **Schutz** (mit Rückfrage),
   - **5 min Pause**.

## 8. Notfall: Pi oder Pi-hole fällt aus

Ohne DHCP bekommen Geräte nach Ablauf ihrer Lease (12 h) keine Adresse mehr. Sobald der Pi-hole ausfällt, scheitern außerdem alle DNS-Anfragen der Geräte.

**Rückweg in 1 Minute:**

1. Läuft der Pi noch: zuerst `bash einrichten.sh --dhcp-aus`, damit nicht zwei DHCP-Server gleichzeitig laufen.
2. FRITZ!Box `http://192.168.0.1` öffnen: **Heimnetz → Netzwerk → Netzwerkeinstellungen → IPv4-Einstellungen**. Dort **„DHCP-Server aktivieren“** einschalten. Der Bereich muss außerhalb von .139 liegen, z. B. 192.168.0.20–192.168.0.120. Das Feld **„Lokaler DNS-Server“** muss leer sein oder 192.168.0.1 enthalten, **nicht** 192.168.0.139. Sonst verteilt die FRITZ!Box den ausgefallenen Pi-hole als DNS, und es gibt trotzdem kein Internet. Dann **Übernehmen**. Den genauen Menüpfad kann FRITZ!OS je nach Version anders benennen.
3. Geräte neu mit dem WLAN verbinden. Am schnellsten geht das, wenn du in der FRITZ!Box das WLAN kurz aus- und wieder einschaltest. Ab dann läuft alles wieder, ohne Werbefilter. Das Wandpanel (Acer) kommt über USB-Tethering vom XREAL ins Netz. Deshalb das XREAL ebenfalls neu mit dem WLAN verbinden und das USB-Tethering einmal aus- und wieder einschalten.
4. Läuft der Pi-hole wieder: zuerst den DHCP-Server der FRITZ!Box **aus**, dann `bash einrichten.sh --dhcp-an`. Danach wieder das FRITZ!Box-WLAN kurz aus- und einschalten und das XREAL-Tethering neu starten. Sonst behalten die Geräte bis zu 10 Tage lang die FRITZ!Box als DNS und surfen ungefiltert.

Nur kurz filterfrei, etwa weil eine Seite nicht lädt: In der Ansicht **Netz** auf **5 min Pause** tippen.

## 9. Pflege

| Aufgabe | Befehl |
|---|---|
| Zustand | `bash einrichten.sh --status` |
| Update von Pi-hole und Übersicht | `bash einrichten.sh` (behält die Daten; nur `--neu` setzt alles zurück) |
| Blocklisten neu laden | `sudo docker exec pihole pihole -g` |
| Log | `sudo docker logs pihole --tail 50` |

**Blocklisten.** Standard ist die Liste von StevenBlack. Wer mehr blocken will, trägt in Pi-hole unter **Lists** z. B. HaGeZi „Multi NORMAL“ ein: `https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/multi.txt`. Danach `sudo docker exec pihole pihole -g` ausführen. Mehr Listen bedeuten mehr Fehlalarme. Kaputte Seiten über **Domains → Allow** freigeben.

**Vodafone-TV-Box (GigaTV).** Laut Berichten brauchen manche Boxen die DNS-Server von Vodafone. Mit dieser Box ist das hier **nicht getestet**. Streikt sie, zuerst mit **5 min Pause** prüfen, ob der Pi-hole die Ursache ist.

## Störungen

**Blockliste 0 Einträge, `pihole -g` meldet „no such table: adlist / info“.** Die Datei `gravity.db` ist leer oder beschädigt. Ist sie leer (0 Byte), erkennt `bash einrichten.sh` das und legt sie neu an. Von Hand geht es so (DNS und DHCP fallen dabei etwa 1 Minute aus):

```bash
sudo docker stop pihole
sudo rm -f ~/EliteForm42/pihole/etc-pihole/gravity.db ~/EliteForm42/pihole/etc-pihole/gravity.db_temp
sudo docker start pihole
sleep 90; bash einrichten.sh --status
```

Die Datenbank nur mit `pihole-FTL sqlite3 -readonly …` abfragen. Ohne `-readonly` legt sqlite3 eine leere Datei an, wenn Pi-hole sie noch nicht erzeugt hat. Genau dadurch entsteht dieser Fehler.

## Sicherheit

- Die Übersichtsseite (Port 8090) zeigt **ohne Anmeldung** Gerätenamen, IP- und MAC-Adressen. Sie ist nur für das Heimnetz und Tailscale gedacht.
  - Im Router **keine Portfreigabe** für 8080 oder 8090 einrichten.
  - Die Seite fragt den Pi-hole nur lesend ab. Das Passwort bleibt auf dem Pi.
- Pi-hole beantwortet nur Anfragen aus Netzen, die direkt am Pi anliegen (`listeningMode: local`). Er wird so nicht zum offenen Resolver.
- `.env`, `etc-pihole/` und `sicherung/` stehen in `.gitignore`. Diese Dateien nie ins Repo kopieren.

## Testen ohne Pi

```bash
python3 test/attrappe.py 18080 &
PIHOLE_URL=http://127.0.0.1:18080 PIHOLE_APP_PASSWORT=test PORT=18090 BIND=127.0.0.1 python3 dashboard/server.py
# Browser: http://127.0.0.1:18090  (Tag/Nacht erzwingen: ?thema=tag bzw. ?thema=nacht)
```
