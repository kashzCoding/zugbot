# Frontend des Zug-Bots: Übergabe für ein Redesign

Dieses Dokument beschreibt die Web-App (das „Dashboard“) so genau, dass jemand
ohne Vorwissen das Design überarbeiten kann, ohne Funktionen kaputtzumachen.
Stand: Design „Drop“ (19.12.2026). Das Logo stammt noch aus dem Redesign
„Offline-Orange“, dessen Vorlagen in `docs/redesign/` liegen.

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
| Schrift | Geist (OFL), selbst ausgeliefert: `zugbot/static/geist.woff2`, Variable Font 100–900 | Eigene Schrift ohne externe Abfrage |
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

## 3. Aktuelles Design („Drop“)

Schwarz, Weiß und ein körniger Glutverlauf von Orange über Rot nach Schwarz. Sehr
große, haarfeine Zahlen, harte Kontraste, nichts, was nach Bahn-App aussieht.
Es gibt nur diese dunkle Fassung.

### Bedeutung der Farben
**Weiß gefüllt = deins oder Aktion, Rot = achte darauf.** Rot steht nie allein, es
ist immer ein Wort oder eine Zahl dabei („+2“, „fällt aus“, „neu“).

| Token | Wert | Wofür |
|---|---|---|
| `--schwarz`, `--weiss` | `#000000`, `#f2f2f0` | Grund und Schrift, umgekehrt auf weißen Flächen |
| `--grau` / `--grau-auf-weiss` | `#8f8f8f` / `#5c5c5c` | Nebentext |
| `--kachel`, `--linie` | `#151515`, `#222222` | Kacheln, Trennlinien |
| `--signal` | `#e5322d` | Punkte, nie Schrift |
| `--rot-auf-schwarz` / `--rot-auf-weiss` | `#ff4b3e` / `#d9182b` | Rot als Schrift |
| `--g1` bis `--g5` | | Verlauf, in `.knapp` mit engeren Farben |
| `--radius`, `--rand` | `24px`, `20px` | Kacheln, Seitenrand |

### Glutverlauf (`.glut`)
- Zwei Lagen: das Orange oben, das Rot darunter. Die Körnung (`--korn`, ein SVG mit
  `feTurbulence`) liegt mit `overlay` darüber.
- Die Höhe `--hoch` zeigt die Restzeit (`glut()`): 300px ab 60 min bis 600px kurz vor
  der Abfahrt, 640px im knappen Zustand.
- **Das Orange bleibt absichtlich am oberen Rand.** Weiß auf `#ff6a24` hat nur 2,6:1,
  weiter unten wären Datum und „live“ nicht lesbar. Wer den Verlauf ändert, muss den
  Kontrast an den Textstellen neu rechnen (Text 4,5:1, die große Zahl 3:1), mit und
  ohne iPhone-Notch.
- **Als App vom Home-Bildschirm** (`html.app`, erkannt über `navigator.standalone`) legt iOS
  einen Schleier hinter die Statusleiste, in der Hintergrundfarbe der Seite. Bei Schwarz war
  das ein dunkler Balken über dem Verlauf. Deshalb ist der Grund dort rot (`--kante`), auf
  „Woche“ und bei offenem Blatt schwarz, und der Kopf steht 14px tiefer.
- Der Live-Punkt ist deshalb weiß mit rotem Rand: Rot auf Rot sieht man nicht.

### Typografie
- Nur Geist (`geist.woff2`, vom Pi ausgeliefert), überall `tabular-nums`.
- Große Zahl bis 270px mit Stärke 200, sonst 400 bis 600. Stufen als `--gr12` bis `--gr34`.
- Fließtext mindestens 16px. Keine Großbuchstaben-Titel.

### Bewegung
Live-Punkt blinkt (1,6 s), die Zahl rollt beim Wechsel (300 ms), der Hinweis schiebt sich
herein (280 ms), der knappe Zustand glimmt (2,6 s). Bei `prefers-reduced-motion` ist alles aus.

### Logo
Zugfront auf orangem Quadrat, fertig aus `docs/redesign/`. Bitte nicht neu zeichnen.

