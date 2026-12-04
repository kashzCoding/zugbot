"""„Nehme ich“ nimmt genau den gewählten Zug, nie stillschweigend einen anderen.

Nachgespielt: 04.12., 07:25. Du sitzt im RE 50 nach Frankfurt Süd und tippst auf
S6 07:28. Der Umstieg hinein ist laut Echtzeit zu knapp, und hinter der S6 klappt
der Anschluss in Darmstadt nicht. Früher plante der Bot ab Frankfurt Süd neu und
nahm die S6 08:00, oben stand aber „Du nimmst S6 07:28“.
"""

from datetime import datetime

from zugbot import config
from zugbot.bewertung import Regeln
from zugbot.modell import TZ, Abschnitt, Halt, Teil, Verbindung
from zugbot.planer import Planer

E = config.einstellungen()
GELN = Halt(E["haltestellen"]["gelnhausen"]["id"], "Gelnhausen Bahnhof")
SUED = Halt("de-DELFI_de:06412:1866:1:1", "Frankfurt (Main) Süd")
DA = Halt(E["haltestellen"]["darmstadt_hbf"]["id"], "Darmstadt Hauptbahnhof")
LW = Halt("de-DELFI_de:06411:24730:2:2", "Darmstadt TU-Lichtwiese/Campus")


def t(h, m):
    return datetime(2026, 12, 4, h, m, tzinfo=TZ)


def ab(von, nach, a, b, linie, produkt="suburban", ab_ist=None, an_ist=None):
    return Abschnitt(von, nach, a, b, ab_ist=ab_ist, an_ist=an_ist, linie=linie, produkt=produkt)


RE = ab(GELN, SUED, t(6, 59), t(7, 27), "RE 50", "regionalExpress", ab_ist=t(6, 59), an_ist=t(7, 29))
S6_0728 = ab(SUED, DA, t(7, 28), t(7, 52), "S6", an_ist=t(7, 55))
TRAM_0757 = ab(DA, LW, t(7, 57), t(8, 10), "Tram 2", "tram")
TRAM_0808 = ab(DA, LW, t(8, 8), t(8, 26), "Tram 2", "tram")
S6_0800 = ab(SUED, DA, t(8, 0), t(8, 26), "S6")
RB81 = ab(DA, LW, t(8, 36), t(8, 49), "RB 81", "regional")


class Gleise:
    def ergaenzen(self, v):
        pass


def planer(monkeypatch, suche):
    p = object.__new__(Planer)
    p.e, p.regeln, p.gleise = E, Regeln.aus_einstellungen(E), Gleise()
    p.opt = {"hoechstens": 6, "zeitfenster_minuten": 90, "laenger_hoechstens_minuten": 40}
    monkeypatch.setattr(p, "_suche", suche)
    monkeypatch.setattr(p, "ziel_halte", lambda v: [LW.id])
    return p


def suche(halt, ziel, abfahrt, anzahl=5):
    if halt == SUED.id:
        return [Teil([S6_0728, TRAM_0757])] if abfahrt <= t(7, 28) else [Teil([S6_0800, RB81])]
    if halt == DA.id:
        return [Teil([TRAM_0808])] if abfahrt <= t(8, 8) else []
    return []


def plan():
    return Verbindung([Teil([RE]), Teil([S6_0800, RB81])], "hin", "lichtwiese", ziel_zeit=t(8, 0))


def test_gewaehlte_s6_bleibt(monkeypatch):
    p = planer(monkeypatch, suche)
    neu = p.ab_zug(plan(), SUED.id, "S6", t(7, 28), t(7, 25))
    linien = [(a.linie, f"{a.ab_plan:%H:%M}") for a in neu.fahrten]
    assert ("S6", "07:28") in linien and ("S6", "08:00") not in linien
    assert linien[0] == ("RE 50", "06:59")                      # gefahrener Abschnitt bleibt vorne
    assert linien[-1] == ("Tram 2", "08:08")                    # nur hinter der S6 neu geplant
    assert neu.hinweis.startswith("Du nimmst S6 07:28")


def test_ohne_weiterfahrt_trotzdem_dein_zug(monkeypatch):
    """Findet sich hinter deinem Zug nichts Besseres: dein Zug mit Warnung, kein anderer."""
    p = planer(monkeypatch, lambda halt, ziel, abfahrt, anzahl=5:
               suche(halt, ziel, abfahrt, anzahl) if halt == SUED.id else [])
    neu = p.ab_zug(plan(), SUED.id, "S6", t(7, 28), t(7, 25))
    assert any(a.linie == "S6" and a.ab_plan == t(7, 28) for a in neu.fahrten)
    assert "knapp" in neu.hinweis
