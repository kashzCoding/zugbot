# Frontend des Zug-Bots: Übergabe für ein Redesign

Dieses Dokument beschreibt die Web-App (das „Dashboard“) so genau, dass jemand
ohne Vorwissen das Design überarbeiten kann, ohne Funktionen kaputtzumachen.
Stand: Redesign „Offline-Orange“ (Commit `d81551c`, 30.11.2026).
Die Vorlagen dazu liegen in `docs/redesign/` (Entwürfe, Prompt, Logo-Dateien).

---

## 1. Worum es geht

Der Zug-Bot plant jeden Tag die Pendelfahrt **Gelnhausen ↔ TU Darmstadt**
(Campus Lichtwiese oder Stadtmitte, seltener Eberstadt) nach dem Stundenplan.
Er läuft auf einem Raspberry Pi und überwacht die Fahrt live mit DB-Echtzeit.
Bei Problemen schickt er Pushs über ntfy.

Die Web-App ist die **Bedienoberfläche auf dem Handy**:
- Wann muss ich los, von welchem Gleis?
- Läuft alles pünktlich? Was mache ich, wenn nicht?
- Andere Verbindung, Tram oder Zug wählen.
- Für einzelne Tage eigene Zeiten eintragen.

**Nutzer:** genau eine Person, ein Student. Er nutzt die Seite fast nur auf
dem iPhone, oft als App vom Home-Bildschirm, oft unterwegs, im Gehen, auf dem
Bahnsteig, mit einer Hand. Am Desktop wird sie nur selten genutzt.

**Sprache:** alles auf Deutsch, auch Code-Bezeichner, CSS-Klassen und
Kommentare. Bitte beibehalten.

---

## 2. Technik und Rahmenbedingungen

| Punkt | Wie es ist | Warum |
|---|---|---|
| Datei | **Eine einzige Datei** `zugbot/static/index.html` (~1100 Zeilen): HTML, `<style>`, `<script>` | Kein Build-Schritt, der Pi liefert die Datei direkt aus |
| Framework | **Keins.** Vanilla JS, Templates als Template-Strings, `innerHTML` | Klein, schnell, nichts zu installieren. Auf dem Pi gibt es kein Node |
| Externe Ressourcen | **Keine.** Kein CDN und keine Google Fonts | Läuft hinter Tailscale Funnel. Die Seite soll nichts an Dritte verraten (`referrer: no-referrer`, `noindex`) |
| Schrift | Figtree (OFL), selbst ausgeliefert: `zugbot/static/figtree.woff2`, Variable Font 400–800 | Eigene Schrift ohne externe Abfrage |
| Bilder | `logo.svg`, `favicon-32.png`, `apple-touch-icon.png` | Werden in `web.py` über `BILDER` ausgeliefert. Neue Dateien müssen dort eingetragen werden |
| Server | `zugbot/web.py`, ein `http.server` in Python 3.9 | |
| Pfad | Die Seite liegt unter `https://<host>/<geheimer-schlüssel>/`. **Alle URLs sind relativ** (`api/status`, `logo.svg`) | Der Schlüssel im Pfad ist der Zugriffsschutz. Absolute Pfade wie `/api/...` brechen alles |
| Version | Der Server ersetzt `%%SEITEN_VERSION%%` durch einen Hash der Datei. `api/status` liefert `version`; weicht sie ab, lädt die Seite sich **einmal** neu | Nach einem Deploy hat das Handy sonst tagelang die alte Seite |
| Cache | ETag + `no-cache` | Siehe Version |

**Grenzen für das Redesign:**
- Weiter eine Datei, kein Framework und kein Build. Ein Wechsel wäre eine
  eigene, große Entscheidung, die der Nutzer treffen müsste.
- Keine externen Requests.
- Die `data-*`-Attribute und die Element-IDs, an denen JS hängt (Liste in
  Abschnitt 7), müssen bleiben oder mitgezogen werden.
- Texte sind bewusst kurz und klar formuliert (Abschnitt 9). Bitte nicht in
  Marketing-Ton umschreiben.

---

## 3. Aktuelles Design („Offline-Orange“)

### Bedeutung der Farben
**Orange = deins oder Aktion, Gelb = achte darauf, Grün = gut.**
Tram und Bus haben eine eigene, neutrale Farbe (fast schwarz bzw. creme).
Die Bedeutungen dürfen sich nie vermischen: Ein pünktlicher Zug sieht nie
gelb aus, eine Warnung nie orange. Auf Orange und Gelb steht immer **dunkle
Schrift** (`#121110`), Weiß hätte zu wenig Kontrast.

### Farben (CSS-Variablen auf `:root`)

