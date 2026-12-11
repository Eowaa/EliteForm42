# -*- coding: utf-8 -*-
"""
Wandhalterung fuer das Acer-Tablet (Aspire Switch 11, SW5-111 -- Modell noch per
DMI zu bestaetigen) als Kiosk-Panel im Querformat. Version v1 -- alle Masse in mm.

PRINZIP
  Zwei gleiche Halter bei 1/4 und 3/4 der Tabletbreite. Jeder Halter ist ein Profil
  (Ruecken + untere Schiene + oberer Haken), das nur Unter- und Oberkante greift.
  Beide Seitenkanten bleiben frei -- dort sitzen alle Buchsen und Tasten.
  Zwei kleine Seitenstopper neben den unteren Ecken verhindern, dass das Tablet
  seitlich aus den Haltern rutscht (z. B. durch Kabelzug).

  Einhaengen: Oberkante schraeg von unten hinter die oberen Lippen schieben,
  Tablet bis an die Decke anheben, unten ueber die Schienenlippe schwenken,
  absenken. Ob das fuer jede Tablethoehe im Bereich H_MIN..H_MAX geht, prueft
  pruefe_einhaengen() mit einer Bahnsuche (Schnitt in der Z/Y-Ebene, Tablet
  rundum um TOL aufgedickt, scharfe Kanten).

BEZUGSSYSTEM (Einbaulage)
  X = 0  linke Tabletkante von vorn gesehen, +X nach rechts
  Y = 0  Unterkante des Tablets (Dock-Kante), +Y nach oben
  Z = 0  Wand, +Z zum Betrachter

Masse mit '# ANNAHME' sind nicht gemessen.
"""
import os
from collections import deque
import numpy as np
import shapely
import trimesh
from shapely.geometry import Polygon, box as sbox
from shapely import affinity
from trimesh.creation import extrude_polygon

ENG = "manifold"
OUT = os.path.dirname(os.path.abspath(__file__))
VER = "v1"

# =====================================================================
# 1. PARAMETER
# =====================================================================

# --- Tablet ------------------------------------------------------------
T_B        = 298.0   # Breite. Bandmass ~300 (Foto), Datenblatt 298 -- unkritisch
T_DICKE_U  = 12.0    # gemessen (Wajdi, Messschieber): Dicke an der Unterkante
T_DICKE_O  = 11.0    # gemessen (Wajdi, Messschieber): Dicke an der Oberkante
H_MIN      = 190.0   # Tablethoehe gemessen ~192,5 (Bandmass flach, +-1; Datenblatt 192,4)
H_MAX      = 194.5   # Bereich so gelegt, dass 192,5 mittig mit Reserve liegt
BLENDE_O   = 19.0    # ANNAHME schwarze Blende oben bis zur Touchflaeche (Foto ~19)

# --- Druck / Toleranz (PETG, Duese 0,4) --------------------------------
SPIEL_U    = 1.0     # Spiel in Dickenrichtung unten (gleicht auch Wandunebenheit aus)
SPIEL_O    = 2.0     # Spiel oben: Platz zum Schraegeinhaengen
TOL        = 0.15    # Bahnsuche: Tablet rundum so viel dicker (Druck-/Messfehler)
R_AUSSEN   = 1.0     # Verrundung der Aussenkanten

# --- Halterprofil ------------------------------------------------------
RUECKEN    = 5.0     # Staerke des Rueckens (Klebeseite)
BODEN      = 4.0     # Boden unter der Tabletunterkante
DECKE      = 3.0     # Decke ueber dem Hubraum
LIPPE_U_T  = 2.5     # Staerke der Schienenlippe
LIPPE_O_T  = 3.0     # Staerke der oberen Lippe
LIPPE_U_H  = 4.0     # Schienenlippe ueber der Unterkante
UEBERDECK  = 4.5     # Ueberdeckung der oberen Lippe auf der Blende bei H_MIN (davon 1,0 Fase)
HUB_REST   = 1.5     # so weit kommt die Unterkante beim Anheben ueber die Schienenlippe
FASE       = 1.0     # Einfuehrfasen an beiden Lippen
HALTER_B   = 32.0    # Breite eines Halters (in X)
HALTER_X   = (T_B/4, 3*T_B/4)   # Mitten der Halter
PROBE_B    = 8.0     # Breite der Passprobe

