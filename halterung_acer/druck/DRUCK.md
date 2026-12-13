# Druck auf dem Bambu Lab P1S (PETG, Düse 0,4)

Fertig geslict mit Bambu Studio 2.9.2.
- Basis sind die Original-Profile „Bambu Lab P1S 0.4 nozzle“ und „0.16mm Optimal“. Start- und Endcode stammen unverändert von Bambu (Düsenreinigung, Bettnivellierung, Resonanzprüfung).
- Geändert ist nur, was gegen **Düsenkontakt am Teil** hilft.

## Welche Datei?

| Datei | Inhalt | Zeit (Slicer) | PETG |
|-------|--------|---------------|------|
| `Platte1_Passprobe_….gcode.3mf` | Passprobe, **zuerst** | ≈ 40 min | ≈ 11 g |
| `Platte2_Halter_2x_….gcode.3mf` | beide Halter, 22 mm Abstand (Brims berühren sich nicht) | ≈ 3 h 50 min | ≈ 77 g |
| `Platte3_Stopper_2x_….gcode.3mf` | beide Stopper, ohne Brim | ≈ 1 h 10 min | ≈ 21 g |

- **`…_BambuPETGHF`:** für Bambu PETG HF. Düse 245 °C, erste Schicht 230 °C.
- **`…_GenericPETG`:** für jedes andere PETG, mit Bambus Profil „Generic PETG“ (Düse 255 °C).
  - Liegt der Höchstwert auf deiner Spule darunter, musst du neu slicen (siehe unten).
  - Eine geslicte Datei lässt sich nicht nachträglich ändern.

**Drucken:**
1. Datei in Bambu Studio öffnen.
2. Unter „Drucken“ den PETG-Schacht im AMS oder die externe Spule zuordnen.
3. „Bettnivellierung“ an lassen.
4. Senden.

Alternativ: Datei auf eine microSD-Karte kopieren und direkt am P1S starten.

Hinweise:
- Ein Vorschaubild fehlt, weil die Dateien ohne Bildschirm erzeugt wurden.
- Die Halter erscheinen in Bambu Studio als **ein** Objekt mit zwei Körpern. Auf den Druck hat beides keinen Einfluss.
- Lehnt der Sendedialog die Datei ab (selten, wegen fehlender Modell-Kennung in den Metadaten): STL laden und mit den Presets neu slicen (siehe unten).

## Vor dem Druck (Prüfliste)

1. **PETG trocknen:** 65 °C, 8–12 h.
   - Bambu-Wiki für PETG HF: 65 °C / 8 h. Das Bambu-Filamentprofil nennt 12 h.
   - Feuchtes PETG zieht Fäden, setzt Klumpen an der Düse ab und wölbt sich an den Kanten. Genau daran stößt die Düse dann an.
2. **Platte:** Textured PEI mit Spülmittel und warmem Wasser waschen, dann trocknen. Fingerfett lässt Ecken hochkommen. Kein Klebestift.
3. **Düse:**
   - Alte braune PETG-Klumpen bei heißer Düse vorsichtig mit Messingbürste oder Pinzette abnehmen.
   - Die Silikonsocke muss sitzen.
   - Ist die Düse beim letzten Unfall verbogen oder die Spitze beschädigt, tauschen.
4. **Tür und Deckel:**
   - Laut Bambu Studio (Erläuterung zur Einstellung „Erweichungstemperatur“) gilt: Ist das Bett so warm wie das Filament weich wird oder wärmer, sollte die Fronttür offen und/oder der Glasdeckel ab sein. Sonst droht Wärmestau und eine verstopfte Düse.
   - Hier liegt das Bett bei 70 °C, die Erweichungstemperatur bei 55 °C (PETG HF) bzw. 60 °C (Generic PETG).
   - Also: **Tür auf, oder Deckel ab bzw. hochstellen.** Keine Zugluft direkt am Drucker, also kein Ventilator und kein offenes Fenster.
5. **Erste 2–3 Schichten beobachten:** glatt und geschlossen, keine Wellen, keine Ecke hebt sich.