| Token | Hell | Dunkel | Wofür |
|---|---|---|---|
| `--bg` | `#f1ede3` | `#121110` | Seitenhintergrund |
| `--karte` | `#fbf9f4` | `#1c1a18` | Karten (`--flaeche` ist ein Alias) |
| `--linie` | `#ddd6c8` | `#2e2a26` | Trennlinien, Kartenrand |
| `--text` | `#121110` | `#f1ede3` | |
| `--grau` | `#5f5a52` | `#aaa398` | Nebentext |
| `--chip` | `#e5dfd2` | `#262320` | Chips, Eingabefelder, Reiterleiste |
| `--deins` | `#ff6a2b` | gleich | **Deins, Aktion:** Primärknöpfe, aktiver Reiter, gewählter Zeit-Chip, deine Tram, Gleis-Chip, Zug-Linie im Zeitstrahl und Mini-Balken |
| `--auf-deins` | `#121110` | gleich | Schrift auf Orange |
| `--deins-text` | `#aa3a0b` | `#ff8d5c` | Orange als Schrift: Links, „Nehme ich“ |
| `--deins-flaeche` | `#fde3d6` | `#3a2016` | Campus-Chip, „Wird überwacht“ |
| `--achtung` | `#ffd23f` | gleich | **Warnung als Fläche:** Marken „+4“ und „knapp“ im Stapel, verspätete Segmente, Gleis-Chip bei Gleiswechsel |
| `--achtung-text` | `#7a5c00` | `#ffd23f` | Warnung als Schrift: verspätete Zeiten, „Umstieg knapp“, wichtige Meldungen |
| `--achtung-flaeche` / `--achtung-rand` | `#fdf3c4` / `#efd77a` | `#2b2509` / `#4a3f10` | Störungsbox, Alternativen-Box |
| `--gut` / `--gut-flaeche` | `#17702f` / `#e3f1e5` | `#6fd39a` / `#15301f` | „pünktlich“, „Empfohlen“, „früher“ |
| `--tram` | `#121110` | `#f1ede3` | Tram/Bus-Linie im Zeitstrahl und Mini-Balken |
| `--tram-flaeche` | `#ebe5d9` | `#25221e` | Tram-Box |
| `--k1` / `--k2` / `--k-tram` | `#ff6a2b` / `#e8591c` / `#121110` | `#ff6a2b` / `#d9531b` / `#f1ede3` | Stapelkarten: Zug, jeder zweite Zug etwas dunkler, Tram/Bus |
| `--kachel*` | | | Gleis-/Linienkachel auf den Stapelkarten |
| `--punkt` | `#22c55e` | gleich | Live-Punkt, Überwachungspunkt |
| `--radius` | `18px` | | Karten (Stapelkarten 24px) |

- Die Kontraste sind geprüft: WCAG AA, Text mindestens 4,5:1. Zwei Werte
  sind deshalb etwas dunkler als im Entwurf: `--gut` hell (`#17702f` statt
  `#1a7f37`) und `--deins-text` hell (`#aa3a0b` statt `#b23d0c`).
- Dunkelmodus kommt nur über `prefers-color-scheme`. Es gibt keinen Umschalter.

### Logo
Die Zugfront auf orangem, abgerundetem Quadrat: dunkler Wagenkasten, cremefarbene
Scheibe, gelbe Lichter, Schienen. Die Dateien `logo.svg`, `favicon-32.png` und
`apple-touch-icon.png` kommen fertig aus `docs/redesign/`. Bitte nicht selbst
neu zeichnen.

### Typografie
- Figtree, `font-variant-numeric: tabular-nums` überall, damit Uhrzeiten
  sauber untereinander stehen.
- Große Zeile „Los in 23 min“: 30px/800. Abfahrt auf der Stapelkarte: 40px/800.
  Kartentitel: 16px/700. Nebentext: 13px grau.

### Layout
- Spalte mit maximal 440px, 16px Rand und `env(safe-area-inset-*)` für die
  iPhone-Notch.
- **Ab 880px** werden Heute und Morgen nebeneinander gezeigt (zwei Spalten,
  max. 900px). Die Reiter verschwinden dann. Die Kopfkarte bleibt 440px
  breit, damit der Stapel nicht auseinandergezogen wird.
- Alles sind Karten (`.karte`, mit 1px Rand) auf dem Seitenhintergrund,
  Abstand 12px.

---

## 4. Aufbau der Seite von oben nach unten

```
┌ Kopf: [Logo] Montag, 30. November         ● Live · geprüft 07:12 ┐
│ (Störungsbox, nur bei Problemen, gelb)                           │
│ Los in 23 min                          an 08:12 · Lichtwiese     │
│ ┌ STAPEL ──────────────────────────────────────────────────────┐ │
│ │ [RE 50] (+4)                                  Schritt 1 von 3 │ │
│ │                                                              │ │
│ │ Gelnhausen                                          ┌──────┐ │ │
│ │ 06:37                                               │GLEIS │ │ │
│ │ → Frankfurt Hbf · an 07:09                          │  2   │ │ │
│ └──────────────────────────────────────────────────────────────┘ │
│   └ RB 82 … (dahinter, 46px tiefer, 5 % kleiner) ──────────────┘  │
│     └ Tram 3 … (dahinter, dunkel bzw. creme) ─────────────────┘   │
│ [Anschluss nicht bekommen? RB 82 07:56   (RB 82 nehmen)]  gelbe Box│
│ [   Heute Mo    |   Morgen Di   ]   ← Reiter, sticky              │
│ (Zeiten anpassen, nur wenn geöffnet)                             │
│ ┌ Stundenplan                         (Lichtwiese) ┐             │
│ │ (Ort) 08:00 Mathe III, L1|01 K02                 │             │
│ │ (Uhr) Zeiten nach Stundenplan · ändern           │             │
│ │ (Glocke) Push um 06:07                           │             │
│ └──────────────────────────────────────────────────┘             │
│ ┌ Hinfahrt                            3 Optionen ┐               │
│ │ [06:07 an 07:50] [06:37 ●] [07:07 +4]  ← Zeit-Chips            │
│ │ an 08:12 · 1 h 35 min · 2 Umstiege             │               │
│ │ (Wird überwacht) (Empfohlen)                    │               │
│ │ ▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬                    Mini-Balken │               │
│ │ 06:37 ● Gelnhausen   [Gl. 2]                    │               │
│ │       │ RE 50 Richtung Frankfurt · pünktlich · 32 min           │
│ │ 07:20 ○ Frankfurt Hbf  an 07:09 · 11 min Umstieg│               │
│ │       │ RB 82 …                                 │               │
│ │ 07:52 ○ Darmstadt Hbf                           │               │
│ │       ┌ Tram 2, 3 etwa alle 5 min ─────────┐    │               │
│ │       │ [07:54 Tram 2][07:59 Tram 3] …     │ ← Tram-Box         │
│ │       └────────────────────────────────────┘    │               │
│ │       │ Tram 2 …  (dunkle bzw. helle Linie)     │               │
│ │ 08:12 ● TU-Lichtwiese/Campus                    │               │
│ │ [Diese nehmen]                                  │               │
│ │ ── Abfahrten Gelnhausen · Stand 06:10 ──        │               │
│ │ 06:37 RE 50 · Gl. 2           dein Zug          │               │
│ │ 06:52 RB 51 · Gl. 1 · Frankfurt  [Nehme ich]    │               │
│ │       an 08:30 · 18 min später                  │               │
│ │ 3 weitere Züge                                  │               │
│ └─────────────────────────────────────────────────┘               │
│ ┌ Rückfahrt                 16:20 → 17:48  Details ┐ (zugeklappt)  │
│ ┌ Meldungen heute · 3                          ▾ ┐               │
│ Zeiten für andere Tage anpassen                                   │
│ Zuletzt geprüft 07:12 Uhr · Seite 3f9a1c2 · Quellen               │
└──────────────────────────────────────────────────────────────────┘
```