# --- Seitenstopper (neben den unteren Ecken, mit dem Tablet als Lehre gesetzt) ---
STOP_X     = 50.0    # Ausdehnung nach aussen (Platz fuer einen Powerstrip quer)
STOP_Y     = 25.0    # Hoehe, sitzt bei Y = 2..27 (DC-Buchse rechts erst ab ~56)
STOP_Z     = 15.0    # Tiefe ab Wand (Tablet vorn bei 17..18)
KERBE_X0   = 4.0     # Kabelkerbe: Abstand ab der Tablet-Seite des Stoppers
KERBE_B    = 9.0     # Breite (DC- und USB-Kabel nebeneinander)
KERBE_RUECK = 4.0    # Steg hinter der Kerbe (Klebeseite bleibt ganz)

# --- abgeleitet --------------------------------------------------------
def _ableiten():
    global SPALT_U, SPALT_O, HUB, DECKE_Y, LIPPE_O_Y, Z_LIPPE_U, Z_LIPPE_O
    SPALT_U   = T_DICKE_U + SPIEL_U
    SPALT_O   = T_DICKE_O + SPIEL_O
    HUB       = LIPPE_U_H + HUB_REST            # noetiges Anheben inkl. Rest
    DECKE_Y   = H_MAX + HUB                     # Unterseite der Decke
    LIPPE_O_Y = H_MIN - UEBERDECK               # Unterkante der oberen Lippe
    Z_LIPPE_U = RUECKEN + SPALT_U               # Innenflaeche Schienenlippe
    Z_LIPPE_O = RUECKEN + SPALT_O               # Innenflaeche obere Lippe
_ableiten()

def setze(**kw):
    """Parameter fuer Gegenproben aendern; gibt die alten Werte zurueck."""
    alt = {k: globals()[k] for k in kw}
    globals().update(kw)
    _ableiten()
    return alt

# =====================================================================
# 2. GEOMETRIE
# =====================================================================
def profil():
    """Querschnitt des Halters in der (Z, Y)-Ebene."""
    zf_u = Z_LIPPE_U + LIPPE_U_T
    zf_o = Z_LIPPE_O + LIPPE_O_T
    pts = [
        (0.0, -BODEN),
        (zf_u, -BODEN),
        (zf_u, LIPPE_U_H),
        (Z_LIPPE_U + FASE, LIPPE_U_H),
        (Z_LIPPE_U, LIPPE_U_H - FASE),
        (Z_LIPPE_U, 0.0),
        (RUECKEN, 0.0),
        (RUECKEN, DECKE_Y),
        (Z_LIPPE_O, DECKE_Y),
        (Z_LIPPE_O, LIPPE_O_Y + FASE),
        (Z_LIPPE_O + FASE, LIPPE_O_Y),
        (zf_o, LIPPE_O_Y),
        (zf_o, DECKE_Y + DECKE),
        (0.0, DECKE_Y + DECKE),
    ]
    # nur konvexe Ecken verrunden (Innenecken bleiben scharf)
    return Polygon(pts).buffer(-R_AUSSEN, join_style=1).buffer(R_AUSSEN, join_style=1)

PERM = np.array([[0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1]], float)

def _einbau(m, x0):
    m.apply_transform(PERM)       # lokal (Z, Y, Breite) -> (X, Y, Z)
    if m.volume < 0:
        m.invert()
    m.apply_translation([x0, 0, 0])
    return m

def halter_drucklage(breite):
    """Profil liegt auf dem Bett, Breite zeigt nach oben -> keine Ueberhaenge."""
    m = extrude_polygon(profil(), breite)
    m.apply_translation(-m.bounds[0])
    return m