## Was gegenüber dem Bambu-Profil geändert ist

| Einstellung (deutsche Oberfläche) | Bambu-Profil | Hier | Warum |
|-------------|----------|------|-------|
| Z-Hop beim Rückzug, Typ | 0,4 mm, Auto | **0,6 mm, Normal** | Die Düse hebt **vor** jeder Leerfahrt mit Rückzug senkrecht 0,6 mm an. Erst dann fährt sie. Kleine Wölbungen und Nähte trifft sie so nicht. Im G-Code geprüft. |
| Vermeiden von Wandüberquerungen | aus | **an** | Leerfahrten führen um Wände herum statt quer über Kanten. |
| Außen-/Innenwand | 200 / 300 mm/s | **60 / 100 mm/s** | PETG legt sich bei wenig Tempo sauber ab, die Kanten wölben sich weniger. Die schmalen Lippen (≈ 2,6 mm) werden nicht durchgerüttelt. |
| Füllung / massive Füllung / Oberseite / Lückenfüllung | 330 / 300 / 200 / 300 mm/s | **150 / 120 / 80 / 80 mm/s** | Gleicher Grund |
| Erste Schicht (Wände / Füllung) | 50 / 105 mm/s | **30 / 40 mm/s** | Bessere Haftung, damit sich keine Ecke löst |
| Beschleunigung Außenwand / Innenwand / Oberseite / allgemein | 5000 / – / – / 10000 | **2000 / 4000 / 2000 / 5000 mm/s²** | Weniger Ruck an den Lippen. Leerfahrten bleiben bei 10000. |
| Brim | nicht gesetzt | **5 mm außen** bei Passprobe und Haltern, **kein** Brim bei den Stoppern | Hält die schmalen Profile am Fuß fest. Die Stopper liegen breit auf, ohne Brim bleibt ihre Klebekante sauber. |
| Wandlinien / Füllung | 2 / 15 % Gitter | **4 / 25 % Gyroid** | Stabil. Gyroid kreuzt sich innerhalb einer Schicht nicht. Bei Gitter stehen die Kreuzungspunkte gern hoch, dort stößt die Düse an. |
| Flussrate, Temperaturen, Lüfter, Bett 70 °C, Schichthöhe 0,16, Naht, Elefantenfuß 0,15 | – | **unverändert** | Bambu-Werte |

Die Mindest-Schichtzeit wird nirgends unterschritten, die Schichten dauern mindestens 26 s. Das niedrige Tempo verursacht bei PETG also keinen Wärmestau im Teil.

Drucklage: Halter und Probe liegen mit dem Profil flach, die Stopper mit der Klebeseite nach unten. Es gibt keine Überhänge und keine Stützen.

## Ändern und neu slicen

Nötig bei anderer Düsentemperatur, mehr Z-Hop oder breiterem Brim:
1. Bambu Studio → Datei → Importieren → **Konfigurationen importieren**. Die vier JSON-Dateien aus `presets/` wählen.
2. Drucker „Bambu Lab P1S 0.4 nozzle“, Platte „Textured PEI Plate“.
3. Die STL laden. Bei Haltern und Stoppern je zwei Stück, mit ≥ 12 mm Abstand zwischen den Brims.
4. Prozess „0.16mm Halterung PETG @P1S“ wählen, für die Stopper die Variante „ohne Brim“. Dazu das passende Filament „… Halterung“.
5. Die Änderung machen, dann slicen und senden.

## Wenn die Düse trotzdem anstößt

- **Eine Ecke hebt sich:** Platte waschen, Filament trocknen, notfalls Brim auf 8 mm.
- **Klumpen oder Fäden auf dem Teil:** Filament trocknen. Bei Generic PETG 5–10 °C kälter. Bei PETG HF sind 235–240 °C möglich, weil hier wenig Material pro Sekunde gefördert wird (≤ 11 mm³/s).
- **Kratzspuren oben:** Z-Hop auf 0,8 mm.
- Dafür jeweils neu slicen (siehe oben). Ein Foto vom Fehler an mich hilft am meisten.