### 4.1 Kopf (`.kopf`)
- Links: Logo und Datum (`#datum`).
- Rechts: `#live` mit grünem Punkt und `#modus`, etwa „Live · geprüft 07:12“
  oder „geprüft 05:30“.
  - Bei „Live“ pulsiert der Punkt (Klasse `.nah`).
  - Fehlertexte an dieser Stelle: „Pi nicht erreichbar“ und
    „Anzeigefehler, bitte neu laden“.

### 4.2 Störungsbox (`#stoerung`)
Ein gelber Hinweis (Warnung-Fläche), nur bei Problemen. Beispiele: Selbsttest gescheitert,
oder „Bahndaten gerade nicht erreichbar“.

### 4.3 Kopfkarte (`#akzent`, Kartenstapel)
Das Wichtigste auf einen Blick. Sie wird alle 20 s lokal neu gezeichnet, damit
der Countdown stimmt, ohne den Pi zu fragen. Id und Klasse heißen aus
historischen Gründen weiter `akzent`, weil Click-Handler und `zurFahrt` daran
hängen.

**Kopfzeile:** links groß „Los in 23 min“, „Jetzt los“ oder „Los um 16:20“
(ab 3 h vorher), rechts klein „an 08:12 · Lichtwiese“ bzw. „zu Hause 17:48“.

**Stapel:** eine Karte je Fahrzeug aus `kopf.stapel` (siehe Abschnitt 6).
- Jede Karte zeigt Linie (umrandet), Schritt-Text („Schritt 1 von 3“ bzw.
  „11 min Umstieg“), Abfahrtsort, Abfahrt groß, „→ Ziel · an hh:mm“ und
  rechts eine Kachel mit Gleis („GLEIS 2“) bzw. bei Tram/Bus der
  Liniennummer („LINIE 3“). Ohne bekanntes Gleis fehlt die Kachel.
- Zug-Karten sind orange (jede zweite etwas dunkler, damit man den Stapel
  sieht), Tram/Bus-Karten fast schwarz (hell) bzw. creme (dunkel).
- Gelbe Marken: „+4“ bzw. „fällt aus“ an der verspäteten Karte, „knapp“ an
  der Karte, die man nach einem knappen Umstieg erreichen muss.
- Die Karten liegen absolut übereinander: jede weitere 46px tiefer und 5 %
  kleiner, 220px hoch, Radius 24px.
- **Antippen** (`data-stapel`, `stapelTipp`): die vordere Karte springt zur
  Fahrtkarte (`zurFahrt`), eine hintere gleitet nach vorn (0,45 s, bei
  `prefers-reduced-motion` sofort). Dafür wird nur `transform` an den
  vorhandenen Elementen gesetzt, nicht neu gezeichnet. Welche Karte vorn
  liegt, merkt sich `stapelVorn` je Fahrt, damit das 20-s-Neuzeichnen sie
  nicht zurückspringen lässt. Beim Neuladen der Seite geht das verloren.

**Unterwegs** (`kopf.unterwegs`): Große Zeile „In 4 min“, darunter der nächste
Schritt (`kopf.schritt`) als Textzeile. Abschnitte mit `an_iso` in der
Vergangenheit fallen aus dem Stapel. Vorn liegt das nächste Fahrzeug, in das
man einsteigt; das, in dem man sitzt, rückt nach hinten.

**Leer** (`kopf.leer`): keine Stapelkarten, sondern eine ruhige Karte in
Kartenfarbe mit „Heute frei“, „Für heute erledigt“, „Rückfahrt noch offen“
(antippbar über `#akzent[data-sprung]`) oder „Noch kein Plan“ und darunter
die Fahrt von morgen.

**Alternativen** (`kopf.alternativen`) stehen unter dem Stapel in einer gelben
Box (Warnung-Fläche mit Rand), zum Beispiel „Anschluss nicht bekommen?
RB 82 07:56“ mit (RB 82 nehmen) in Orange, oder „RB 68 08:10 doch bekommen?“
mit (Ja, bin drin).

**Ausfall-Auswahl** (`altHtml`): Alternativen mit `art: "wahl"` stehen in einer
eigenen gelben Box mit `kopf.wahl_titel` („RE 50 06:37 ab Gelnhausen fällt aus.
Welchen Zug nimmst du?“) und je Möglichkeit einer Zeile mit Zug, Ankunft,
„zu spät“ (Warnung-Schrift) und „Nehme ich“. Die Möglichkeit, die gerade im
Plan steht, trägt statt des Knopfs den Chip „im Plan“.

Der frühere Segment-Balken der Kopfkarte ist entfallen; der Stapel zeigt
dieselbe Information. Der Mini-Balken in der Fahrtkarte bleibt.

