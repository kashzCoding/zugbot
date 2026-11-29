# Redesign Zug-Bot Dashboard: Offline-Orange mit Kartenstapel

Wir überarbeiten das Design von `zugbot/static/index.html`. Der Aufbau der Seite und alle Funktionen bleiben, wie sie sind. Es ändern sich die **Farben** und die **Kopfkarte**, die zu einem **Kartenstapel** wird.

Im Ordner `docs/redesign/` liegen zwei Entwurfsdateien:
- `entwurf-dunkel.dc.html`
- `entwurf-hell.dc.html`

Das sind Quelltexte aus einem Design-Werkzeug. **Nicht im Browser öffnen**, sie laufen nur dort. Lies sie als Vorlage für Farben, Abstände, Radien und den Aufbau der Kartenstapel-Karten. Die Werte für hell und dunkel stehen im Objekt `THEMEN` im `<script>` am Ende. Die Daten darin sind Beispieldaten.

## Vorgehen

1. Lies zuerst die Übergabe-Doku zum Frontend (Aufbau, Anker, Regeln) und `zugbot/static/index.html` komplett. Lies dann die beiden Entwürfe.
2. Zeig mir einen Plan und warte auf mein OK. Im Plan will ich sehen:
   - die Tabelle der alten und neuen CSS-Variablen
   - für **jede** Stelle, an der heute `--orange` benutzt wird, ob sie eine Warnung, eine Tram oder die Gleis-Marke ist, und welche neue Variable sie bekommt
   - wie du die Kopfkarte als Stapel aus den vorhandenen Daten baust
3. Setz es in kleinen Schritten um und prüf nach jedem Schritt die Vorschau (siehe unten).
4. **Nicht deployen**, bevor ich die Screenshots gesehen und OK gesagt habe.

## Was gleich bleiben muss

Alle Regeln aus der Übergabe-Doku gelten weiter, besonders:
- Eine Datei, kein Framework, kein Build, keine externen Requests. Schrift bleibt **Figtree**, selbst ausgeliefert. Keine neue Schrift.
- Alle IDs, `data-*`-Attribute und Klassen mit Logik bleiben oder werden überall mitgezogen. Der eine globale Click-Handler muss weiter funktionieren.
- Alle Texte bleiben wie sie sind. Sie kommen vom Server.
- Aufbau der Seite: Kopf, Störungsbox, Kopfkarte, Reiter Heute/Morgen, Infokarte, Fahrtkarten mit Zeit-Chips, Zeitstrahl, Tram-Box und Tafel, Rückfahrt, Meldungen, Fuß mit Quellen.
- `aria-live` an der Kopfkarte, `aria-pressed` an Chips, `:focus-visible`, `prefers-reduced-motion`.
- Dunkelmodus weiter nur über `prefers-color-scheme`.
- Ab 880 px zwei Spalten wie bisher.
- Den Studibot auf dem Pi nicht anfassen, auf dem Pi nichts stoppen oder löschen ohne Frage, Secrets nie ausgeben.

## 1. Neue Bedeutung der Farben

Bisher: Blau = deins oder Aktion, Orange = achte darauf, Grün = gut.
**Neu: Orange = deins oder Aktion, Gelb = achte darauf, Grün = gut.**

Die Bedeutungen dürfen sich weiterhin nicht vermischen. Ein pünktlicher Zug darf nie gelb aussehen, eine Warnung nie orange.

