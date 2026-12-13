# -*- coding: utf-8 -*-
"""Foto-Abgleich: Lage der Halter und Stopper per Homografie auf das Frontfoto legen.

Aufruf: python3 abgleich.py FOTO.jpg [AUSGABE.jpg]
Das Foto liegt bewusst nicht im (oeffentlichen) Repo.

Eckpunkte des Tablet-Rahmens im Originalfoto (2576 x 2060 px, Pixel des Originals).
Die linke untere Ecke liegt knapp ausserhalb des Bildes und ist geschaetzt.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageOps
import halterung as H

FOTO = sys.argv[1]
ZIEL = sys.argv[2] if len(sys.argv) > 2 else "bild_2_abgleich_foto.jpg"
H_T = 192.4   # Eckpunkte gelten fuer den Rahmen; Datenblatthoehe als Massstab
ECKEN_MM = np.array([[0, H_T], [H.T_B, H_T], [H.T_B, 0], [0, 0]], float)
ECKEN_PX = np.array([[152, 532], [2304, 573], [2371, 2046], [-5, 2000]], float)  # bl geschaetzt

def homografie(src, dst):
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A += [[x, y, 1, 0, 0, 0, -u*x, -u*y, -u], [0, 0, 0, x, y, 1, -v*x, -v*y, -v]]
    _, _, Vt = np.linalg.svd(np.array(A))
    return Vt[-1].reshape(3, 3) / Vt[-1][-1]

M = homografie(ECKEN_MM, ECKEN_PX)
def px(x, y):
    p = M @ [x, y, 1]
    return (p[0]/p[2], p[1]/p[2])

im = ImageOps.exif_transpose(Image.open(FOTO)).convert("RGBA")
lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
d = ImageDraw.Draw(lay)
def rect(x0, y0, x1, y1, fill, outline, w=6):
    pts = [px(x0, y0), px(x1, y0), px(x1, y1), px(x0, y1)]
    d.polygon(pts, fill=fill, outline=outline, width=w)

rect(0, 0, H.T_B, H_T, None, (0, 255, 0, 255), 4)                      # Modellumriss Tablet
for xm in H.HALTER_X:
    x0, x1 = xm - H.HALTER_B/2, xm + H.HALTER_B/2
    rect(x0, -H.BODEN, x1, H.LIPPE_U_H, (230, 170, 80, 170), (255, 200, 0, 255))
    rect(x0, H.LIPPE_O_Y, x1, H.DECKE_Y + H.DECKE, (230, 170, 80, 170), (255, 200, 0, 255))
for x0 in (-1.0 - H.STOP_X, H.T_B + 1.0):
    rect(x0, 2, x0 + H.STOP_X, 2 + H.STOP_Y, (120, 170, 150, 170), (120, 255, 150, 255))
out = Image.alpha_composite(im, lay).convert("RGB")
out = out.resize((out.width // 2, out.height // 2))
out.save(ZIEL, quality=85)
print(ZIEL)