### 4.4 Reiter Heute/Morgen (`#reiter`)
- Eine Leiste in Chip-Farbe, `position: sticky` mit Schatten.
- Der aktive Reiter ist orange mit dunkler Schrift. Unter dem Namen steht
  klein der Wochentag.
- Läuft heute gerade eine Fahrt oder steht sie in den nächsten 3 h an, springt
  die Seite beim ersten Laden auf Heute. Abends startet sie auf Morgen
  (`start_tag`).
- Ab 880px sind die Reiter ausgeblendet, beide Tage stehen nebeneinander.

### 4.5 Tag (`.tag`): Infokarte und Fahrtkarten

**Infokarte**, je nach Tag:
- **Unitag:** „Stundenplan“ mit Campus-Chip, erster Termin (Ort-Icon), Zeile
  „Zeiten nach Stundenplan · ändern“ bzw. „Eigene Zeit: … · ändern“
  (Uhr-Icon), Push-Zeit (Glocke) und Warnungen (Dreieck in Warnung-Schrift).
  Die Icons sind Inline-SVGs in `ICON` (Strich 2, grau), keine Emojis, weil
  Emojis auf jedem Gerät anders aussehen.
- **Freier Tag:** großes „frei“, Grund, eventuell eigene Zeit, Link
  „Trotzdem hin? Zeiten anpassen“.
- **Noch kein Plan:** ein Satz.

**Fahrtkarten**, je Richtung (Hin, Rück). Es gibt vier Formen:

1. **Zugeklappt** (`zugeklappt`): eine Zeile als Knopf mit Titel,
   „16:20 → 17:48“, Lage (zum Beispiel „+3 min“ in Warnung-Schrift) und rechts
   „Details“. Erledigte Fahrten werden blass (`.erledigt`) und rutschen nach
   unten.
   - **Warum:** Nur die *Hauptfahrt* (die nächste anstehende) kommt mit allen
     Daten. Die andere lädt erst beim Aufklappen, über `?offen=` in
     `api/status`. Das hält die Antwort klein und schnell auf dem Pi.
2. **Ausführlich** (`fahrtKarte`):
   - **Zeit-Chips** (`.zchip`), eine Option je Abfahrt, mit Abfahrt groß und
     darunter „an 08:12“ oder die Lage.
     - Der gewählte Chip ist orange mit dunkler Schrift (`aria-pressed`).
     - Ein grüner Punkt oben rechts heißt: diese Fahrt wird überwacht.
     - Wischen über die Verbindung blättert eine Option weiter; am Desktop
       geht das mit den Pfeiltasten.
   - **Meta:** „an 08:12 · 1 h 35 min · 2 Umstiege“.
   - **Marken:** „Wird überwacht“ (Orange-Fläche), „Wird übernommen …“,
     „Empfohlen“ (grün), Warnungen (gelb).
   - Hinweis „Zeiten laut Fahrplan, Echtzeit ab 90 min vor der Abfahrt“.
   - **Mini-Balken:** Zug orange, Tram/Bus in Tram-Farbe, Verspätung gelb.
   - **Zeitstrahl** (Abschnitt 4.6).
   - Knopf **„Diese nehmen“**, nur wenn die gezeigte Option nicht schon die
     überwachte ist.
   - **Abfahrtstafel** (Abschnitt 4.7), oder der Link
     „Andere Züge anzeigen“.
   - Ist die Fahrt Nebenfahrt, steht oben rechts „Einklappen“, sonst
     „3 Optionen“.
3. **Rückfahrt noch offen** (`rueckOffenKarte`):
   - Text: „Noch keine Zeit eingetragen. Sobald du sie einträgst …“.
   - Zeitfeld „Zurück ab“, Schnellwahl-Chips (Vorlesungsende plus Weg, dann
     halbstündlich) und Knopf „Berechnen“.
   - **Warum:** Die Rückfahrt plant der Bot erst, wenn der Nutzer eine Zeit
     nennt. Nach Stundenplan-Ende stimmte sie fast nie (Lernen, Treffen …),
     und Pushs zu einer falschen Rückfahrt nerven.
4. **Keine Verbindung:** Titel und eine gelbe Störungsbox mit dem Grund.

### 4.6 Zeitstrahl (`strahl`, `.strahl`)
Ein Raster mit drei Spalten: `46px Zeit | 18px Schiene | Text`.
- **Halte** (Kreise):
  - Zeit links, in Warnung-Schrift bei Verspätung, Plan-Zeit durchgestrichen
    darunter.
  - Rechts der Ort, Gleis-Chip (orange, bei Gleiswechsel gelb) und am Umstieg
    „an 07:09 · 11 min Umstieg“ (Warnung-Schrift, wenn knapp).
  - Das Ziel ist ein gefüllter Kreis.
- **Fahrten** zwischen den Halten (senkrechte Linie):
  - Linie fett, „Richtung …“, Status („pünktlich“ grün, „+4 min“ gelb,
    „fällt aus“).
  - Die Linie ist **orange für Züge** und in **Tram-Farbe für Tram/Bus**
    (`a.steig`). Die Farbe kommt über CSS-Variablen `--oben`, `--unten`,
    `--rand` und `--farbe`, die inline am Element gesetzt werden.

### 4.7 Tram-Box (`stadtBox`, `.stadt`, Tram-Fläche)
Sie hängt im Zeitstrahl am Halt Darmstadt Hbf (hin) bzw. am Campus (zurück).
- Überschrift „Tram 2, 3 etwa alle 5 min“ bzw. nach dem Nachladen
  „…: aktuell“.
