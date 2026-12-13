# -*- coding: utf-8 -*-
"""Massstaebliche Ansichten (bild_1) und Einhaenge-Ablauf aus der Bahnsuche (bild_3)."""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle
import halterung as H

HM = 192.5   # gemessene Hoehe

OUT = H.OUT
prof = H.profil()
GOLD = "#c9a46a"

def zeichne_profil(ax, **kw):
    x, y = prof.exterior.xy
    ax.add_patch(MPoly(np.c_[x, y], closed=True, **kw))

def zeichne_tablet(ax, h, zc=H.RUECKEN, yc=None, th=0.0, **kw):
    p = H.tablet_poly(h, zc, yc, th)
    x, y = p.exterior.xy
    ax.add_patch(MPoly(np.c_[x, y], closed=True, **kw))

# =====================================================================
# Bild 1: Ansichten
# =====================================================================
fig = plt.figure(figsize=(16, 10), facecolor="white")

ax = fig.add_axes([0.03, 0.06, 0.20, 0.86])
zeichne_profil(ax, fc=GOLD, ec="k", lw=1)
zeichne_tablet(ax, HM, fc="#444", ec="k", alpha=0.35)
ax.add_patch(Rectangle((-6, -10), 6, 225, fc="#ddd", ec="none"))
ax.text(-3, 100, "Wand", rotation=90, ha="center", va="center", fontsize=9)
ax.set_xlim(-8, 30); ax.set_ylim(-10, 212); ax.set_aspect("equal")
ax.set_title("Schnitt durch einen Halter\n(Tablet H = 192,5 eingesetzt)", fontsize=10)
ax.set_xlabel("Z ab Wand [mm]"); ax.set_ylabel("Y ab Tablet-Unterkante [mm]"); ax.grid(alpha=0.3)

ax = fig.add_axes([0.27, 0.53, 0.22, 0.40])
zeichne_profil(ax, fc=GOLD, ec="k", lw=1)
zeichne_tablet(ax, HM, fc="#444", ec="k", alpha=0.35)
ax.set_xlim(-2, 24); ax.set_ylim(-6, 14); ax.set_aspect("equal"); ax.grid(alpha=0.3)
ax.set_title("Detail unten: Schiene", fontsize=10)
ax.annotate("", (H.RUECKEN, 9), (H.Z_LIPPE_U, 9), arrowprops=dict(arrowstyle="<->"))
ax.text((H.RUECKEN + H.Z_LIPPE_U)/2, 10, "%.1f (12,0 + %.1f)" % (H.SPALT_U, H.SPIEL_U),
        ha="center", fontsize=8)
ax.text(H.Z_LIPPE_U - 4.0, 5.2, "Lippe %.0f hoch" % H.LIPPE_U_H, fontsize=8)

ax = fig.add_axes([0.27, 0.06, 0.22, 0.42])
zeichne_profil(ax, fc=GOLD, ec="k", lw=1)
zeichne_tablet(ax, H.H_MIN, fc="#2a6", ec="k", alpha=0.25)
zeichne_tablet(ax, H.H_MAX, fc="#a33", ec="k", alpha=0.20)
zeichne_tablet(ax, H.H_MAX, yc=H.H_MAX + H.LIPPE_U_H + 0.5, fc="none", ec="#a33", ls="--")
ax.set_xlim(-2, 24); ax.set_ylim(179, 208); ax.set_aspect("equal"); ax.grid(alpha=0.3)
ax.set_title("Detail oben: gruen H=%.1f, rot H=%.1f,\nrot gestrichelt = angehoben ueber die Schienenlippe"
             % (H.H_MIN, H.H_MAX), fontsize=10)
ax.annotate("", (H.RUECKEN + H.T_DICKE_O, 187), (H.Z_LIPPE_O, 187), arrowprops=dict(arrowstyle="<->"))
ax.text(H.Z_LIPPE_O + 0.3, 182.5, "Spiel %.1f" % H.SPIEL_O, fontsize=8)

ax = fig.add_axes([0.53, 0.40, 0.45, 0.55])
HT = HM
ax.add_patch(Rectangle((0, 0), H.T_B, HT, fc="#222", ec="k", alpha=0.85))
ax.add_patch(Rectangle((20, 25), H.T_B - 40, HT - 25 - H.BLENDE_O, fc="#9ab", ec="none", alpha=0.6))
ax.text(H.T_B/2, 96, "Touchflaeche (frei)", ha="center", color="k", fontsize=10)
for xm in H.HALTER_X:
    x0 = xm - H.HALTER_B/2
    ax.add_patch(Rectangle((x0, -H.BODEN), H.HALTER_B, H.BODEN + H.LIPPE_U_H, fc=GOLD, ec="k"))
    ax.add_patch(Rectangle((x0, H.LIPPE_O_Y), H.HALTER_B, H.DECKE_Y + H.DECKE - H.LIPPE_O_Y, fc=GOLD, ec="k"))
    ax.add_patch(Rectangle((x0, -H.BODEN), H.HALTER_B, H.DECKE_Y + H.DECKE + H.BODEN,
                           fc="none", ec=GOLD, ls=":"))
for x0, innen in ((-1.0 - H.STOP_X, -1.0), (H.T_B + 1.0, H.T_B + 1.0)):
    ax.add_patch(Rectangle((x0, 2), H.STOP_X, H.STOP_Y, fc="#7a9", ec="k"))
    kx = innen + H.KERBE_X0 if innen > 0 else innen - H.KERBE_X0 - H.KERBE_B
    ax.add_patch(Rectangle((kx, 2), H.KERBE_B, H.STOP_Y, fc="#cde", ec="k", lw=0.5))
