# Wandpanel „Glas & Messing“ für Home Assistant

Dashboard für das Acer-Panel (1280×800, Chromium-Kiosk). Läuft auf Home Assistant 2026.12 (Container).

## Inhalt

| Datei | Zweck |
|---|---|
| `themes/panel_e.yaml` | Themes „Panel E Tag“ und „Panel E Nacht“ inkl. bewegtem Hintergrund (card-mod) |
| `dashboards/panel.yaml` | Dashboard (YAML-Modus), Kiosk nur für Nicht-Admins |
| `packages/panel.yaml` | Automation Theme nach Sonnenstand, Lichtgruppe „Hidden Room alle“ |
| `www/panel-fonts.js`, `www/fonts/inter-latin.woff2` | Schrift Inter lokal, ohne Internet |
| `install-pi.sh` | Kopiert die Dateien in den HA-Konfigurationsordner (mit Sicherung) |
| `config-pi.sh` | Ergänzt `configuration.yaml` (Sicherung, `check_config`, bei Fehler zurück, sonst HA-Neustart) |

## Voraussetzungen

Über **Einstellungen → Marketplace** installieren: **Mushroom**, **card-mod**, **kiosk-mode**.

## Einträge in `configuration.yaml`

`config-pi.sh` trägt das automatisch ein, wenn `homeassistant:`, `lovelace:` und `extra_module_url` noch fehlen. Sonst von Hand:

Nur ergänzen, was fehlt. Gibt es einen Schlüssel schon (z. B. `homeassistant:` oder `frontend:`), die Zeilen dort einfügen statt einen zweiten Block anzulegen.

```yaml
homeassistant:
  packages: !include_dir_named packages

frontend:
  themes: !include_dir_merge_named themes
  extra_module_url:
    - /local/community/lovelace-card-mod/card-mod.js   # Pfad laut Marketplace prüfen
    - /local/panel-fonts.js

lovelace:
  dashboards:
    panel-wand:
      mode: yaml
      filename: dashboards/panel.yaml
      title: Panel
      icon: mdi:tablet-dashboard
      show_in_sidebar: true
```

Danach HA neu starten. Mushroom und kiosk-mode trägt der Marketplace selbst als Ressourcen ein.

## Panel-Benutzer

- Eigener Benutzer **ohne Adminrechte** (sonst greift der Kiosk nicht).
- Profil: Sprache Deutsch, Theme **„Backend-ausgewählt“** (sonst wirkt die Tag/Nacht-Automation nicht).
- Kiosk-URL: `http://192.168.0.139:8123/panel-wand/home`
- Notausgang: `…/panel-wand/home?disable_km`

**Wichtig:** Die Automation setzt das *Backend-Theme*. Das gilt für jedes Profil mit „Backend-ausgewählt“ (Standard), also auch für Handy und PC. Dort im Profil ein festes Theme wählen, wenn sie nicht mitwechseln sollen.

## Schrift

Inter (rsms.me/inter), SIL Open Font License 1.1 – frei nutzbar und weitergebbar.

## Platzhalter

Bis Govee und der Xiaomi-Luftreiniger eingebunden sind, stehen dort Platzhalter:
`light.govee_hidden_room`, `fan.luftreiniger`, `sensor.luftreiniger_pm2_5`.