| Rolle | Hell | Dunkel | Wofür |
|---|---|---|---|
| Hintergrund | `#f1ede3` | `#121110` | Seite |
| Karte | `#fbf9f4` | `#1c1a18` | Karten |
| Rand, Linie | `#ddd6c8` | `#2e2a26` | Trennlinien |
| Text | `#121110` | `#f1ede3` | |
| Grau | `#5f5a52` | `#aaa398` | Nebentext |
| Chip | `#e5dfd2` | `#262320` | Chips, Eingabefelder, Reiterleiste |
| **Akzent (deins, Aktion)** | `#ff6a2b` | `#ff6a2b` | Primärknöpfe, aktiver Reiter, gewählter Zeit-Chip, deine Tram, Gleis-Marke, Zug-Linie im Zeitstrahl und Mini-Balken |
| Text auf Akzent | `#121110` | `#121110` | **Dunkle Schrift auf Orange**, nicht Weiß. Weiß hat auf diesem Orange zu wenig Kontrast |
| Akzent als Schrift | `#b23d0c` | `#ff8d5c` | Links wie „ändern“, „Nehme ich“, „Weitere Trams laden“ |
| Akzent-Fläche | `#fde3d6` | `#3a2016` | Campus-Chip, „Wird überwacht“ |
| **Warnung** | `#ffd23f` | `#ffd23f` | Verspätung als Fläche, Marken „+4“, „knapp“, verspätete Segmente |
| Warnung als Schrift | `#7a5c00` | `#ffd23f` | Verspätete Zeiten, „Umstieg knapp“, wichtige Meldungstitel |
| Warnung-Fläche | `#fdf3c4` | `#2b2509` | Störungsbox, Alternativen-Box |
| Warnung-Rand | `#efd77a` | `#4a3f10` | Rand der Alternativen-Box |
| Gut | `#1a7f37` | `#6fd39a` | „pünktlich“, „Empfohlen“, „früher“ |
| Gut-Fläche | `#e3f1e5` | `#15301f` | |
| **Tram/Bus** | `#121110` | `#f1ede3` | Tram-Linie im Zeitstrahl und Mini-Balken |
| Tram-Fläche | `#ebe5d9` | `#25221e` | Tram-Box (war orange) |
| Live-Punkt | `#22c55e` | `#22c55e` | unverändert |

Mein Vorschlag für die Umsetzung: Führ semantische Variablen ein, etwa `--deins`, `--auf-deins`, `--deins-text`, `--deins-flaeche`, `--achtung`, `--achtung-text`, `--achtung-flaeche`, `--gut`, `--gut-flaeche`, `--tram`, `--tram-flaeche`, und stell jede Stelle bewusst um. Einfach `--akzent` und `--orange` umzufärben würde nicht reichen, weil das heutige Orange drei Bedeutungen hat (Warnung, Tram, Gleis-Marke). Wenn du einen besseren Weg siehst, schlag ihn im Plan vor.

Prüf die Kontraste neu: Text mindestens 4,5:1 (WCAG AA), auch die kleinen grauen Texte und Gelb auf hellem Grund.

## 2. Kopfkarte wird Kartenstapel

Siehe Entwurf, Abschnitt mit `class="karte"`.

**Aufbau vor der Fahrt**
- Oben eine Zeile: links groß „Los in 23 min“ (bzw. „Jetzt los“, „Los um 16:20“ wie bisher), rechts klein „an 08:12 · Lichtwiese“.
- Darunter ein Stapel mit **einer Karte je Abschnitt** aus `abschnitte[]` und `halte[]` der Hauptfahrt: Linie, Schritt-Text, Abfahrtsort, Abfahrtszeit groß, „→ Ziel · an hh:mm“ und rechts eine Kachel mit Gleis (bei Tram/Bus die Liniennummer und „LINIE“).
- Zug-Karten sind orange (die zweite etwas dunkler, `#d9531b` dunkel bzw. `#e8591c` hell, damit man den Stapel sieht). Tram/Bus-Karten sind creme im Dunkelmodus und fast schwarz im Hellmodus.
- Die Karten liegen versetzt übereinander: jede weitere 46 px tiefer und 5 % kleiner. Karte 220 px hoch, Radius 24 px.
- Bei Verspätung bekommt die betroffene Karte eine gelbe Marke („+4“) und die Umstiegskarte „knapp“, wenn `umstieg_warn` gesetzt ist.
- Die **Alternativen** (`kopf.alternativen`) stehen unter dem Stapel in einer Box mit Warnung-Fläche, Knopf in Akzent mit dunkler Schrift. Gleiche Knöpfe und `data-*` wie bisher.