- Chips mit „07:54 Tram 2“:
  - Deine Fahrt ist orange.
  - **Antippbar** (`<button data-tram>`), wenn wählbar: nur im Plan, auf dem
    Standardweg, bis 20 min nach Abfahrt.
  - Warnung-Schrift heißt „Umstieg knapp“, grau heißt „zu spät“ bzw.
    „Zug schon weg“.
  - Angetippt bekommt der Chip einen Rahmen, und darunter erscheint der Knopf
    **„Tram 2 07:59 nehme ich“** mit Zusatz „an 08:17 · Umstieg knapp“.
- Hinweiszeile: „Antippen, um eine andere zu nehmen · gelb = …, grau = …“.
  Dieser Text steht im JS (`stadtBox`), nicht im Server.
- Link **„Weitere Trams laden“**: holt live über `api/trams` bis zu 10
  Fahrten ab der echten Zugankunft.
- **Warum:** Am 24.11. war der Regionalzug verspätet, und der Nutzer ist
  spontan mit der Tram gefahren. Der Bot kannte nur Züge, die Liste war leer
  (keine Tram „rechtzeitig“). Deshalb erscheinen jetzt auch zu späte Trams,
  und man kann eine davon wählen.

### 4.8 Abfahrtstafel (`tafelHtml`, `.tafel`)
- Das sind Züge am Startbahnhof aus der DB-Echtzeit. Gezeigt werden zuerst
  4 Zeilen, dann „3 weitere Züge“ bzw. „Weniger“.
- Jede Zeile zeigt Zeit (Verspätung in Warnung-Schrift, Plan durchgestrichen),
  Linie, Gleis (Warnung-Schrift bei Wechsel), „knapp“, Endhalt kurz und in Zeile 2 „an 08:30“
  (Ankunft am Ziel) mit Vergleich „18 min später“ oder „4 min früher“ in Grün.
- Rechts steht der Knopf „Nehme ich“, oder „fällt aus“.
- Der eigene Zug erscheint nur als graue Zeile mit dem Chip „dein Zug“, weil
  er oben schon ausführlich steht.
- Ist die Ankunft noch unbekannt, steht dort „Ankunft wird berechnet …“. Die
  Seite fragt dann alle 4 s nach, höchstens 12-mal.

### 4.9 Zeiten anpassen (`#anpassen`, Assistent in vier Schritten)
Er öffnet sich direkt unter den Reitern über „ändern“, „Trotzdem hin?“ oder
„Zeiten für andere Tage anpassen“. Rechts oben steht „Schließen“.

- **Fortschritt** (`.wz-stand`): vier Balken mit Beschriftung
  Tag · Hinfahrt · Rückfahrt · Prüfen. Erledigte und aktive Balken sind orange.
  Frühere Schritte lassen sich antippen.
- **Schritt 0, Tag:** ein Raster mit 8 Tagen (Heute, Morgen, „Mi 2.12.“ …),
  darunter die Stundenplanzeit, „frei“ oder „eigene Zeit“. Ein oranger Punkt
  heißt, dass es schon eigene Zeiten gibt. Ein Tipp geht direkt zu Schritt 1.
- **Schritt 1, Hinfahrt:**
  - Große Wahlknöpfe mit Untertitel: *Wie Stundenplan* (an freien Tagen
    *Nicht hinfahren*), *Ankommen um …*, *Losfahren ab …*.
  - Bei Zeit-Arten folgen ein großes Zeitfeld und Schnellwahl-Chips
    (Stundenplan-Beginn −1 bis +2 h).
  - Darunter Chip-Gruppen „Wohin?“ (Lichtwiese / Stadtmitte / Eberstadt) und
    „Von“ (Gelnhausen / Eberstadt).
- **Schritt 2, Rückfahrt:** *Noch offen* · *Losfahren ab …* ·
  *Spätestens ankommen um …*, dazu Zeitfeld, Chips und „Von“ / „Nach“. Als
  Campus wird nur der von der Hinfahrt angeboten.
- **Schritt 3, Prüfen:**
  - Drei graue Kästen (Tag / Hinfahrt / Rückfahrt), je mit „ändern“.
  - Dann „Speichern“. Nach dem Speichern steht dort die grüne Meldung und
    „Weiteren Tag anpassen“.
  - Hat der Tag schon eigene Zeiten, gibt es auch
    „Tag wieder nach Stundenplan“.
- **Fuß:** „Zurück“ (grau) und „Weiter“ bzw. „Speichern“ (orange, breit).
  Fehler wie „Bitte eine Uhrzeit eintragen.“ oder „Start und Ziel sind
  gleich.“ stehen in Warnung-Schrift darunter.
- **Warum:** Vorher war das ein langes Formular mit vielen Feldern
  gleichzeitig, und der Nutzer fand es unübersichtlich. Er hat sich bewusst
  für „Schritt für Schritt“ entschieden. Der Zustand liegt in `wz` und
  überlebt das Neuladen der Daten; nur Schritt 0 wird bei neuen Daten neu
  gezeichnet.

### 4.10 Meldungen (`#meldungen`)
- Ein `<details>`, standardmäßig zu: „Meldungen heute · 3“.
- Darin die Pushs von heute mit Uhrzeit, fettem Titel und grauem Text.
  Wichtige Titel stehen in Warnung-Schrift.

### 4.11 Fuß
- Link „Zeiten für andere Tage anpassen“.
- Link „Fahrten im Kalender abonnieren“ (`webcal://`, Pfad aus `kalender` in `api/status`;
  ausgeblendet, wenn leer).
- „Zuletzt geprüft 07:12 Uhr · Seite 3f9a1c2“.
- Quellen: Transitous, OSM, DB. **Diese Angaben sind Pflicht** (Lizenz)
  und müssen bleiben.

---

## 5. Verhalten, das das Design kennen muss