def halter_einbau(breite, x_mitte):
    return _einbau(extrude_polygon(profil(), breite), x_mitte - breite/2)

def stopper_drucklage():
    """Klotz, Klebeseite (Wandseite) auf dem Bett. Lokal: x ab Tablet-Seite nach aussen,
    y = Hoehe, z = Tiefe ab Wand. Senkrechte Kabelkerbe, vorn offen -> keine Ueberhaenge."""
    p = sbox(0, 0, STOP_X, STOP_Y).buffer(-2, join_style=1).buffer(2, join_style=1)
    m = extrude_polygon(p, STOP_Z)
    k = trimesh.creation.box(extents=[KERBE_B, STOP_Y + 2, STOP_Z],
                             transform=trimesh.transformations.translation_matrix(
                                 [KERBE_X0 + KERBE_B/2, STOP_Y/2, KERBE_RUECK + STOP_Z/2]))
    return trimesh.boolean.difference([m, k], engine=ENG)

def tablet_poly(h, zc=RUECKEN, yc=None, th=0.0, tol=0.0):
    """Tablet-Querschnitt. (zc, yc) = obere hintere Ecke, th = Neigung [rad],
    positiv: Unterkante von der Wand weg. Lokal: u = Dicke, v = Hoehe ab Unterkante."""
    if yc is None:
        yc = h
    p = Polygon([(0, 0), (T_DICKE_U, 0), (T_DICKE_O, h), (0, h)])
    if tol:
        p = p.buffer(tol, join_style=2)
    p = affinity.translate(p, 0, -h)                       # obere hintere Ecke -> Ursprung
    p = affinity.rotate(p, th, origin=(0, 0), use_radians=True)
    return affinity.translate(p, zc, yc)

WAND = sbox(-100, -100, 0, 400)

# =====================================================================
# 3. PRUEFUNGEN
# =====================================================================
def pruefe_einhaengen(h, tol=TOL, dz=0.25, dy=0.25, dth=np.radians(0.1)):
    """Bahnsuche im Konfigurationsraum (zc, yc, th) der oberen hinteren Ecke.
    Start: Oberkante noch unter der oberen Lippe. Ziel: senkrecht, Unterkante
    ueber der Schienenlippe. Danach senkrechtes Absenken (eigene Pruefung)."""
    prof = profil()
    hind = shapely.union(prof, WAND)
    zs = np.arange(RUECKEN - 0.5, RUECKEN + 4.0 + 1e-9, dz)
    ys = np.arange(LIPPE_O_Y - 8.0, max(DECKE_Y, h + LIPPE_U_H + 0.5) + 1e-9, dy)
    ths = np.arange(0.0, np.radians(14.0) + 1e-9, dth)
    frei = np.zeros((len(zs), len(ys), len(ths)), bool)
    for i, z in enumerate(zs):
        for k, t in enumerate(ths):
            polys = [tablet_poly(h, z, y, t, tol) for y in ys]
            frei[i, :, k] = ~shapely.intersects(polys, hind) | \
                (shapely.area(shapely.intersection(polys, hind)) < 1e-6)
    start = [(i, j, k) for i in range(len(zs)) for j in range(len(ys)) for k in range(len(ths))
             if frei[i, j, k] and ys[j] <= LIPPE_O_Y - 3.0]
    ziel_y = h + LIPPE_U_H + 0.5
    seen = np.zeros_like(frei)
    vor = {}
    q = deque(start)
    for s in start:
        seen[s] = True
    while q:
        i, j, k = q.popleft()
        if k == 0 and ys[j] >= ziel_y:
            bahn, n = [], (i, j, k)
            while n is not None:
                bahn.append((zs[n[0]], ys[n[1]], ths[n[2]]))
                n = vor.get(n)
            return True, bahn[::-1], None
        for di, dj, dk in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            a, b, c = i + di, j + dj, k + dk
            if 0 <= a < len(zs) and 0 <= b < len(ys) and 0 <= c < len(ths) \
                    and frei[a, b, c] and not seen[a, b, c]:
                seen[a, b, c] = True
                vor[(a, b, c)] = (i, j, k)
                q.append((a, b, c))
    return False, None, None