**Antippen**
- Tipp auf die **vorderste** Karte: wie bisher Sprung zur Fahrtkarte (`#akzent[data-sprung]`, `zurFahrt`).
- Tipp auf eine **hintere** Karte: Diese Karte gleitet nach vorn (`transform` mit Übergang ca. 0,45 s). Das ist nur lokaler UI-Zustand. Er geht beim Neuladen der Seite verloren. Beim 20-Sekunden-Neuzeichnen darf die gewählte Karte aber nicht zurückspringen.
- Bei `prefers-reduced-motion` kein Gleiten, sondern sofortiger Wechsel.

**Unterwegs** (`kopf.unterwegs`)
- Große Zeile „In 4 min“ wie bisher.
- Vorne liegt die Karte des **nächsten Schritts** (`kopf.schritt`). Erledigte Abschnitte verschwinden aus dem Stapel.

**Leer** (`kopf.leer`)
- Keine Abschnittskarten. Eine einzelne, ruhige Karte in Kartenfarbe mit dem Leer-Text („Heute frei“ usw.) und der Zeile für morgen. „Rückfahrt noch offen“ bleibt antippbar.

Der bisherige Segment-Balken in der Kopfkarte entfällt, weil der Stapel diese Information zeigt. Der Mini-Balken in der Fahrtkarte bleibt.

Prüf, ob alle Daten, die der Stapel braucht, schon in `api/status` stecken (Abfahrt, Ankunft und Gleis je Abschnitt). Falls etwas fehlt, ergänze es in `web.py` mit Test, nicht im JS zusammengebastelt.

## 3. Restliche Seite

- **Reiter:** aktiver Reiter in Akzent mit dunkler Schrift.
- **Zeit-Chips:** gewählter Chip in Akzent, Unterzeile dunkel. Nicht gewählte Chips mit Lage „+4“ in Warnung-Schrift. Grüner Überwachungspunkt bleibt.
- **Zeitstrahl:** Zug-Linien in Akzent, Tram/Bus-Linien in Tram-Farbe. Verspätete Zeiten in Warnung-Schrift, Plan-Zeit durchgestrichen wie bisher. Gleis-Chip in Akzent mit dunkler Schrift, bei Gleiswechsel in Warnung.
- **Tram-Box:** Fläche in Tram-Fläche statt Orange. Deine Tram in Akzent, „knapp“ in Warnung-Schrift, „zu spät“ grau. Hinweiszeile: „orange“ wird zu „gelb“, wenn der Text das so sagt (Text dann in `web.py`/`texte.py` ändern).
- **Tafel:** „Nehme ich“ als umrandeter Knopf in Akzent. „dein Zug“ grau wie bisher.
- **Störungsbox und Meldungen:** Warnung-Fläche bzw. Warnung-Schrift.
- **Emojis in der Infokarte** (📍 🕑 🔔 ⚠) durch kleine Inline-SVG-Icons ersetzen, Strichstärke 2, Farbe Grau. Grund: Die Textregeln sagen keine Emojis, und Emojis sehen auf jedem Gerät anders aus.

## 4. Logo und Icons

Neues Logo im gleichen Motiv: abgerundetes Quadrat in `#ff6a2b`, die Pendellinie und die Ringe in `#121110`, der Punkt für Darmstadt in `#f1ede3` (hell: `#121110`). `logo.svg`, `favicon-32.png` und `apple-touch-icon.png` neu erzeugen. Die Dateien laufen über `BILDER` in `web.py`.

## 5. Prüfen

- `.venv/bin/python -m pytest -q`, alle Tests grün.
- Vorschau ohne Pi wie in der Doku beschrieben, mit echtem Plan.
- Screenshots bei **375 px Breite**, jeweils **hell und dunkel**, von diesen Zuständen:
  1. vor der Fahrt, alles pünktlich
  2. Verspätung mit knappem Umstieg und Alternative
  3. unterwegs
  4. „Heute frei“
  5. Tram-Box mit angetippter Tram
  6. Assistent „Zeiten anpassen“, Schritt 1
  7. Desktop ab 880 px
- Hintere Karte antippen, sie kommt nach vorn. Vordere Karte antippen, Sprung zur Fahrt.
- Kontraste stichprobenartig messen und im Ergebnis nennen.

Zeig mir die Screenshots und eine kurze Liste, was du geändert hast und was du bewusst nicht geändert hast. Erst nach meinem OK `./deploy/deploy.sh`.