- **Aktualisieren:**
  - Normal holt die Seite alle 60 s `api/status`.
  - Nach einer Aktion (wählen, nehmen, speichern) geht es schneller, alle 3 s
    und bis zu 20-mal, bis der Dienst die Änderung übernommen hat
    (`wird_gewaehlt`, `ausstehend`).
  - Kommt die Seite zurück in den Vordergrund (Handy entsperrt) und ist der
    letzte Abruf älter als 15 s, lädt sie sofort neu.
  - Nur als Home-Bildschirm-App gibt es „Runterziehen zum Aktualisieren“
    (`#ziehen`); Safari bringt das selbst mit.
- **`setzen(el, html)`** zeichnet ein Element nur neu, wenn sich das HTML
  geändert hat. Sonst gingen Fokus und Scroll-Position verloren.
  Neuzeichnen = `innerHTML` des ganzen Tages.
- **Gemerkt in `sessionStorage`:** gewählter Reiter, aufgeklappte
  Nebenfahrten (`zugbot-offen`), eingeklappte offene Rückfahrt
  (`zugbot-rueckzu`) und die Reload-Sperre (`zugbot-neu`).
- **Lokaler UI-Zustand** (geht beim Neuladen der Seite verloren):
  - `auswahl`: welche Option angezeigt wird.
  - `tramWahl`: angetippte Tram.
  - `tafelMehr`: aufgeklappte Tafel.
  - `rueckEntwurf`: getippte, noch nicht gesendete Rückfahrtzeit.
  - `wz`: Assistent.
- **Knöpfe zeigen ihren Fortschritt im eigenen Text:** „Plane …“,
  „Wird übernommen …“, „Lade Trams …“, „Wird berechnet …“. Fehler und
  Erfolge erscheinen als kleiner Text direkt nach dem Knopf
  (`meldungBei`).
- **Barrierefreiheit:**
  - `aria-pressed` an Chips, `role="tab"` an Reitern, `aria-live` an der
    Kopfkarte, `:focus-visible` mit 3px Rahmen.
  - `prefers-reduced-motion` wird beachtet: kein Puls und kein weiches
    Scrollen.

---

## 6. Datenschnittstelle

Alle Aufrufe sind relativ zur Seite. Antworten kommen als JSON; Fehler haben
HTTP 4xx und `{"fehler": "Text für den Nutzer"}`.

| Aufruf | Inhalt | Wirkung |
|---|---|---|
| `GET api/status[?offen=2026-11-30:rueck,…]` | | Alles für die Seite (siehe unten) |
| `POST api/waehlen` | `{datum, richtung, schluessel}` | Option überwachen („Diese nehmen“) |
| `POST api/zug` | `{datum, richtung, pt, linie}` | Bestimmten Zug oder bestimmte Tram nehmen („Nehme ich“). `pt` = Plan-Abfahrt `yymmddHHMM` |
| `POST api/tafel` | `{datum, richtung}` | Abfahrtstafel laden |
| `POST api/trams` | `{datum, richtung}` | Weitere Trams live laden |
| `POST api/anpassen` | `{datum, an, los_ab, rueck_ab, heim_bis, campus, hin_von, hin_nach, rueck_von, rueck_nach}` oder `{datum, zuruecksetzen: true}` oder `{datum, nur_rueck: true, rueck_ab}` | Eigene Zeiten speichern |

### Aufbau von `api/status` (gekürzt)
```jsonc
{
  "datum": "Montag, 30. November", "modus": "Live · geprüft 07:12",
  "stoerung": "", "aktualisiert": "07:12", "version": "3f9a1c2b…", "start_tag": 0,
  "kopf": { /* fahrt_daten + */ "datum": "2026-11-30", "r": "hin", "ziel_kurz": "Lichtwiese",
            "alternativen": [{"text","knopf","pt","linie"}],
            "stapel": [{"linie","art":"zug|tram","schritt","von","ab","nach","an","ab_iso","an_iso",
                        "kachel","kachel_titel":"GLEIS|LINIE","plus","knapp"}]
            /* oder leer: */ "leer": "Heute frei", "zeile": "Morgen 06:37 ab Gelnhausen" },
  "meldungen": [{"um": "06:07", "titel": "…", "text": "…", "prio": "hoch"}],
  "tage": [{
    "name": "Heute", "datum": "2026-11-30", "titel": "Montag, 30. November",
    "frei": false, "grund": "", "fehlt": "",
    "campus": "Lichtwiese", "termin": "08:00 Mathe III, L1|01 K02", "eigene": "an 08:00",
    "push": "Push um 06:07", "warnungen": [],
    "fahrten": [{
      "richtung": "hin", "titel": "Hinfahrt",
      "zu": false, "aufklappbar": false, "rueck_offen": false, "fehlt": "", "rueck_zeit": "",
      "kurz": {"ab": "06:37", "an": "08:12", "lage": "+3 min", "lage_art": "warn", "vorbei": false},  // nur wenn zu
      "optionen": [ /* je eine fahrt_daten, plus: */ {
         "schluessel": "…", "gewaehlt": true, "wird_gewaehlt": false, "empfohlen": true, "fahrplan": false,
         "stadt": {"titel", "text", "halt": 2, "live": false, "nachladbar": true,
                   "fahrten": [{"ab","an","linie","nach","steig","deine","knapp","zu_spaet",
                                "waehlbar","pt","halt_id"}]} }],
      "tafel": {"bahnhof", "stand", "ziel_name", "fehler",
                "zuege": [{"ist","plan","plus","ausfall","linie","gleis","gleis_plan","ziel",
                           "heim","vergleich","knapp","deiner","pt"}]},
      "tafel_ladbar": true,
      "vorschlaege": [{"zeit": "16:20", "text": "16:20 · nach Vorlesung"}], "ausstehend": false   // nur rueck_offen
    }]
  }],
  "anpassen": {
    "tage": [{"datum","name","standard","eigene":{…}|null,"eigene_text","beginn","ende",
              "ausstehend","frei","campus","wochentag":"Mo","tag":"30.11."}],
    "campi": [{"wert": "lichtwiese", "name": "Lichtwiese"}, {"wert": "stadtmitte", "name": "Stadtmitte"}],
    "orte": {"hin_von": [...], "hin_nach": [...], "rueck_von": [...], "rueck_nach": [...]}
  }
}
```

