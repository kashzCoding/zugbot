"""„Nehme ich“ sucht auch den Weg zum Bahnhof passend neu.

Nachgespielt: 14.12., 16:44. Plan: Tram 3 17:21, S6 17:35. Gewählt wurde der
RE 60 18:07, die Tram 17:21 blieb stehen: 39 Minuten Umstieg in Darmstadt.
"""

from datetime import datetime, timedelta

import pytest

from zugbot import config
from zugbot.bewertung import Regeln
from zugbot.modell import TZ, Abschnitt, Halt, Teil, Verbindung
from zugbot.planer import Planer

E = config.einstellungen()


def halt(k):
    return Halt(E["haltestellen"][k]["id"], k)


GELN, DA, SCHLOSS, WILLY = map(halt, ("gelnhausen", "darmstadt_hbf", "schloss", "willy_brandt_platz"))
FFM = halt("frankfurt_hbf")


def t(h, m):
    return datetime(2026, 12, 14, h, m, tzinfo=TZ)


def ab(von, nach, a, b, linie, produkt="regionalExpress"):
    return Abschnitt(von, nach, a, b, linie=linie, produkt=produkt)


def tram(von, h, m, linie="Tram 3"):
    return ab(von, DA, t(h, m), t(h, m) + timedelta(minutes=7), linie, "tram")


TRAMS = [tram(WILLY, 17, m) for m in (6, 21, 36, 51)] + [tram(SCHLOSS, 17, m, "Tram 2") for m in (7, 22, 37, 52)]
ZUEGE = {t(17, 20): "S6", t(17, 35): "S6", t(18, 7): "RE 60"}


class Gleise:
    def ergaenzen(self, v):
        pass


@pytest.fixture
def planer(monkeypatch):
    p = object.__new__(Planer)
    p.e, p.regeln, p.gleise, p.trams = E, Regeln.aus_einstellungen(E), Gleise(), TRAMS

    def suche(von, nach, abfahrt=None, ankunft=None, anzahl=5, **_):
        if ankunft:
            passend = [a for a in p.trams if a.von.id == von and a.an_plan <= ankunft]
            return [Teil([a], "token") for a in passend[-anzahl:]]
        return [Teil([ab(DA, FFM, z, z + timedelta(minutes=18), l),
                      ab(FFM, GELN, z + timedelta(minutes=30), z + timedelta(minutes=70), "RB 51", "regional")])
                for z, l in ZUEGE.items() if von == DA.id and z >= abfahrt]
    monkeypatch.setattr(p, "_suche", suche)
    return p


def plan():
    return Verbindung([Teil([tram(WILLY, 17, 21)]),
                       Teil([ab(DA, GELN, t(17, 35), t(18, 56), "S6", "suburban")])], "rueck", "stadtmitte")


def kurz(v):
    return [f"{a.linie} {a.ab_plan:%H:%M}" for a in v.fahrten]


def test_spaeterer_zug_spaetere_tram(planer):
    neu = planer.ab_zug(plan(), DA.id, "RE 60", t(18, 7), t(16, 44))
    assert kurz(neu) == ["Tram 2 17:52", "RE 60 18:07", "RB 51 18:37"]      # an 17:59, 8 min Umstieg
    assert neu.teile[0].refresh_token                                      # bleibt live überwacht
    assert neu.hinweis == "Du nimmst RE 60 18:07, davor Tram 2 17:52"


def test_frueherer_zug_fruehere_tram(planer):
    neu = planer.ab_zug(plan(), DA.id, "S6", t(17, 20), t(16, 44))
    assert kurz(neu)[:2] in (["Tram 3 17:06", "S6 17:20"], ["Tram 2 17:07", "S6 17:20"])
    assert neu.fahrten[0].an_plan + timedelta(minutes=planer.regeln.umstieg_darmstadt_min) <= t(17, 20)


def test_schon_in_der_tram(planer):
    neu = planer.ab_zug(plan(), DA.id, "RE 60", t(18, 7), t(17, 24))
    assert kurz(neu)[0] == "Tram 3 17:21"


def test_keine_andere_tram_alter_weg_bleibt(planer):
    planer.trams = []
    neu = planer.ab_zug(plan(), DA.id, "RE 60", t(18, 7), t(16, 44))
    assert kurz(neu)[:2] == ["Tram 3 17:21", "RE 60 18:07"]


def test_andere_tram_am_bahnhof_laesst_den_zug(planer):
    """Hinfahrt, spätere Tram ab Darmstadt gewählt: der Zug davor bleibt."""
    zug = ab(GELN, DA, t(7, 0), t(8, 0), "RE 50")
    v = Verbindung([Teil([zug]), Teil([ab(DA, SCHLOSS, t(8, 10), t(8, 18), "Tram 3", "tram")])],
                   "hin", "stadtmitte", ziel_zeit=t(9, 50))
    weg = planer._weg_zum_zug(v, [zug], DA.id, "Tram 3", t(8, 30), t(6, 0))
    assert [a for w in weg for a in w.abschnitte] == [zug]
