# Wandhalterung für das Acer-Tablet (v1)

Kiosk-Panel im Querformat. Nach den Maßen ist das Tablet ein **Aspire Switch 11 (SW5-111)** und kein Switch 10. Bestätigen lässt sich das am Acer mit `cat /sys/class/dmi/id/product_name`.

**Prinzip:**
- **Zwei gleiche Halter** bei ¼ und ¾ der Breite. Sie greifen nur Unter- und Oberkante, beide Seiten mit allen Buchsen und Tasten bleiben frei.
- **Zwei Seitenstopper** neben den unteren Ecken. Sie verhindern, dass das Tablet seitlich aus den Haltern rutscht, etwa durch Zug am Kabel.
- Befestigt wird alles mit Klebestreifen, ohne Bohren.

![Ansichten](bild_1_ansichten.png)

## Dateien

| Datei | Inhalt |
|-------|--------|
| `02_Passprobe_v1.stl` | **Zuerst drucken.** Ein Halterprofil, nur 8 mm breit. |
| `01_Halter_v1_2x_drucken.stl` | Halter, 32 mm breit, **zweimal drucken** |
| `03_Seitenstopper_v1_2x_drucken.stl` | Klotz 50 × 25 × 15 mm mit senkrechter Kabelkerbe, **zweimal drucken** |
| `halterung.py` | Parametrisches Modell. Erzeugt die STLs und prüft sie: wasserdicht, 3D-Kollision, Bahnsuche fürs Einhängen, Halt und Abstände. Gegenproben zeigen, dass die Prüfungen auch scheitern können (zu wenig Spiel, zu dickes Tablet). |
| `bilder.py` | Erzeugt `bild_1_ansichten.png` und `bild_3_einhaengen.png` (Ablauf aus der Bahnsuche). |
| `abgleich.py` | Legt Halter und Stopper per Homografie auf ein Frontfoto. Das Foto liegt nicht im Repo. |
| `MESSBLATT.md` | Was gemessen ist und was angenommen |

Neu erzeugen:

```
pip install trimesh manifold3d shapely matplotlib pillow
python3 halterung.py && python3 bilder.py
```

Das dauert ca. 4 Minuten wegen der Bahnsuche.

## Maße (Querschnitt eines Halters)

```
        Z ab Wand →
Y=203   ┌──────────────────┐
        │  Decke 3         │
Y=200   │ ┌─────────────┐  │  Hubraum: Tablet bis an die Decke anheben
        │ │ Spalt 13,0  │  │  (oben 11,0 dick + 2,0 Spiel)
Y=185,5 │ │             └──┘  obere Lippe, deckt 3,5–8 mm der Blende
        │ │  Tablet
        │ │  (Rücken liegt am Halter)
Y=4     │ │ Spalt 13,0 ┌─┐    Schienenlippe 4 hoch (unten 12,0 dick + 1,0 Spiel)
Y=0     │ └────────────┘ │
Y=-4    └────────────────┘
        0  5        18  20,5 (oben 21)
```

Halter außen 21 × 207 mm, 32 mm breit.

**Tablethöhe zwischen 190 und 194,5 mm.** Gemessen hast du ≈ 192,5 mm (Datenblatt 192,4), das liegt mittig.
- Für 190, 192,5 und 194,5 mm hat die Bahnsuche nachgewiesen, dass sich das Tablet einhängen und absenken lässt. Dabei war das Tablet rundum 0,15 mm dicker gerechnet, mit scharfen Kanten.
- Reserve bei 192,5 mm: Es geht auch, wenn das Tablet rundum 0,4 mm dicker wäre oder der obere Spalt 0,5 mm zu eng gedruckt ist.
- Die Grenze liegt bei etwa 195 mm (195,0 geht, 195,5 nicht mehr).
- Gegenprobe: Mit nur 1,0 mm Spiel oben findet die Suche keinen Weg. Die Prüfung kann also scheitern und ist nicht wirkungslos.

**Halt:**
- Herausnehmen geht erst, wenn man das Tablet um gut 4 mm anhebt (über die Schienenlippe).
- Nach vorn kippen kann es höchstens 0,6°. Dann fängt die obere Lippe es. Durch das Spiel oben kann es leise klappern, wenn man es nach vorn zieht. Filz innen an der oberen Lippe würde dämpfen, frisst aber die Reserve: Filz, unebene Wand und ein zu eng gedruckter Spalt dürfen **zusammen höchstens etwa 0,5 mm** ausmachen, sonst lässt sich das Tablet nicht mehr einhängen (1 mm Filz allein reicht dafür schon). Filz also nur, wenn das Einhängen an der echten Wand ohne Filz leicht geht, und dann höchstens 0,5 mm.
- Die Lippen liegen nur auf dem Rand, nicht auf der Touchfläche. Unten bleibt 1 mm Luft zum Glas, oben 2 mm. Die Lippen stehen 3,5 mm (unten) und 5,0 mm (oben) vor dem Glas vor.

