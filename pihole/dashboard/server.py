#!/usr/bin/env python3
"""Pi-hole-Übersicht „Glas & Messing“ – kleiner Server ohne Fremdpakete.

- Liefert index.html und die Schrift aus.
- /daten holt alle Werte aus der Pi-hole-v6-API und gibt sie gesammelt als JSON zurück.
- Das Passwort bleibt hier auf dem Server; der Browser bekommt nie eine Sitzung.
- Nur lesende API-Abfragen (GET). Nichts kann über diese Seite verstellt werden.

Umgebungsvariablen:
  PIHOLE_URL            Standard http://127.0.0.1:8080
  PIHOLE_APP_PASSWORT   App-Passwort aus Pi-hole (empfohlen)
  PIHOLE_PASSWORT       Admin-Passwort (nur falls kein App-Passwort gesetzt)
  PORT / BIND           Standard 8090 / 0.0.0.0
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PIHOLE = os.environ.get("PIHOLE_URL", "http://127.0.0.1:8080").rstrip("/")
PASSWORT = os.environ.get("PIHOLE_APP_PASSWORT") or os.environ.get("PIHOLE_PASSWORT") or ""
PORT = int(os.environ.get("PORT", "8090"))
BIND = os.environ.get("BIND", "0.0.0.0")
ORDNER = Path(__file__).resolve().parent
CACHE_SEK = 5          # mehrere offene Browser lösen höchstens alle 5 s eine Abfrage aus
TIMEOUT = 3        # pro Anfrage
GESAMT_SEK = 8     # danach keine neuen Anfragen mehr (laufende dürfen noch fertig werden)

# Nur diese Endpunkte werden abgefragt (alle lesend).
ABFRAGEN = {
    "summary": "/api/stats/summary",
    "history": "/api/history",
    "top_erlaubt": "/api/stats/top_domains?count=8",
    "top_geblockt": "/api/stats/top_domains?blocked=true&count=8",
    "top_clients": "/api/stats/top_clients?count=8",
    "upstreams": "/api/stats/upstreams",
    "leases": "/api/dhcp/leases",
    "system": "/api/info/system",
    "sensors": "/api/info/sensors",
    "version": "/api/info/version",
    "blocking": "/api/dns/blocking",
}

DATEIEN = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/inter-latin.woff2": ("inter-latin.woff2", "font/woff2"),
}


class PiHole:
    """Hält eine API-Sitzung und meldet sich bei Bedarf neu an."""

    def __init__(self):
        self.sid = None
        self.lock = threading.Lock()
        self.cache = (0.0, None)
        self.sperre_bis = 0.0  # nach falschem Passwort 60 s keine neuen Anmeldeversuche

    def _anfrage(self, pfad, daten=None):
        kopf = {"Accept": "application/json"}
        body = None
        if daten is not None:
            body = json.dumps(daten).encode()
            kopf["Content-Type"] = "application/json"
        if self.sid:
            kopf["X-FTL-SID"] = self.sid
        req = urllib.request.Request(PIHOLE + pfad, data=body, headers=kopf,
                                     method="POST" if body else "GET")
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode() or "{}")

    def _anmelden(self):
        self.sid = None
        if not PASSWORT:
            return  # Pi-hole ohne Passwort: keine Sitzung nötig
        if time.time() < self.sperre_bis:
            raise RuntimeError("Anmeldung am Pi-hole abgelehnt – App-Passwort in .env prüfen")
        try:
            antwort = self._anfrage("/api/auth", {"password": PASSWORT})
        except urllib.error.HTTPError as e:
            if e.code not in (400, 401, 403):
                raise
            antwort = {}
        sitzung = antwort.get("session", {})
        if not sitzung.get("valid"):
            self.sperre_bis = time.time() + 60
            raise RuntimeError("Anmeldung am Pi-hole abgelehnt – App-Passwort in .env prüfen")
        self.sid = sitzung.get("sid")

    def _get(self, pfad):
        try:
            return self._anfrage(pfad)
        except urllib.error.HTTPError as e:
            if e.code != 401:
                raise
            self._anmelden()          # Sitzung abgelaufen: einmal neu anmelden
            return self._anfrage(pfad)

    def daten(self):
        with self.lock:
            zeit, alt = self.cache
            if alt is not None and time.time() - zeit < CACHE_SEK:
                return alt
            ende = time.time() + GESAMT_SEK
            if PASSWORT and not self.sid:
                self._anmelden()
            ergebnis = {"zeit": int(time.time()), "fehler": {}}
            for name, pfad in ABFRAGEN.items():
                if time.time() > ende:   # Pi-hole hängt: Rest nicht mehr abfragen
                    ergebnis["fehler"][name] = "Zeitueberschreitung"
                    continue
                try:
                    ergebnis[name] = self._get(pfad)
                except Exception as e:  # einzelne Teile dürfen fehlen
                    ergebnis["fehler"][name] = type(e).__name__
            if len(ergebnis["fehler"]) == len(ABFRAGEN):
                raise RuntimeError("Pi-hole nicht erreichbar")
            self.cache = (time.time(), ergebnis)
            return ergebnis


PI = PiHole()


class Handler(BaseHTTPRequestHandler):
    server_version = "pihole-uebersicht"
    sys_version = ""

    def _senden(self, code, inhalt, typ):
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(inhalt)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "script-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                         "frame-ancestors 'self'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(inhalt)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        pfad = self.path.split("?", 1)[0]
        if pfad == "/daten":
            try:
                inhalt = json.dumps(PI.daten()).encode()
                self._senden(200, inhalt, "application/json")
            except Exception as e:
                inhalt = json.dumps({"fehler_gesamt": str(e)}).encode()
                self._senden(502, inhalt, "application/json")
            return
        if pfad in DATEIEN:
            datei, typ = DATEIEN[pfad]
            try:
                self._senden(200, (ORDNER / datei).read_bytes(), typ)
            except OSError:
                self._senden(404, b"fehlt", "text/plain; charset=utf-8")
            return
        self._senden(404, b"nicht gefunden", "text/plain; charset=utf-8")

    def log_message(self, fmt, *args):  # nur Fehler ins Log
        if args and str(args[1]).startswith(("4", "5")):
            sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    print(f"Übersicht auf http://{BIND}:{PORT} – Pi-hole: {PIHOLE} – "
          f"{'mit' if PASSWORT else 'ohne'} Passwort", flush=True)
    ThreadingHTTPServer((BIND, PORT), Handler).serve_forever()