**`fahrt_daten`** (eine Verbindung, `zugbot/web.py`):
- Kopfangaben: `ab`, `an`, `von`, `gleis`, `lage`, `lage_art`
  (`ok|warn|spaet`), `richtung` („Hinfahrt, Lichtwiese“), `meta`,
  `hinweis`.
- Zustand: `unterwegs`, `vorbei`, `ab_iso`, `schritt`.
- `segmente[]`: `{kurz, anteil, verspaetet, plus}`.
- `abschnitte[]`: `{linie, richtung, steig, status, status_art, fahrzeit}`.
- `halte[]`: `{ort, an, an_spaet, ab, ab_alt, ab_spaet, gleis, gleis_wechsel,
  umstieg, umstieg_warn, ziel}`.

**Regel:** Texte kommen fertig vom Server (Deutsch, kurz). Das Frontend
setzt sie nur zusammen. Muss ein Text anders lauten, ändert man ihn besser in
`web.py` oder `texte.py`, statt ihn im JS umzubauen.

---

## 7. Anker, an denen JS hängt (nicht still umbenennen)

- **IDs:** `datum`, `live`, `modus`, `stoerung`, `ziehen`, `akzent`,
  `reiter`, `reiter-N`, `tag-N`, `tage`, `anpassen`, `a-schliessen`, `a-wz`,
  `a-meldung`, `a-speichern`, `a-zurueck`, `meldungen`, `m-anzahl`,
  `m-liste`, `stand`, `fahrt-<datum>-<richtung>`, `rz-<datum>`,
  `wz-hin`, `wz-rueck`.
- **Klick-Attribute:**
  - Fahrten: `data-zeigen` + `data-key`, `data-reiter`, `data-aendern`,
    `data-auf`, `data-zu`, `data-waehlen`.
  - Trams und Tafel: `data-tram`, `data-trams`, `data-tafel`,
    `data-tafelmehr`.
  - Zug nehmen: `data-zug` (mit `data-linie`, `data-datum`,
    `data-richtung`, `data-knopf`).
  - Offene Rückfahrt: `data-rzeit`, `data-rberechnen`, `data-rloeschen`,
    `data-rentwurf`.
  - Kopfkarte: `#akzent[data-sprung]` (Kopfzeile und leere Karte),
    `data-stapel` (Stapelkarten, Index in `kopf.stapel` nach dem Wegfiltern).
  - Assistent: `data-wz-tag`, `data-wz-geh`, `data-wz-weiter`,
    `data-wz-speichern`, `data-wz-zuruecksetzen`, `data-wz-hinart`,
    `data-wz-rueckart`, `data-wz-hinziel`, `data-wz-hinvon`,
    `data-wz-rueckvon`, `data-wz-ruecknach`, `data-wz-zeit` + `data-w`,
    `data-wz-eingabe`.
- **Klassen mit Logik:** `.auswahl` (Wischfläche, `data-key`), `.wz`,
  `.mehr` (Text „lädt …“), `.tag.aktiv`.
- Es gibt **einen** globalen Click-Handler (`document.addEventListener("click")`),
  der nach diesen Attributen sucht. Der Assistent hängt sich ganz vorne ein.

---

## 8. Was wir wann gebaut haben und warum

Die Reihenfolge entspricht der Git-Historie. Jeder Punkt war eine echte
Situation des Nutzers.

1. **Grundgerüst**: Planung, Live-Überwachung, ntfy und Dashboard. Die Seite
   ist öffentlich über Tailscale Funnel erreichbar, aber nur mit dem
   geheimen Schlüssel im Pfad.
2. **Neues Dashboard (Design „C Fokus“)**: Zeit-Chips, Zeitstrahl,
   Heute/Morgen-Reiter. Das Ziel war eine Sache groß und alles andere ruhig.
   Die blaue Karte beantwortet „wann los, welches Gleis“, der Rest ist
   Detail.
3. **Optionen zum Wischen** und **Tram/Bus-Takt**, damit man Alternativen
   mit einer Hand sieht.
4. **DB-Echtzeit und Abfahrtstafel**: Transitous allein war bei
   Verspätungen zu ungenau. Die Tafel zeigt je Zug die Ankunft am Ziel. Die
   eigentliche Frage ist ja „wann bin ich da, wenn ich den nehme?“.
5. **„Nehme ich“ nimmt wirklich den gewählten Zug**: anfangs griff der Bot
   eine ähnliche Verbindung. „Dein Zug“ wechselt jetzt sofort.
6. **Aufgeräumt**: weniger Doppeltes. Der eigene Zug steht an einer Stelle,
   die Tafel ist kürzer (4 Zeilen), Gleise beachten die Richtung.
7. **Knapper Umstieg**: Der Plan bleibt, ein Ausweichzug kommt per Tipp
   (Alternativen in der blauen Karte). Dazu kamen Sprung von der Kopfkarte
   zur Fahrt und der Dunkelmodus.
8. **Rückfahrt erst mit eigener Zeit**: Siehe 4.5, Punkt 3. Pushs gibt es
   nur zur geänderten Fahrt.
9. **Selbst neu laden nach Deploy** und Version im Fuß. Das Handy zeigte
   tagelang die alte Seite aus dem Cache.