**Ein- und Aushängen: nie hebeln.**
- Beim Schwenken ist das Fenster eng: Das Tablet muss dafür bis unter die Decke angehoben sein und darf nur etwa 5° geneigt werden (die berechnete Bahn braucht höchstens 4,7°).
- Wer weiter drückt, macht das Tablet zum Hebel (etwa 16 : 1). Schon ein leichter Druck unten zieht dann kräftig an der oberen Lippe, senkrecht von der Wand weg. Genau gegen diese Richtung halten Klebestreifen am schlechtesten.
- **Herausnehmen:** Tablet gerade bis an die Decke anheben, unten nur so weit nach vorn schwenken, bis es über die Schienenlippe kommt, dann schräg nach unten aus der oberen Lippe ziehen. Klemmt es, nicht drücken: zurück und neu ansetzen. Mit der anderen Hand den Halter gegenhalten.

![Einhängen](bild_3_einhaengen.png)

## Höhe

Gemessen ≈ 192,5 mm (Bandmaß, Tablet mit Haken an der Oberkante). v1 ist auf 190–194,5 mm ausgelegt. Die Passprobe zeigt, ob das stimmt.

## Druck (Bambu Lab P1S, PETG, Düse 0,4)

- **Drucklage steckt schon in den STLs.**
  - Halter und Probe: Das Profil liegt flach auf dem Bett, die Breite zeigt nach oben. Keine Überhänge, keine Stützen. Die Last wirkt in der Schichtebene, die Lippen können also nicht entlang einer Schichtfuge abbrechen.
  - Stopper: Die Klebeseite liegt auf dem Bett. Die Kabelkerbe ist oben offen, also ebenfalls ohne Stützen.
- Bett 256 × 256 mm: Halter 207 × 21 mm, mit 5-mm-Brim etwa 217 mm. Beide Halter passen nebeneinander auf eine Platte.
- Bambu Studio:
  - „Bambu PETG HF“ oder „Generic PETG“, Prozess „0.16mm Optimal“
  - Wandlinien 4, Füllung 25 % Gyroid, Stützen aus
  - Brim 5 mm bei Halter und Probe: Sie stehen 32 bzw. 8 mm hoch
- Platte:
  - Halter und Probe: Textured PEI ohne Kleber. Ihre Klebeseite ist ohnehin eine Seitenwand und wird geschliffen (siehe Montage).
  - Stopper: Smooth PEI **mit Klebestift** als Trennmittel (ohne reißt PETG die Platte an). Dann wird die Klebeseite glatt. Auf Textured PEI wird sie genarbt; dann vor dem Kleben mit 240er Papier plan schleifen.
- Masse:
  - Vollmaterial: Halter 49 g, Stopper 21 g, Probe 12 g
  - Mit 4 Wänden und 25 % Füllung grob 35–40 g je Halter, weil das Profil schmal ist und fast nur aus Wand besteht
  - Die Druckzeit zeigt Bambu Studio.

## Passprobe (ca. 30–40 min)

Ein Profil wie der Halter, nur 8 mm breit. Prüfen:

1. **Schiene unten:** Die Unterkante liegt ohne Kraft im Boden.
2. **Oben:** Die Oberkante passt hinter die Lippe. Die Lippe liegt nur auf dem schwarzen Rand.
3. **Einhängen komplett, wie in Bild 3:** Die Probe hinten an die Wand oder an eine Tischkante halten, das Tablet oben schräg einführen, anheben, unten einschwenken und absenken. Das muss ohne Gewalt gehen.
4. **Höhe:** Steht das Tablet unten im Boden, lässt es sich noch etwa 5,5–10 mm bis zur Decke anheben (bei 192,5 mm Höhe etwa 7,5 mm). Weniger als 4,5 mm: sofort melden, dann ist das Tablet höher als gedacht.

Weicht etwas ab, schick mir eine Tabelle: Merkmal, Soll, Ist (mm), Richtung. Ich ändere dann nur die Parameter (v2).

## Montage mit Klebestreifen

**Streifen:**
- 6 × tesa Powerstrips Large: je 2 pro Halter (oben und unten am Rücken), je 1 pro Stopper (quer).
- Laut tesa trägt **ein** Streifen bis 2 kg, auf glatten Flächen und in Wandrichtung.
- Das Tablet wiegt laut Datenblatt 760 g (nicht gewogen) und verteilt sich auf zwei Halter mit je zwei Streifen.
- Das ist **keine gesicherte Reserve.** Drei Dinge mindern die Haftung, und keines davon ist getestet:
  - Die gedruckte Klebeseite der Halter hat Schichtrillen.
  - Beim Antippen wirkt ein Schälmoment.
  - Die Wandfläche spielt mit.