### Layout
- **Drei Seiten nebeneinander** (`.pager`, `scroll-snap-type: x mandatory`): Abfahrt,
  Jetzt, Woche. Beim Öffnen und nach 10 min Pause steht sie auf „Jetzt“. Die Tab-Leiste
  unten (`#tabs`) ist die Tipp-Alternative zum Wischen.
- Nur „Abfahrt“ scrollt senkrecht (`.blatt.rollt`). Passen „Jetzt“ oder „Woche“ auf einen
  sehr kleinen Bildschirm nicht, dürfen sie zur Sicherheit auch scrollen (`passen()`).
- `env(safe-area-inset-*)` für die Notch, `100dvh` wegen Safaris Adressleiste.
- **Ab 880px** stehen alle drei Seiten nebeneinander, ohne Tab-Leiste.

---

## 4. Aufbau der drei Seiten

### 4.1 Jetzt (`jetztSeite`, Start)
Immer die nächste oder laufende Fahrt (`jetztFahrt`). Ist heute alles erledigt, die von morgen.
- **Kopf:** Datum, rechts „live“ (Fahrt vor weniger als 2 min geprüft), sonst
  „Stand 15:16“ oder „offline, Stand 15:16“ (`standZeigen`).
- **Große Zahl:** Minuten bis zum nächsten Schritt, ab 100 min „1:52“ und „Stunden“.
  Unterwegs zählt sie zum Umstieg, zum Anschluss und zur Ankunft (`wo`). Die Seite
  zählt selbst mit, ohne den Pi zu fragen.
- **Satz** darunter, für Vorleser steht dasselbe in der `h1` (`#j-titel`).
- **Kacheln:** Gleis (weiß), Umstieg, Zu Hause bzw. Ankunft.
- **Streckenlinie** (`streckeHtml`): weiß = im Zug, gestrichelt = Umstieg, roter Punkt = jetzt.
- **Knapp** (`kopf.knapp`, unter 5 min oder Umstieg reicht nach den Regeln nicht): enger
  Verlauf, Umstieg in Rot auf Weiß, „Falls verpasst“ und **„Plan B merken“**. Den
  gemerkten Zug nimmt der Bot von selbst, sobald der Anschluss weg ist.
- **Ausfall:** gleicher Verlauf, mein Vorschlag in den Kacheln und „Zug wählen“.
- **Frei oder fertig:** Die große Zahl zählt die Tage bis zur nächsten Uni
  (`naechste_uni`), die Kacheln zeigen Tag, Beginn und Campus. Vorher stand dort nur
  „Heute frei“ auf fast leerem Bildschirm, in der Weihnachtspause wochenlang.
- **Ohne Zahl** steht dort ein Wort („Zurück?“, „Da“, „Offline“), `zahlSetzen(text, true)`.
- Nach der Ankunft „Nicht gefahren“ für die Statistik.

### 4.2 Blatt „Mehr zur Fahrt“ (`#mehr`, `mehrZeichnen`)
Ein `<dialog>` von unten: Ersatzzüge („Nehme ich“), Verbindungen als Chips, Zeitstrahl
(`strahl`), Trams (`stadtBox`, „Weitere Trams laden“) und die Meldungen von heute.
Trams zeigt die Seite auch, wenn sie zu spät kommen: Am 24.11. war die Liste bei
Verspätung leer, obwohl der Nutzer eine nahm.

### 4.3 Abfahrt (`abfahrtSeite`)
- Titel mit Startort und Richtung, Pillen Heute / Morgen / Zur Uni (bzw. Nach Hause).
- **Heute:** die nächsten Züge aus `api/zuege` mit DB-Echtzeit. **Morgen:** nur die zwei
  bis drei geplanten Verbindungen, so weit reicht die DB-Tafel nicht.
- Eine Zeile (`zeileHtml`): Zeit, Linie mit Verspätung, ein Punkt je 10 min Fahrzeit,
  Ankunft, „in 22 min“ (unter 90 min) und Gleis. Der eigene Zug ist weiß („dein Zug“),
  Ausfälle sind durchgestrichen und nennen den nächsten Zug.
