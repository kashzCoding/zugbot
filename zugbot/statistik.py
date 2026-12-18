"""Statistik: jede gefahrene Fahrt dauerhaft in SQLite (daten/statistik.db).

Als gefahren zählt die Verbindung, die bei der Ankunft im Plan stand ("dein Zug").
Der Dienst trägt sie kurz nach der Ankunft ein (eintragen); was in den letzten
Tagen noch im Zustand steht, holt er dabei von selbst nach.

Was die Zahlen bedeuten:
- im Zug:      Fahrzeit aller Fahrzeuge (auch Tram/Bus), Warten = der Rest bis zur Ankunft
- Verspätung:  echte Ankunft gegen den Plan bei deiner Abfahrt. Musste unterwegs neu
               geplant werden, zählt die verlorene Zeit also mit. Zu früh = 0.
- verpasst:    ein Anschluss war nach Echtzeit weg, und du bist nicht doch mitgefahren
- Kilometer:   entlang des Streckenverlaufs der Fahrt (Transitous). Im Fahrplan selbst
               stehen keine. Je Linie und Strecke nur einmal abgefragt.
"""

from __future__ import annotations

import logging
import math
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from typing import Optional

from . import bewertung, config
from .bahn import BahnFehler
from .bewertung import Regeln
from .modell import Abschnitt, Verbindung, basis_id