def pruefe_absenken(h, tol=TOL):
    """Senkrecht von 'angehoben' bis 'sitzt' -- darf nirgends anstossen."""
    prof = profil()
    for y0 in np.arange(0.0, LIPPE_U_H + 0.5 + 0.01, 0.25):
        p = tablet_poly(h, RUECKEN + tol + 0.01, h + y0 + tol + 0.01, 0.0, tol)
        if p.intersection(prof).area > 1e-6:
            return False
    return True

def kippspiel(h):
    """Eingesetzt: wie weit kippt die Oberkante nach vorn, bevor die obere Lippe faengt.
    Naeherung atan(Spiel oben / Hoehe), Unterkante bleibt hinten; kein Geometrietest."""
    return np.degrees(np.arctan(SPIEL_O / h))

def isec_vol(a, b):
    v = trimesh.boolean.intersection([a, b], engine=ENG)
    return v.volume if (v is not None and len(v.faces)) else 0.0

# =====================================================================
# 4. LAUF
# =====================================================================
if __name__ == "__main__":
    ok = True
    def meld(text, gut):
        global ok
        ok = ok and gut
        print("   %-58s %s" % (text, "OK" if gut else "FEHLER"))

    druck = halter_drucklage(HALTER_B)
    probe = halter_drucklage(PROBE_B)
    stop = stopper_drucklage()
    halter = [halter_einbau(HALTER_B, x) for x in HALTER_X]

    print("-" * 78)
    for n, m in (("Halter", druck), ("Passprobe", probe), ("Seitenstopper", stop)):
        print("%-14s wasserdicht=%-5s Volumen=%7.0f mm^3 (voll ~%3.0f g PETG)  %.1f x %.1f, Hoehe %.1f"
              % (n, m.is_watertight, m.volume, m.volume * 1.27e-3, *m.extents))
        if not m.is_watertight or m.volume <= 0:
            ok = False

    print("-" * 78)
    print("Einhaengen (Bahnsuche, Tablet +%.2f mm rundum, scharfe Kanten):" % TOL)
    for h in (H_MIN, 192.5, H_MAX):
        geht, z, y = pruefe_einhaengen(h)
        meld("H = %.1f: schraeg einhaengen bis senkrecht ueber der Schiene" % h, geht)
        meld("H = %.1f: senkrecht absenken bis zum Sitz" % h, pruefe_absenken(h))
    # Gegenproben: mit zu wenig Spiel oben muss die Suche scheitern, sonst sagt sie nichts
    # Achtung: T_DICKE_* aendert ueber SPALT auch den Halter -> SPIEL gegenrechnen
    alt = setze(T_DICKE_U=SPALT_U + 0.2, SPIEL_U=-0.2)       # Spalt bleibt 13,0
    geht = pruefe_absenken(192.5)
    setze(**alt)
    meld("Gegenprobe: Unterkante 0,2 mm dicker als der Spalt darf NICHT absenken", not geht)
    alt = setze(SPIEL_O=1.0)
    geht, _, _ = pruefe_einhaengen(192.5)
    setze(**alt)
    meld("Gegenprobe: SPIEL_O = 1,0 bei H = 192,5 darf NICHT gehen", not geht)
    print("Reserve bei der gemessenen Hoehe 192,5 (nur Info):")
    for kw, txt in (({"SPIEL_O": 1.5}, "SPIEL_O 1,5 statt 2,0 (Spalt 0,5 zu eng gedruckt)"),):
        alt = setze(**kw)
        geht, _, _ = pruefe_einhaengen(192.5)
        setze(**alt)
        print("   %-58s %s" % (txt, "geht" if geht else "geht nicht"))
    for tol in (0.3, 0.4):
        geht, _, _ = pruefe_einhaengen(192.5, tol=tol)
        print("   %-58s %s" % ("Tablet rundum +%.1f mm" % tol, "geht" if geht else "geht nicht"))
    for h in (H_MAX + 0.5, H_MAX + 1.0):
        geht, _, _ = pruefe_einhaengen(h)
        print("   %-58s %s" % ("H = %.1f (ueber H_MAX)" % h, "geht" if geht else "geht nicht"))

    print("-" * 78)
    print("Halt im eingesetzten Zustand:")
    for h in (H_MIN, H_MAX):
        meld("H = %.1f: Oberkante kippt hoechstens %.2f Grad nach vorn (Klappern)" % (h, kippspiel(h)),
             kippspiel(h) < 1.0)
    for h in (H_MIN, H_MAX):
        meld("H = %.1f: obere Lippe ueberdeckt %.1f mm Blende (min 3, max %.0f)"
             % (h, h - LIPPE_O_Y - FASE, BLENDE_O - 3),
             3.0 - 0.01 <= h - LIPPE_O_Y - FASE and h - LIPPE_O_Y <= BLENDE_O - 3)

    print("-" * 78)
    print("Kollision 3D gegen Tablet (eingesetzt, H_MIN und H_MAX):")
    for h in (H_MIN, H_MAX):
        t = _einbau(extrude_polygon(tablet_poly(h, RUECKEN + 0.01, h + 0.01), T_B), 0.0)
        vv = sum(isec_vol(hh, t) for hh in halter)
        meld("H = %.1f: Ueberschneidung %.3f mm^3 (Grenze 0,05)" % (h, vv), vv < 0.05)
    t14 = Polygon([(RUECKEN + 0.01, 0.01), (RUECKEN + 14, 0.01), (RUECKEN + 14, 190), (RUECKEN + 0.01, 190)])
    vv = sum(isec_vol(hh, _einbau(extrude_polygon(t14, T_B), 0.0)) for hh in halter)
    meld("Gegenprobe 14 mm dickes Tablet muss kollidieren (%.0f mm^3)" % vv, vv > 1.0)

    print("-" * 78)
    print("Masse:")
    print("   Spiel Dicke unten / oben           : %.1f / %.1f mm" % (SPIEL_U, SPIEL_O))
    print("   Schienenlippe                      : %.1f hoch, %.1f vor dem Glas"
          % (LIPPE_U_H, Z_LIPPE_U + LIPPE_U_T - (RUECKEN + T_DICKE_U)))
    print("   obere Lippe                        : Unterkante Y=%.1f, %.1f vor dem Glas"
          % (LIPPE_O_Y, Z_LIPPE_O + LIPPE_O_T - (RUECKEN + T_DICKE_O)))
    print("   Decke Unterseite                   : Y=%.1f (Anheben bis %.1f mm moeglich bei H_MAX)"
          % (DECKE_Y, DECKE_Y - H_MAX))
    print("   Halter                             : X = %.1f..%.1f und %.1f..%.1f"
          % (HALTER_X[0]-HALTER_B/2, HALTER_X[0]+HALTER_B/2, HALTER_X[1]-HALTER_B/2, HALTER_X[1]+HALTER_B/2))
    print("   Gesamthoehe Halter                 : %.1f (mit 5-mm-Brim %.1f auf dem Bett)"
          % (DECKE_Y + DECKE + BODEN, DECKE_Y + DECKE + BODEN + 10))

    druck.export(os.path.join(OUT, "01_Halter_%s_2x_drucken.stl" % VER))
    probe.export(os.path.join(OUT, "02_Passprobe_%s.stl" % VER))
    stop.export(os.path.join(OUT, "03_Seitenstopper_%s_2x_drucken.stl" % VER))
    print("-" * 78)
    print("Export %s: Halter / Passprobe / Seitenstopper" % VER)
    print("GESAMT:", "OK" if ok else "FEHLER -- Meldungen oben pruefen")