ax.annotate("Kabelkerbe", (H.T_B + 1 + H.KERBE_X0 + H.KERBE_B/2, 27), (H.T_B + 20, 45),
            fontsize=7, arrowprops=dict(arrowstyle="->"))
ax.text(-1 - H.STOP_X/2, 14, "Stopper", ha="center", fontsize=7)
ax.text(H.T_B + 1 + H.STOP_X/2, 14, "Stopper", ha="center", fontsize=7)
for x0, x1 in ((5, 32), (H.T_B - 32, H.T_B - 5)):
    ax.add_patch(Rectangle((x0, 3), x1 - x0, 5, fc="#888", ec="none"))
ax.plot(H.T_B/2, HT - 9, "o", color="#7cf"); ax.text(H.T_B/2 + 5, HT - 11, "Kamera", color="w", fontsize=7)
for y, t in ((62, "DC"), (102, "HDMI"), (120, "USB"), (140, "microSD"), (165, "Reset")):
    ax.plot([H.T_B, H.T_B + 8], [y, y], color="#d33"); ax.text(H.T_B + 10, y, t, va="center", fontsize=8)
for y, t in ((175, "Klinke"), (162, "Win"), (142, "Ein/Aus"), (120, "Lautst.")):
    ax.plot([-8, 0], [y, y], color="#d33"); ax.text(-10, y, t, va="center", ha="right", fontsize=8)
ax.set_xlim(-60, H.T_B + 60); ax.set_ylim(-12, 212); ax.set_aspect("equal"); ax.grid(alpha=0.2)
ax.set_title("Vorderansicht: Halter bei 1/4 und 3/4, Stopper neben den unteren Ecken\n"
             "(Lagen der Buchsen grob aus Fotos)", fontsize=10)
ax.set_xlabel("X [mm]")

ax = fig.add_axes([0.53, 0.06, 0.45, 0.26])
x, y = prof.exterior.xy
ax.add_patch(MPoly(np.c_[np.array(y) + H.BODEN, np.array(x)], closed=True, fc=GOLD, ec="k"))
ax.set_xlim(-5, 215); ax.set_ylim(-3, 25); ax.set_aspect("equal"); ax.grid(alpha=0.3)
ax.set_title("Drucklage Halter: Profil flach aufs Bett, %d mm hoch (Passprobe %d mm), keine Stuetzen"
             % (H.HALTER_B, H.PROBE_B), fontsize=10)
ax.text(100, 6.5, "Ruecken (Klebeseite)", ha="center", fontsize=8)
ax.text(H.BODEN + 2, -2.2, "<- unten (Schiene)", fontsize=8)
ax.text(H.DECKE_Y - 40, -2.2, "oben (Decke) ->", fontsize=8)
ax.set_xlabel("Bett [mm]")
fig.suptitle("Wandhalterung Acer-Tablet %s" % H.VER, fontsize=13)
fig.savefig(os.path.join(OUT, "bild_1_ansichten.png"), dpi=110)
plt.close(fig)

# =====================================================================
# Bild 3: Einhaengen (Bahn aus der Suche, gemessene Hoehe HM)
# =====================================================================
h = HM
geht, bahn, _ = H.pruefe_einhaengen(h)
assert geht, "Bahnsuche gescheitert"
n = len(bahn)
wahl = [0, int(n * 0.45), int(n * 0.75), n - 1]
titel = ["1. Oberkante schraeg\nvon unten ansetzen", "2. hinter die Lippe\nhochschieben",
         "3. anheben, unten\nzur Wand schwenken", "4. senkrecht,\ndann absenken"]
fig, axs = plt.subplots(1, 5, figsize=(16, 9), facecolor="white")
for ax, idx, t in zip(axs[:4], wahl, titel):
    z, yc, th = bahn[idx]
    zeichne_profil(ax, fc=GOLD, ec="k", lw=1)
    zeichne_tablet(ax, h, z, yc, th, fc="#444", ec="k", alpha=0.4)
    ax.add_patch(Rectangle((-6, -10), 6, 230, fc="#ddd", ec="none"))
    ax.set_xlim(-8, 50); ax.set_ylim(-10, 205); ax.set_aspect("equal"); ax.set_title(t, fontsize=10)
    ax.set_xticks([0, 20, 40])
ax = axs[4]
zeichne_profil(ax, fc=GOLD, ec="k", lw=1)
zeichne_tablet(ax, h, fc="#444", ec="k", alpha=0.4)
ax.add_patch(Rectangle((-6, -10), 6, 230, fc="#ddd", ec="none"))
ax.set_xlim(-8, 50); ax.set_ylim(-10, 205); ax.set_aspect("equal"); ax.set_title("5. sitzt", fontsize=10)
ax.set_xticks([0, 20, 40])
fig.suptitle("Einhaengen, berechnet mit der Bahnsuche (H = %.1f, Tablet +%.2f mm, Seitenansicht)"
             % (h, H.TOL), fontsize=12)
fig.savefig(os.path.join(OUT, "bild_3_einhaengen.png"), dpi=100)
print("bild_1_ansichten.png, bild_3_einhaengen.png; max. Neigung auf der Bahn: %.1f Grad"
      % np.degrees(max(b[2] for b in bahn)))