10. **Offene Rückfahrt einklappbar**, auch wenn sie die Hauptfahrt ist.
11. **Eberstadt als Ort** und Hinfahrt über „Losfahren ab“: manchmal fährt
    der Nutzer nicht zum Campus oder nicht von zu Hause.
12. **Tram oder Bus am Darmstadt Hbf selbst wählen** (24.11.): Siehe 4.7.
13. **„Verspätete Ankunft“ gedrosselt**: Bei derselben Verspätung kamen
    5 Pushs hintereinander. Jetzt gibt es erst wieder einen Push, wenn sich
    die Ankunft um mindestens 5 min verschiebt. Das ist Backend, aber gut zu
    wissen.
14. **Freier Tag nach Eberstadt ohne Campus**: Ein Wochenend-Eintrag plante
    keine Route (Backend-Fehler).
15. **„Zeiten anpassen“ Schritt für Schritt**: Siehe 4.9.
16. **Redesign „Offline-Orange“ mit Kartenstapel**: Neue Farben mit fester
    Bedeutung, weil das alte Orange gleichzeitig Warnung, Tram und Gleis
    hieß. Die blaue Kopfkarte wurde zum Stapel mit einer Karte je Fahrzeug,
    damit man Gleis und Anschluss jedes Abschnitts sieht, ohne zu scrollen.
    Neues Logo (Zugfront), Strich-Icons statt Emojis. Siehe Abschnitt 3 und
    4.3, Vorlagen in `docs/redesign/`. Die Punkte 2 und 7 sprechen noch von
    der „blauen Karte“; das ist die heutige Kopfkarte.

**Durchgehende Leitlinien, die sich bewährt haben:**
- Auf dem Handy zählt die **nächste Handlung**, nicht die Vollständigkeit.
  Details sind erst auf Tipp zu sehen (zugeklappt, „3 weitere Züge“,
  „Weitere Trams laden“).
- **Orange heißt „deins oder Aktion“**, Gelb heißt „achte darauf“, Grün
  heißt „gut“, Tram/Bus hat eine eigene neutrale Farbe. Diese Bedeutungen
  nicht vermischen.
- Bei Verspätung **nie eine leere Liste** zeigen. Lieber die nächsten
  Möglichkeiten, gekennzeichnet als zu spät oder knapp.
- **Ehrliche Zustände:** „Pi nicht erreichbar“ ist etwas anderes als
  „Anzeigefehler“, „Wird übernommen …“ etwas anderes als „Wird überwacht“.
- Große Tippflächen (mindestens ~38px). Zeitfelder mit `font-size: 16px`
  oder mehr, sonst zoomt iOS hinein.

---

## 9. Ton der Texte

- Du-Form, kurz, kein Ausrufezeichen, keine Emojis im Text.
- Uhrzeiten als `08:12`, Dauer als „1 h 35 min“, Verspätung als „+4“ bzw.
  „+4 min“.
- Haltestellen kurz: „Frankfurt Hbf“, „TU-Lichtwiese/Campus“.
- Knöpfe als Verb oder Ich-Satz: „Diese nehmen“, „Nehme ich“,
  „Ja, bin drin“, „Berechnen“, „Speichern“.

---

## 10. Lokal ansehen und testen

**Tests** (Python 3.9, im Projektordner):
```bash
.venv/bin/python -m pytest -q
```
Es gibt 110 Tests. Sie prüfen auch die Daten, die die Seite bekommt
(z. B. `tests/test_tram_wahl.py`, `tests/test_orte.py`).

**Vorschau ohne Pi:** Die Seite braucht nur `index.html` und eine Datei
`api/status`.
- Ein kleines Skript kann den Ordner bauen:
  - `zustand.PFAD` und `wuensche.PFAD` auf ein Temp-Verzeichnis biegen.
  - `web.dashboard_daten()` als `api/status` und `web.seite_mit_version()[1]`
    als `index.html` in einen Ordner schreiben.
  - `logo.svg` und `figtree.woff2` aus `zugbot/static/` mit in den Ordner
    kopieren.
  - Den Ordner mit `python3 -m http.server 8765` ausliefern.
- Für realistische Fahrten einen echten Plan in den Temp-Zustand legen. Ein
  Beispiel für einen Plan steht in `tests/test_tram_wahl.py`
  (`plan_heute_frueh`).
- POST-Aufrufe gibt es in so einer Vorschau nicht. Um das Speichern zu
  prüfen, `window.fetch` im Browser überschreiben und die Nutzlast ansehen.
- Immer in **Handybreite (375px)**, **hell und dunkel** ansehen. Für den
  Stapel die Zustände vor der Fahrt, mit Verspätung, unterwegs und „frei“
  prüfen; Zeiten relativ zu „jetzt“ bauen, sonst fallen Optionen weg.
- Stapelkarten testen `tests/test_stapel.py`, die Auslieferung der Bilder
  `tests/test_web.py`.

**Deploy:** `./deploy/deploy.sh` (kopiert auf den Pi und startet den Dienst
neu).
- Der Dienst braucht etwa 15–20 s, bis er wieder antwortet.
- Das Handy lädt die neue Seite dann von selbst.
- Vorher mit dem Nutzer absprechen.

**Regeln des Nutzers für die Arbeit am Projekt:**
- Bei größeren Änderungen erst einen Plan zeigen und auf sein OK warten.
- Auf dem Pi nichts stoppen, löschen oder deaktivieren, ohne zu fragen.
- Den „Studibot“ auf dem Pi nicht anfassen.
- Secrets nur in der nicht committeten `.env`. Den Dashboard-Schlüssel, das
  ntfy-Topic und die DB-Keys nie ausgeben.
- Commits, README und Texte auf Deutsch.
