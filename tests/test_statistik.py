"""Statistik: gefahrene Fahrten dauerhaft speichern und je Woche/Semester auswerten."""

from datetime import date, datetime, timedelta

import pytest

from zugbot import config, dienst, statistik, web
from zugbot.bewertung import Regeln
from zugbot.modell import TZ, Abschnitt, Halt, Teil, Verbindung

REGELN = Regeln.aus_einstellungen(config.einstellungen())
GELN, FFM, LW = Halt("x:1:1", "Gelnhausen Bahnhof"), Halt("x:1:2", "Frankfurt (Main) Hauptbahnhof"), Halt("x:1:3", "TU-Lichtwiese")
MO = date(2026, 12, 7)
SEMESTER = date(2026, 10, 12)


def t(h, m, d=MO):
    return datetime(d.year, d.month, d.day, h, m, tzinfo=TZ)


def fahrt(d=MO, plus=0, rb=(7, 30), linie="RB 82", re_plus=0, ausfall=False):
    """RE 50 06:37–07:18, RB 07:30–07:54: 41 + 24 min im Zug, 12 min Warten."""
    re = Abschnitt(GELN, FFM, t(6, 37, d), t(7, 18, d), an_ist=t(7, 18, d) + timedelta(minutes=re_plus),
                   linie="RE 50", produkt="regionalExpress", trip_id="re")
    ab, an = t(*rb, d), t(*rb, d) + timedelta(minutes=24)
    zug = Abschnitt(FFM, LW, ab, an, an_ist=an + timedelta(minutes=plus), linie=linie, produkt="regional",
                    trip_id="rb", ausfall=ausfall)
    return Verbindung([Teil([re, zug])], "hin", "lichtwiese")


def zustand(v, d=MO, **extra):
    return {"plaene": {d.isoformat(): {"hin": v.als_dict(), "rueck": None, **extra}}}


def zeilen():
    with statistik._db() as db:
        return [dict(r) for r in db.execute("SELECT * FROM fahrten ORDER BY datum")]


def test_erst_nach_der_ankunft_und_nur_einmal():
    z = zustand(fahrt(plus=6))
    statistik.eintragen(z, REGELN, t(7, 59))
    assert zeilen() == []                               # an 08:00, Überwachung läuft noch nach
    for _ in range(2):
        statistik.eintragen(z, REGELN, t(8, 6))
    (r,) = zeilen()
    assert (r["zug_min"], r["warten_min"], r["verspaetung_min"]) == (41 + 30, 12, 6)
    assert (r["umstiege"], r["verpasst"], r["km"], r["gefahren"]) == (1, 0, None, 1)


def test_ausgefallene_fahrt_zaehlt_nicht():
    statistik.eintragen(zustand(fahrt(ausfall=True)), REGELN, t(9, 0))
    assert zeilen() == []


def test_verpasster_anschluss_zaehlt_gegen_den_alten_plan():
    """RE +20: RB 07:30 ist weg, du nimmst die 08:00. Plan war an 07:54, echt 08:24."""
    p = {}
    statistik.abfahrt_merken(p, "hin", fahrt(), t(6, 30))
    assert not p["start"]                               # noch nicht los
    statistik.verpasst_merken(p, "hin", fahrt(re_plus=20), REGELN, t(6, 30))
    assert "verpasst" not in p
    statistik.abfahrt_merken(p, "hin", fahrt(), t(6, 38))
    statistik.verpasst_merken(p, "hin", fahrt(re_plus=20), REGELN, t(7, 20))
    neu = fahrt(rb=(8, 0), re_plus=20)
    statistik.abfahrt_merken(p, "hin", neu, t(7, 40))   # gleicher erster Zug: Plan bleibt der alte
    statistik.eintragen(zustand(neu, **p), REGELN, t(9, 0))
    (r,) = zeilen()
    assert (r["verpasst"], r["umstiege"], r["verspaetung_min"]) == (1, 1, 30)


def test_doch_bekommen_ist_nicht_verpasst():
    p = {}
    statistik.verpasst_merken(p, "hin", fahrt(re_plus=20), REGELN, t(7, 20))
    p["zug"] = {"hin": {"ab_plan": t(7, 30).isoformat()}}       # "Ja, bin drin"
    statistik.eintragen(zustand(fahrt(re_plus=20), **p), REGELN, t(9, 0))
    assert zeilen()[0]["verpasst"] == 0


def test_spaetere_aenderung_ersetzt_und_nicht_gefahren_bleibt():
    statistik.eintragen(zustand(fahrt()), REGELN, t(9, 0))
    assert statistik.gefahren_setzen(MO, "hin", False)
    statistik.eintragen(zustand(fahrt(rb=(7, 40))), REGELN, t(9, 0))
    (r,) = zeilen()
    assert r["gefahren"] == 0 and r["verbindung"].endswith("RB 82@0740")
    assert statistik.auswerten(MO, SEMESTER) == {"leer": True}
    assert not statistik.gefahren_setzen(MO, "rueck", False)