- **Antippen wählt.** Unten erscheint „16:38 gewählt“ mit „Rückgängig“. Erst nach 5 s
  (`BEDENKZEIT`) geht die Wahl an den Pi, sonst gäbe es für jeden Fehltipp einen Push.
  Wird die Seite vorher verlassen, schickt sie die Wahl sofort ab.
- Ist die Rückfahrt noch offen, legt der gewählte Zug auch die Rückfahrtzeit fest.
  **Warum offen:** Nach Stundenplan-Ende stimmte sie fast nie, und falsche Pushs nerven.
- Darunter Stundenplan mit „Ändern“, Zeiten für andere Tage, Kalender-Abo, Quellen.
  **Die Quellenangaben sind Pflicht** (Lizenz).

### 4.4 Woche (`wocheSeite`)
- Umschalter Diese Woche / Semester, Verlaufskachel mit den Stunden und einer
  Punktesäule je Tag bzw. Woche. Ein Punkt ist 15 min (Semester: steht in der Legende),
  schwarz ist Verspätung, heute ist größer.
- Darunter Anschlüsse, Tage am Stück ohne Verpasser, Strecke.
- Ohne Fahrten nur „Ab der ersten Fahrt siehst du hier deine Woche.“
- Was die Zahlen genau bedeuten, steht oben in `zugbot/statistik.py`.

### 4.5 Zeiten anpassen (`#anpassen`, Assistent in vier Schritten)
Ein Blatt von unten: Tag, Hinfahrt, Rückfahrt, Prüfen. Oben vier Balken, frühere
Schritte lassen sich antippen. Fehler stehen rot unter den Knöpfen.
**Warum Schritt für Schritt:** Das lange Formular davor fand der Nutzer unübersichtlich.
Der Zustand liegt in `wz` und überlebt das Neuladen der Daten.

### 4.6 Ohne Daten (`offlineZeigen`)
„Dein Handy ist offline“, „Der Pi antwortet nicht“ oder „Der Pi meldet einen Fehler“, je
mit „Erneut laden“. Gibt es schon Daten, bleiben sie stehen und oben steht der Stand.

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
- **Gemerkt in `sessionStorage`:** nur die Reload-Sperre (`zugbot-neu`).
- **Lokaler UI-Zustand** (geht beim Neuladen der Seite verloren): `seite`, `blick`
  (Tag und Richtung auf „Abfahrt“), `auswahl` (gezeigte Verbindung), `tramWahl`,
  `zeitraum`, `vorgemerkt` (Wahl in der Bedenkzeit) und `wz`.
- **Knöpfe zeigen ihren Fortschritt im eigenen Text** (`knopfSenden`), Ergebnisse
  stehen im Hinweis unten (`toast`).
- **Barrierefreiheit:** Tippflächen ab 44px, sichtbarer Tastaturfokus,
  `aria-pressed` an Pillen und Chips, `role="status"` am Hinweis.

---

## 6. Datenschnittstelle

Alle Aufrufe sind relativ zur Seite. Antworten kommen als JSON; Fehler haben
HTTP 4xx und `{"fehler": "Text für den Nutzer"}`.

| Aufruf | Inhalt | Wirkung |
|---|---|---|
| `GET api/status[?offen=2026-11-30:rueck,…]` | | Alles für die Seite (siehe unten) |
| `POST api/waehlen` | `{datum, richtung, schluessel}` | Option überwachen |
| `POST api/zug` | `{datum, richtung, pt, linie}` | Bestimmten Zug oder bestimmte Tram nehmen („Nehme ich“). `pt` = Plan-Abfahrt `yymmddHHMM` |
| `GET api/zuege?richtung=hin\|rueck` | | Die nächsten Züge heute für „Abfahrt“: `{zuege, bahnhof, ziel_name, offen, leer, fehler}`. `leer` ist der Satz, wenn es nichts gibt |
| `POST api/planb` | `{datum, richtung, pt, linie, merken: true\|false}` | Plan B merken oder vergessen |
| `POST api/tafel` | `{datum, richtung}` | Abfahrtstafel laden (nutzt die Seite nicht mehr) |
| `POST api/trams` | `{datum, richtung}` | Weitere Trams live laden |
| `POST api/gefahren` | `{datum, richtung, gefahren: true\|false}` | Fahrt in der Statistik zählen oder nicht, nur heute |
| `POST api/anpassen` | `{datum, an, los_ab, rueck_ab, heim_bis, campus, hin_von, hin_nach, rueck_von, rueck_nach}` oder `{datum, zuruecksetzen: true}` oder `{datum, nur_rueck: true, rueck_ab}` | Eigene Zeiten speichern |