log = logging.getLogger(__name__)
PFAD = config.DATEN_DIR / "statistik.db"
NACH_ANKUNFT_MIN = 5         # so lange prüft die Überwachung die Ankunft noch nach
KM_NOCHMAL = timedelta(hours=1)
WOCHENTAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS fahrten (
  datum TEXT NOT NULL, richtung TEXT NOT NULL,
  verbindung TEXT NOT NULL,               -- Linien und Planzeiten, erkennt eine spätere Änderung
  ab_plan TEXT NOT NULL, ab_echt TEXT NOT NULL, an_plan TEXT NOT NULL, an_echt TEXT NOT NULL,
  zug_min INTEGER NOT NULL, warten_min INTEGER NOT NULL, verspaetung_min INTEGER NOT NULL,
  umstiege INTEGER NOT NULL, verpasst INTEGER NOT NULL,
  km REAL,                                -- NULL = noch nicht bekannt
  gefahren INTEGER NOT NULL DEFAULT 1,    -- 0 = "nicht gefahren" getippt
  PRIMARY KEY (datum, richtung)
);
CREATE TABLE IF NOT EXISTS strecken (
  linie TEXT NOT NULL, von TEXT NOT NULL, nach TEXT NOT NULL, km REAL NOT NULL,
  PRIMARY KEY (linie, von, nach)
);
"""


@contextmanager
def _db():
    """Eine Verbindung je Zugriff: Dienst und Dashboard laufen in verschiedenen Threads."""
    PFAD.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(PFAD, timeout=10)
    try:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        with db:
            yield db
    finally:
        db.close()


# ------------------------------------------------------------ Aufzeichnen
def zug_schluessel(a: Abschnitt) -> str:
    return f"{a.linie}@{a.ab_plan.isoformat()}"


def abfahrt_merken(p: dict, richtung: str, v: Verbindung, jetzt: datetime) -> None:
    """Beim Losfahren die geplante Ankunft festhalten: daran misst sich die Verspätung."""
    start = p.setdefault("start", {})
    erster = zug_schluessel(v.fahrten[0])
    if v.ab <= jetzt and (start.get(richtung) or {}).get("zug") != erster:
        start[richtung] = {"zug": erster, "an_plan": v.an_plan.isoformat()}


def verpasst_merken(p: dict, richtung: str, v: Verbindung, regeln: Regeln, jetzt: datetime) -> None:
    """Unterwegs neu geplant: welche Anschlüsse laut Echtzeit weg waren."""
    if v.ab > jetzt:
        return       # noch nicht los, also auch nichts verpasst
    liste = p.setdefault("verpasst", {}).setdefault(richtung, [])
    for u in bewertung.umstiege(v, regeln):
        k = zug_schluessel(v.fahrten[u.nach_index + 1])
        if u.verpasst and k not in liste:
            liste.append(k)


def _verpasst(p: dict, richtung: str, v: Verbindung, regeln: Regeln) -> int:
    im_plan = {zug_schluessel(a) for a in v.fahrten}
    weg = {k for k in (p.get("verpasst") or {}).get(richtung, []) if k not in im_plan}
    # Anschluss weg und kein Ersatz gefunden. Hast du den Zug selbst gewählt, saßt du drin.
    dein = ((p.get("zug") or {}).get(richtung) or {}).get("ab_plan", "")
    for u in bewertung.umstiege(v, regeln):
        a = v.fahrten[u.nach_index + 1]
        if u.verpasst and not (dein and datetime.fromisoformat(dein) == a.ab_plan):
            weg.add(zug_schluessel(a))
    return min(len(weg), max(1, v.umstiege)) if weg else 0


def _zeile(p: dict, d: str, richtung: str, v: Verbindung, regeln: Regeln) -> dict:
    start = (p.get("start") or {}).get(richtung) or {}
    an_plan = datetime.fromisoformat(start["an_plan"]) \
        if start.get("zug") == zug_schluessel(v.fahrten[0]) else v.an_plan
    gesamt = v.dauer_min
    zug = min(gesamt, sum(max(0, a.fahrzeit_min) for a in v.fahrten))
    return {"datum": d, "richtung": richtung, "verbindung": v.schluessel(),
            "ab_plan": v.ab_plan.isoformat(), "ab_echt": v.ab.isoformat(),
            "an_plan": an_plan.isoformat(), "an_echt": v.an.isoformat(),
            "zug_min": zug, "warten_min": gesamt - zug,
            "verspaetung_min": max(0, round((v.an - an_plan).total_seconds() / 60)),
            "umstiege": v.umstiege, "verpasst": _verpasst(p, richtung, v, regeln)}


_km_versucht: dict[tuple, datetime] = {}


def eintragen(z: dict, regeln: Regeln, jetzt: datetime, bahn=None) -> None:
    """Alle angekommenen Fahrten aus dem Zustand übernehmen, die noch fehlen."""
    with _db() as db:
        da = {(r["datum"], r["richtung"]): r for r in db.execute("SELECT * FROM fahrten ORDER BY datum DESC LIMIT 30")}
    for d, p in z.get("plaene", {}).items():
        for r in ("hin", "rueck"):
            if not p.get(r):
                continue
            v = Verbindung.aus_dict(p[r])
            if not v.fahrten or v.an > jetzt - timedelta(minutes=NACH_ANKUNFT_MIN) \
                    or any(a.ausfall for a in v.fahrten):
                continue      # noch unterwegs, oder sie ist so gar nicht gefahren
            alt = da.get((d, r))
            if alt is None or alt["verbindung"] != v.schluessel():
                zeile = _zeile(p, d, r, v, regeln)
                spalten = list(zeile)
                with _db() as db:      # "gefahren" bleibt, falls es die Fahrt schon gab
                    db.execute(
                        f"INSERT INTO fahrten ({', '.join(spalten)}) VALUES ({', '.join(':' + s for s in spalten)}) "
                        f"ON CONFLICT (datum, richtung) DO UPDATE SET km = NULL, "
                        + ", ".join(f"{s} = excluded.{s}" for s in spalten[2:]), zeile)
                log.info("Statistik: %s %s %s", d, r, v.schluessel())
            elif alt["km"] is not None:
                continue
            if bahn is not None and jetzt - _km_versucht.get((d, r), jetzt - KM_NOCHMAL) >= KM_NOCHMAL:
                _km_versucht[(d, r)] = jetzt
                km = _fahrt_km(v, bahn)
                if km is not None:
                    with _db() as db:
                        db.execute("UPDATE fahrten SET km = ? WHERE datum = ? AND richtung = ?", (km, d, r))


def gefahren_setzen(d: date, richtung: str, gefahren: bool) -> bool:
    """Knopf "nicht gefahren" / "doch gefahren". False = diese Fahrt gibt es nicht."""
    with _db() as db:
        return db.execute("UPDATE fahrten SET gefahren = ? WHERE datum = ? AND richtung = ?",
                          (int(gefahren), d.isoformat(), richtung)).rowcount > 0


# ------------------------------------------------------------ Kilometer
def _abstand(a: tuple, b: tuple) -> float:
    """Luftlinie in km zwischen (Breite, Länge)."""
    p = math.pi / 180
    q = math.sin((b[0] - a[0]) * p / 2) ** 2 \
        + math.cos(a[0] * p) * math.cos(b[0] * p) * math.sin((b[1] - a[1]) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(q))


def _punkte(text: str, genauigkeit: int) -> list[tuple]:
    """Streckenverlauf entpacken (Google "encoded polyline")."""
    punkte, i, stand = [], 0, [0, 0]
    while i < len(text):
        for k in (0, 1):
            wert = verschiebung = 0
            while True:
                c = ord(text[i]) - 63
                i += 1
                wert |= (c & 31) << verschiebung
                verschiebung += 5
                if c < 32:
                    break
            stand[k] += ~(wert >> 1) if wert & 1 else wert >> 1
        punkte.append((stand[0] / 10 ** genauigkeit, stand[1] / 10 ** genauigkeit))
    return punkte


def strecke_km(leg: dict, von: str, nach: str) -> Optional[float]:
    """Länge einer Fahrt zwischen zwei Halten. leg = die ganze Fahrt mit allen Halten."""
    halte = [leg.get("from") or {}] + (leg.get("intermediateStops") or []) + [leg.get("to") or {}]
    i = next((k for k, h in enumerate(halte) if basis_id(h.get("stopId") or "") == basis_id(von)), None)
    if i is None:
        return None
    j = next((k for k in range(i + 1, len(halte)) if basis_id(halte[k].get("stopId") or "") == basis_id(nach)), None)
    if j is None:
        return None
    orte = [(h["lat"], h["lon"]) for h in halte[i:j + 1]]
    summe = lambda ps: sum(_abstand(a, b) for a, b in zip(ps, ps[1:]))
    ueber_halte = summe(orte)
    g = leg.get("legGeometry") or {}
    punkte = _punkte(g.get("points") or "", g.get("precision") or 6)
    if punkte:
        naechster = lambda ort, ab: min(range(ab, len(punkte)), key=lambda k: _abstand(punkte[k], ort))
        a = naechster(orte[0], 0)
        km = summe(punkte[a:naechster(orte[-1], a) + 1])
        # Unplausibel (Verlauf passt nicht zu den Halten): lieber von Halt zu Halt
        if 0.95 * ueber_halte <= km <= 1.6 * ueber_halte + 1:
            return round(km, 1)
    return round(ueber_halte, 1)


def _fahrt_km(v: Verbindung, bahn) -> Optional[float]:
    """Summe über alle Fahrzeuge, oder None, wenn ein Stück nicht zu ermitteln ist."""
    gesamt = 0.0
    for a in v.fahrten:
        key = (a.linie, a.von.basis, a.nach.basis)
        with _db() as db:
            zeile = db.execute("SELECT km FROM strecken WHERE linie = ? AND von = ? AND nach = ?", key).fetchone()
        if zeile:
            gesamt += zeile["km"]
            continue
        if not a.trip_id:
            return None
        try:
            legs = bahn.fahrt(a.trip_id, verlauf=True).get("legs") or []
            km = strecke_km(legs[0], a.von.id, a.nach.id) if legs else None
        except (BahnFehler, ValueError, KeyError, IndexError) as exc:
            log.info("Kilometer für %s nicht abrufbar: %s", a.linie, exc)
            return None
        if km is None:
            return None
        with _db() as db:
            db.execute("INSERT OR REPLACE INTO strecken VALUES (?, ?, ?, ?)", key + (km,))
        gesamt += km
    return round(gesamt, 1)


# ------------------------------------------------------------ Auswerten
def _dauer(minuten: int) -> str:
    h, m = divmod(minuten, 60)
    return f"{h} h {m:02d}" if h else f"{m} min"


def _km(zeilen: list) -> str:
    werte = [r["km"] for r in zeilen if r["km"] is not None]
    return f"{round(sum(werte)):,} km".replace(",", ".") if werte else ""


def _serie(zeilen: list) -> int:
    """Fahrtage in Folge ohne verpassten Anschluss, vom letzten Fahrtag rückwärts."""
    tage: dict[str, int] = {}
    for r in zeilen:
        tage[r["datum"]] = tage.get(r["datum"], 0) + r["verpasst"]
    n = 0
    for d in sorted(tage, reverse=True):
        if tage[d]:
            break
        n += 1
    return n


def _wochen(zeilen: list, montag: date) -> list[dict]:
    """Semester-Ansicht: eine Summe je Kalenderwoche, von der ersten Fahrt bis heute."""
    je: dict[date, dict] = {}
    for r in zeilen:
        d = date.fromisoformat(r["datum"])
        w = je.setdefault(d - timedelta(days=d.weekday()), {"zug": 0, "warten": 0, "verspaetung": 0})
        w["zug"] += r["zug_min"]
        w["warten"] += r["warten_min"]
        w["verspaetung"] += r["verspaetung_min"]
    leer = {"zug": 0, "warten": 0, "verspaetung": 0}
    erste = min(je)
    anzahl = (montag - erste).days // 7 + 1
    return [{"name": f"{w.day}.{w.month}.", "heute": w == montag, **je.get(w, leer)}
            for w in (erste + timedelta(weeks=i) for i in range(anzahl))]


def heute_gefahren(heute: date) -> list[dict]:
    """Angekommene Fahrten von heute, für den Knopf "nicht gefahren"."""
    with _db() as db:
        zeilen = db.execute("SELECT * FROM fahrten WHERE datum = ?", (heute.isoformat(),)).fetchall()
    return [{"richtung": r["richtung"], "gefahren": bool(r["gefahren"])} for r in zeilen]


def auswerten(heute: date, semester_ab: Optional[date] = None) -> dict:
    """Alles für die Seite "Statistik". Leere Abschnitte fehlen, statt Nullen zu zeigen."""
    ab = (semester_ab or date.min).isoformat()
    with _db() as db:
        alle = db.execute("SELECT * FROM fahrten WHERE gefahren = 1 AND datum >= ? AND datum <= ? "
                          "ORDER BY datum, ab_echt", (ab, heute.isoformat())).fetchall()
    if not alle:
        return {"leer": True}
    minuten = lambda zeilen: sum(r["zug_min"] + r["warten_min"] for r in zeilen)
    montag = heute - timedelta(days=heute.weekday())
    woche = [r for r in alle if r["datum"] >= montag.isoformat()]
    von_heute = [r for r in alle if r["datum"] == heute.isoformat()]
    erste = date.fromisoformat(alle[0]["datum"])
    summe = lambda zeilen, spalte: sum(r[spalte] for r in zeilen)

    def anschluesse(zeilen) -> str:
        umstiege, verpasst = summe(zeilen, "umstiege"), summe(zeilen, "verpasst")
        return f"{max(0, umstiege - verpasst)} von {umstiege}" if umstiege else ""

    ergebnis = {
        "leer": False,
        "semester": _dauer(minuten(alle)), "semester_km": _km(alle),
        # Aufzeichnung begann mitten im Semester: dazusagen, sonst wirkt die Summe falsch
        "seit": f"{erste:%d.%m.}" if semester_ab is None or erste - semester_ab > timedelta(days=7) else "",
        "heute": _dauer(minuten(von_heute)) if von_heute else "",
        "serie": _serie(alle), "woche": None,
        "gesamt": {"minuten": minuten(alle), "warten_min": summe(alle, "warten_min"),
                   "verspaetung": summe(alle, "verspaetung_min"), "anschluesse": anschluesse(alle),
                   "km": _km(alle), "wochen": _wochen(alle, montag)},
    }
    if woche:
        tage = []
        for i, name in enumerate(WOCHENTAGE):
            d = (montag + timedelta(days=i)).isoformat()
            zeilen = [r for r in woche if r["datum"] == d]
            if i >= 5 and not zeilen:
                continue       # Wochenende nur, wenn du gefahren bist
            zug, warten = (sum(r[s] for r in zeilen) for s in ("zug_min", "warten_min"))
            tage.append({"name": name, "zug": zug, "warten": warten, "heute": d == heute.isoformat(),
                         "verspaetung": summe(zeilen, "verspaetung_min"),
                         "text": _dauer(zug + warten) if zeilen else ""})
        ergebnis["woche"] = {
            "gesamt": _dauer(minuten(woche)), "minuten": minuten(woche), "warten_min": summe(woche, "warten_min"),
            "zug": _dauer(sum(r["zug_min"] for r in woche)), "warten": _dauer(sum(r["warten_min"] for r in woche)),
            "tage": tage, "verspaetung": sum(r["verspaetung_min"] for r in woche),
            "anschluesse": anschluesse(woche),
            "km": _km(woche)}
    return ergebnis
