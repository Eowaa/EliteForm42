#!/usr/bin/env python3
"""Nachgebaute Pi-hole-v6-API für Tests und Vorschaubilder (keine echten Daten).

Aufruf: python3 attrappe.py [port]   (Standard 18080, Passwort "test")
Verhält sich bei /api/auth und X-FTL-SID wie Pi-hole v6: ohne gültige Sitzung 401.
"""
import json
import math
import random
import secrets
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PASSWORT = "test"
SITZUNGEN = set()
ZAEHLER = {"auth": 0, "get": 0, "abgelehnt": 0}
random.seed(4)
JETZT = int(time.time())

ERLAUBT = ["connectivitycheck.gstatic.com", "api.home-assistant.io", "i.ytimg.com",
           "time.apple.com", "www.google.com", "graph.facebook.com", "spotify.com",
           "login.microsoftonline.com"]
GEBLOCKT = ["doubleclick.net", "app-measurement.com", "googleads.g.doubleclick.net",
            "graph.instagram.com", "telemetry.sdk.inmobi.com", "ads.tiktok.com",
            "browser.events.data.msn.com", "metrics.icloud.com"]
CLIENTS = [("192.168.0.139", "pi5.lan"), ("192.168.0.151", "iphone.lan"),
           ("192.168.0.152", "macbook.lan"), ("192.168.0.160", "soundbar.lan"),
           ("192.168.0.163", "fernseher.lan"), ("192.168.0.170", "luftreiniger.lan"),
           ("192.168.0.171", "govee.lan"), ("192.168.0.180", "p1s-drucker.lan")]


def history():
    out = []
    start = JETZT - JETZT % 600 - 24 * 3600
    for i in range(144):
        t = start + i * 600
        h = (t // 3600 + 1) % 24
        tag = 0.25 + 0.75 * max(0.0, math.sin((h - 6) / 18 * math.pi))
        total = int(60 + 380 * tag * random.uniform(.8, 1.2))
        blocked = int(total * random.uniform(.12, .24))
        cached = int((total - blocked) * .45)
        out.append({"timestamp": t, "total": total, "blocked": blocked,
                    "cached": cached, "forwarded": total - blocked - cached})
    return {"history": out}


HIST = history()
TOTAL = sum(x["total"] for x in HIST["history"])
BLOCKED = sum(x["blocked"] for x in HIST["history"])


def antwort(pfad, q):
    if pfad == "/api/stats/summary":
        return {"queries": {"total": TOTAL, "blocked": BLOCKED,
                            "percent_blocked": round(BLOCKED / TOTAL * 100, 1),
                            "unique_domains": 1843, "forwarded": int(TOTAL * .42),
                            "cached": int(TOTAL * .4), "frequency": 0.9},
                "clients": {"active": 11, "total": 17},
                "gravity": {"domains_being_blocked": 168204, "last_update": JETZT - 3 * 86400}}
    if pfad == "/api/history":
        return HIST
    if pfad == "/api/stats/top_domains":
        n = int(q.get("count", ["10"])[0])
        liste = GEBLOCKT if q.get("blocked", ["false"])[0] == "true" else ERLAUBT
        basis = 2400 if liste is ERLAUBT else 900
        return {"domains": [{"domain": d, "count": int(basis / (i + 1) ** .8)}
                            for i, d in enumerate(liste[:n])],
                "total_queries": TOTAL, "blocked_queries": BLOCKED}
    if pfad == "/api/stats/top_clients":
        return {"clients": [{"ip": ip, "name": n, "count": int(5200 / (i + 1) ** .9)}
                            for i, (ip, n) in enumerate(CLIENTS)],
                "total_queries": TOTAL, "blocked_queries": BLOCKED}
    if pfad == "/api/stats/upstreams":
        return {"upstreams": [
            {"ip": "blocklist", "name": "blocklist", "port": -1, "count": BLOCKED,
             "statistics": {"response": 0, "variance": 0}},
            {"ip": "cache", "name": "cache", "port": -1, "count": int(TOTAL * .4),
             "statistics": {"response": 0, "variance": 0}},
            {"ip": "9.9.9.9", "name": "dns9.quad9.net", "port": 53, "count": int(TOTAL * .25),
             "statistics": {"response": 0.0183, "variance": 0.004}},
            {"ip": "149.112.112.112", "name": "dns.quad9.net", "port": 53,
             "count": int(TOTAL * .17), "statistics": {"response": 0.0211, "variance": 0.005}}],
            "forwarded_queries": int(TOTAL * .42), "total_queries": TOTAL}
    if pfad == "/api/dhcp/leases":
        return {"leases": [{"expires": JETZT + random.randint(600, 43000), "name": n.split(".")[0],
                            "hwaddr": "02:00:00:%02x:%02x:%02x" % (i, i * 3, i * 7), "ip": ip,
                            "clientid": "*"} for i, (ip, n) in enumerate(CLIENTS[1:], 1)]}
    if pfad == "/api/info/system":
        return {"system": {"uptime": 3 * 86400 + 7 * 3600 + 1260,
                           "memory": {"ram": {"total": 8245312, "free": 3011000, "used": 2876400,
                                              "available": 5368912, "%used": 34.9}},
                           "procs": 214,
                           "cpu": {"nprocs": 4, "%cpu": 6.4,
                                   "load": {"raw": [0.31, 0.28, 0.25], "percent": [7.75, 7.0, 6.25]}},
                           "ftl": {"%mem": 0.6, "%cpu": 0.8}}}
    if pfad == "/api/info/sensors":
        return {"sensors": {"list": [], "cpu_temp": 47.8, "hot_limit": 60.0, "unit": "C"}}
    if pfad == "/api/info/version":
        v = {"local": {"version": "v6.3"}, "remote": {"version": "v6.3"}}
        return {"version": {"core": v, "web": v,
                            "ftl": {"local": {"version": "v6.4"}, "remote": {"version": "v6.4.1"}},
                            "docker": {"local": "2026.11.0", "remote": "2026.12.0"}}}
    if pfad == "/api/dns/blocking":
        return {"blocking": "enabled", "timer": None}
    return None


class H(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        if self.path != "/api/auth":
            return self._json(405, {"error": "nur lesend"})
        n = int(self.headers.get("Content-Length", 0))
        daten = json.loads(self.rfile.read(n) or b"{}")
        ZAEHLER["auth"] += 1
        if daten.get("password") != PASSWORT:
            return self._json(401, {"session": {"valid": False, "sid": None,
                                                "message": "password incorrect"}})
        sid = secrets.token_urlsafe(16)
        SITZUNGEN.add(sid)
        return self._json(200, {"session": {"valid": True, "sid": sid, "validity": 1800}})

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/_zaehler":
            return self._json(200, ZAEHLER)
        if u.path == "/_abmelden_alle":     # Test: Sitzungsablauf simulieren
            SITZUNGEN.clear()
            return self._json(200, {"ok": True})
        if self.headers.get("X-FTL-SID") not in SITZUNGEN:
            ZAEHLER["abgelehnt"] += 1
            return self._json(401, {"error": {"key": "unauthorized"}})
        ZAEHLER["get"] += 1
        a = antwort(u.path, parse_qs(u.query))
        return self._json(200, a) if a is not None else self._json(404, {"error": "?"})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18080
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