### Aufbau von `api/status` (gekürzt)
```jsonc
{
  "datum": "Montag, 30. November", "modus": "Live · geprüft 07:12",
  "stoerung": "", "stand_iso": "2026-11-30T07:12:04+01:00", "aktualisiert": "07:12", "version": "3f9a1c2b…", "start_tag": 0,
  "kopf": { /* fahrt_daten + */ "datum": "2026-11-30", "r": "hin", "ziel_kurz": "Lichtwiese",
            "alternativen": [{"art":"wahl|plan_b|…","text","knopf","pt","linie","gleis","gemerkt"}],
            "knapp": {"minuten","verpasst","ort","von_gleis","nach_gleis","steig","linie"} /* oder null */,
            "stapel": [{"linie","art":"zug|tram","schritt","von","ab","nach","an","ab_iso","an_iso",
                        "kachel","kachel_titel":"GLEIS|LINIE","plus","knapp",
                        "plus_min","ausfall","umstieg_min","gleis","gleis_an","gleis_alt","richtung"}]
            /* oder leer: */ "leer": "Heute frei", "zeile": "Morgen 06:37 ab Gelnhausen" },
  "naechste_uni": {"datum","tage": 23,"kurz": "Mo","tag": "11. Januar","beginn": "08:00","campus","titel"} /* nur wenn kopf leer ist, sonst null */,
  "statistik": {"leer": false, "semester": "31 h 11", "semester_km": "1.433 km", "seit": "15.12.",
                "heute": "1 h 42", "serie": 6,
                "woche": {"gesamt","zug","warten","verspaetung": 32,"anschluesse": "18 von 18","km",
                          "tage": [{"name": "Mo","zug": 150,"warten": 37,"text": "3 h 07","heute": false}]} /* oder null */},
  "gefahren_heute": [{"richtung": "hin", "gefahren": true}],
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
         "schluessel": "…", "gewaehlt": true, "wird_gewaehlt": false, "empfohlen": true, "fahrplan": false, "stapel": [...], "ziel_kurz": "Lichtwiese",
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

- **IDs:** `datum`, `live`, `modus`, `ziehen`, `pager`, `s-abfahrt`, `s-jetzt`,
  `s-woche`, `glut`, `zahl`, `j-titel`, `j-text`, `j-fuss`, `abfahrt`, `plan`,
  `links`, `kalender`, `stand`, `woche`, `tabs`, `toast`, `mehr`, `mehr-inhalt`,
  `anpassen`, `a-wz`, `a-meldung`, `a-speichern`, `a-zurueck`, `wz-hin`, `wz-rueck`.
- **Klick-Attribute:**
  - Seiten und Blätter: `data-seite`, `data-mehr`, `data-schliessen`, `data-neuladen`.
  - Abfahrt: `data-pille`, `data-nimm`, `data-rueckgaengig`, `data-zuliste`,
    `data-aendern` + `data-schritt`.
  - Fahrt: `data-zeigen` + `data-key`, `data-waehlen`, `data-tram`, `data-trams`,
    `data-zug` (mit `data-linie`, `data-datum`, `data-richtung`), `data-planb`,
    `data-gefahren`.
  - Woche: `data-zeitraum`. Assistent: alles mit `data-wz-…`.
- **Klassen mit Logik:** `.blatt` (Seite), `.rollt` (darf scrollen), `.knapp`.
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
17. **Drei Seiten statt Scrollen und Statistik** (18.12.): Das Wichtigste passt
    ohne Scrollen auf einen Bildschirm, Details liegen links, die Statistik
    rechts. Deshalb blättert Wischen keine Optionen mehr.
18. **„Jetzt“ nur noch mit Countdown und Karten** (18.12.): Chips, Reiter und
    Meldungen stehen auf „Fahrplan“, dort ist höchstens eine Fahrt aufgeklappt. Die
    Nachbarseiten schauen nicht mehr hervor.

19. **Design „Drop“** (19.12.): Der Nutzer wollte eine Oberfläche, die nicht nach Bahn
    aussieht, mit einer einzigen großen Zahl. Aus dem Kartenstapel wurden Zahl, Satz und
    Kacheln, aus „Fahrplan“ eine Liste der echten Züge, in der man mit einem Tipp wählt.
    Neu dazu: Plan B. Farben und Namen in den Punkten 2 bis 18 sind Geschichte.

**Durchgehende Leitlinien, die sich bewährt haben:**
- Auf dem Handy zählt die **nächste Handlung**, nicht die Vollständigkeit.
  Details sind erst auf Tipp zu sehen (zugeklappt, „3 weitere Züge“,
  „Weitere Trams laden“).
- **Weiß gefüllt heißt „deins oder Aktion“**, Rot heißt „achte darauf“. Nicht vermischen.
- Bei Verspätung **nie eine leere Liste** zeigen. Lieber die nächsten
  Möglichkeiten, gekennzeichnet als zu spät oder knapp.
- **Ehrliche Zustände:** „Der Pi antwortet nicht“ ist etwas anderes als
  „Dein Handy ist offline“ oder „Anzeigefehler“.
- Große Tippflächen (mindestens 44px). Zeitfelder mit `font-size: 16px`
  oder mehr, sonst zoomt iOS hinein.

---

## 9. Ton der Texte

- Du-Form, kurz, kein Ausrufezeichen, keine Emojis im Text.
- Uhrzeiten als `08:12`, Dauer als „1 h 35 min“, Verspätung als „+4“ bzw.
  „+4 min“.
- Haltestellen kurz: „Frankfurt Hbf“, „TU-Lichtwiese/Campus“.
- Knöpfe als Verb oder Ich-Satz: „Nehme ich“, „Plan B merken“, „Zug wählen“,
  „Speichern“.

---

## 10. Lokal ansehen und testen

**Tests** (Python 3.9, im Projektordner):
```bash
.venv/bin/python -m pytest -q
```
Es gibt gut 150 Tests. Sie prüfen auch die Daten, die die Seite bekommt
(z. B. `tests/test_tram_wahl.py`, `tests/test_orte.py`).

**Vorschau ohne Pi:** Die Seite braucht nur `index.html` und eine Datei
`api/status`.
- Ein kleines Skript kann den Ordner bauen:
  - `zustand.PFAD` und `wuensche.PFAD` auf ein Temp-Verzeichnis biegen.
  - `web.dashboard_daten()` als `api/status` und `web.seite_mit_version()[1]`
    als `index.html` in einen Ordner schreiben.
  - `logo.svg` und `geist.woff2` aus `zugbot/static/` mit in den Ordner
    kopieren.
  - Den Ordner mit `python3 -m http.server 8765` ausliefern.
- Für realistische Fahrten einen echten Plan in den Temp-Zustand legen. Ein
  Beispiel für einen Plan steht in `tests/test_tram_wahl.py`
  (`plan_heute_frueh`).
- POST-Aufrufe gibt es in so einer Vorschau nicht. Um das Speichern zu
  prüfen, `window.fetch` im Browser überschreiben und die Nutzlast ansehen.
- Immer in **390×844 und 390×664** (Safari mit Leisten) ansehen, am besten auch im
  iPhone-Simulator. Zustände: normal, knapp, Ausfall, unterwegs, offen, erledigt, frei,
  offline; Zeiten relativ zu „jetzt“ bauen, sonst fallen Optionen weg.
- Die Daten für „Jetzt“ testen `tests/test_stapel.py` und `tests/test_drop.py`, die Auslieferung der Bilder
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