**Ort und Vorbereitung:**
- Nicht über einer Heizung oder in praller Sonne: Wärme schwächt die Klebestreifen, PETG wird ab etwa 70 °C weich.
- Darunter nichts Zerbrechliches, falls doch etwas nachgibt.
- Die Klebeseite (Rücken) der Halter ist beim Druck eine Seitenwand mit Rillen. Schleif sie auf einer ebenen Unterlage mit 240er Papier plan und reinige sie mit Isopropanol.
- Die Wand muss glatt und tragfähig sein: Lack, Fliese oder **gestrichener** Glattputz (roher Putz sandet ab).
- Sie muss außerdem eben sein: Beide Halter müssen auf etwa 0,5 mm in einer Ebene liegen, mehr Reserve hat der obere Spalt nicht. Lineal über beide Stellen legen; bei Buckeln einen anderen Platz wählen.
  - **Nicht auf Raufaser oder Tapete.**
  - Auch auf frischer oder kreidender Farbe hält es schlecht. Beim Abziehen kann Farbe mitkommen.

**Belastungstest, bevor das Tablet hängt:**
1. Halter montieren.
2. Statt des Tablets ein Ersatzgewicht von ≈ 1,5 kg einhängen: ein **10-mm**-Brett (z. B. Multiplex), etwa 300 × 192 mm, plus ≈ 1 kg mittig zwischen den Haltern auf die Vorderseite gebunden. **Kein 12-mm-Brett:** Es hat oben 1 mm mehr als das Tablet und lässt sich nicht einhängen.
3. 24–48 h hängen lassen. Darunter nichts Zerbrechliches.

**Ablauf (das Tablet dient als Lehre, damit nichts schief sitzt):**
1. Tablet mit dem Display nach unten auf ein weiches Tuch legen.
2. Beide Halter einhängen und ausrichten: **Haltermitte** bei ≈ 75 mm und ≈ 224 mm von der linken Kante (von vorn gesehen). Die Böden liegen an der Unterkante an.
3. Streifen auf die Halterrücken kleben. Die Zuglaschen zeigen oben nach oben und unten nach unten, über die Halterenden hinaus.
4. Das Ganze an die Wand halten und mit einer Wasserwaage auf der Tablet-Oberkante ausrichten.
5. Fest auf die **Lippen** drücken, nicht aufs Display. Danach das Tablet herausnehmen (siehe „nie hebeln“, die frischen Streifen sind hier am empfindlichsten; Halter dabei mit der Hand an die Wand drücken) und jeden Halter noch einmal kräftig andrücken.
6. Belastungstest wie oben.
7. Tablet einhängen (Bild 3).
8. **Stopper** links und rechts an die unteren Ecken setzen, mit etwa 1 mm Luft zur Seitenkante. Die Kerbe liegt auf der Tablet-Seite, die Zuglasche des Streifens zeigt nach außen. Für links den Klotz in der Wandebene um 180° drehen; die Kerbe läuft über die ganze Höhe, deshalb ist das egal. Rechts sitzt der Stopper unterhalb der Strombuchse.

**Kabel:**
- Netzteil und XREAL gehen rechts ab. **Gewinkelte Stecker (90°, nach unten) sind nötig**: Gerade Stecker stehen seitlich weit ab und kommen nicht in die Kerbe.
- Die Kabel laufen nach unten durch die Kerbe im rechten Stopper (9 mm breit, 5–14 mm neben der Tabletkante, für zwei dünne Kabel). Erreichbar ist sie nur mit gewinkelten Steckern. Die Kerbe führt die Kabel nur, sie klemmt nichts.
- Die Zugentlastung übernimmt ein Klebe-Kabelclip unter dem Stopper. So zieht ein Zug am Kabel nicht am Tablet.

**Akku:**
- Das Tablet hängt dauerhaft am Netzteil.
- Prüf gelegentlich, ob sich der Akku wölbt: Das Tablet liegt dann nicht mehr flach oder klemmt in der Schiene. Ein gewölbter Akku gehört sofort raus.

## Offene Punkte

- Modell und Auflösung bestätigen: `cat /sys/class/dmi/id/product_name; cat /sys/class/drm/card*-*/modes | head -3`. Das SW5-111 hat 1366 × 768, das Dashboard ist für 1280 × 800 gebaut.
- Die Rückseite (Kamera, Lüftung) habe ich nicht gesehen. Die Annahme: Im Bereich der Halter liegt nichts.