# ------------------------------------------------------------ Kilometer
class Bahn:
    def __init__(self):
        self.aufrufe = []

    def fahrt(self, trip_id, verlauf=False):
        self.aufrufe.append(trip_id)
        halte = [GELN, FFM] if trip_id == "re" else [FFM, LW]
        orte = [{"stopId": h.id, "lat": 50.0, "lon": 8.0 + 0.5 * i} for i, h in enumerate(halte)]
        return {"legs": [{"from": orte[0], "to": orte[1], "intermediateStops": [], "legGeometry": {"points": ""}}]}


def test_kilometer_je_strecke_nur_einmal_abfragen():
    bahn = Bahn()
    statistik.eintragen(zustand(fahrt()), REGELN, t(9, 0), bahn)
    di = MO + timedelta(days=1)
    statistik.eintragen(zustand(fahrt(di), di), REGELN, t(9, 0, di), bahn)
    assert bahn.aufrufe == ["re", "rb"]
    assert [r["km"] for r in zeilen()] == [pytest.approx(71.4, abs=0.3)] * 2


def test_streckenverlauf_nur_zwischen_deinen_halten():
    # Beispiel aus der Beschreibung des Formats: (38.5,-120.2) (40.7,-120.95) (43.252,-126.453)
    g = {"points": "_p~iF~ps|U_ulLnnqC_mqNvxq`@", "precision": 5}
    ps = statistik._punkte(g["points"], 5)
    assert ps == [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]
    h = [{"stopId": f"a:b:{i}", "lat": p[0], "lon": p[1]} for i, p in enumerate(ps)]
    leg = {"from": h[0], "intermediateStops": [h[1]], "to": h[2], "legGeometry": g}
    assert statistik.strecke_km(leg, "a:b:0", "a:b:1:7") == round(statistik._abstand(ps[0], ps[1]), 1)
    assert statistik.strecke_km(leg, "a:b:1", "a:b:0") is None          # falsche Richtung


# ------------------------------------------------------------ Auswertung
def test_leer():
    assert statistik.auswerten(MO, SEMESTER) == {"leer": True}


def test_zwei_wochen():
    for i in (0, 1, 2, 3, 4, 7, 8, 9):
        d = MO + timedelta(days=i)
        extra = {"verpasst": {"hin": ["weg"]}} if i == 2 else {}
        statistik.eintragen(zustand(fahrt(d, plus=i), d, **extra), REGELN, t(9, 0, d), Bahn())
    s = statistik.auswerten(MO + timedelta(days=9), SEMESTER)         # Mittwoch der zweiten Woche
    w = s["woche"]
    assert [x["name"] for x in w["tage"]] == ["Mo", "Di", "Mi", "Do", "Fr"]
    assert [x["zug"] for x in w["tage"]] == [72, 73, 74, 0, 0] and w["tage"][3]["text"] == ""
    assert w["gesamt"] == "4 h 15" and w["verspaetung"] == 7 + 8 + 9
    assert w["anschluesse"] == "3 von 3" and w["km"] == "214 km"
    assert s["heute"] == "1 h 26" and s["semester_km"] == "571 km" and s["seit"] == "07.12."
    assert s["serie"] == 5                                            # seit dem verpassten Mittwoch


def test_neue_woche_ohne_fahrt_zeigt_keine_nullen():
    statistik.eintragen(zustand(fahrt()), REGELN, t(9, 0))
    s = statistik.auswerten(MO + timedelta(days=7), SEMESTER)
    assert s["woche"] is None and s["heute"] == "" and s["semester"] == "1 h 17" and s["semester_km"] == ""


def test_wochenende_nur_wenn_gefahren():
    sa = MO + timedelta(days=5)
    statistik.eintragen(zustand(fahrt(sa), sa), REGELN, t(9, 0, sa))
    assert [x["name"] for x in statistik.auswerten(sa)["woche"]["tage"]][-1] == "Sa"


# ------------------------------------------------------------ Dienst und Dashboard
def test_fehler_haelt_den_dienst_nicht_auf(monkeypatch):
    def kaputt(*_):
        raise RuntimeError("Datei gesperrt")
    monkeypatch.setattr(statistik, "eintragen", kaputt)
    d = object.__new__(dienst.Dienst)
    d.regeln, d.bahn = REGELN, None
    d._statistik({}, t(9, 0))
    monkeypatch.setattr(statistik, "auswerten", kaputt)
    assert web._statistik_daten(MO)["statistik"] == {"fehler": True}


def test_knopf_nicht_gefahren():
    statistik.eintragen(zustand(fahrt()), REGELN, t(9, 0))
    anfrage = {"datum": MO.isoformat(), "richtung": "hin", "gefahren": False}
    assert web.gefahren(anfrage, t(12, 0))["ok"]
    assert statistik.heute_gefahren(MO) == [{"richtung": "hin", "gefahren": False}]
    web.gefahren({**anfrage, "gefahren": True}, t(12, 0))
    assert not statistik.auswerten(MO, SEMESTER)["leer"]
    for falsch in ({"gefahren": "nein"}, {"richtung": "quer"}, {"richtung": "rueck"}, {"datum": "2026-12-06"}):
        with pytest.raises(ValueError):
            web.gefahren({**anfrage, **falsch}, t(12, 0))
