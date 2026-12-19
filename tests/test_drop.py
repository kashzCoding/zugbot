"""Neue Seiten "Jetzt", "Abfahrt" und "Woche": Zugliste, knapper Umstieg, Plan B, Wochen."""

from datetime import date, datetime, timedelta

import pytest

from zugbot import config, dienst, statistik, tafel, web, wuensche, zustand
from zugbot.bewertung import Regeln
from zugbot.modell import TZ, Abschnitt, Halt, Teil, Verbindung

E = config.einstellungen()
REGELN = Regeln.aus_einstellungen(E)
H = E["haltestellen"]
LW = Halt(H["lichtwiese_bahnhof"]["id"], "Darmstadt TU-Lichtwiese Bahnhof")
FFM = Halt(H["frankfurt_hbf"]["id"], "Frankfurt (Main) Hauptbahnhof")
GELN = Halt(H["gelnhausen"]["id"], "Gelnhausen")


def heute(h, m):
    """Heutiges Datum, weil Wünsche nur für heute und später gelten."""
    d = datetime.now(TZ).date()
    return datetime(d.year, d.month, d.day, h, m, tzinfo=TZ)


def rueck(plus=0):
    rb = Abschnitt(LW, FFM, heute(16, 8), heute(16, 33), an_ist=heute(16, 33) + timedelta(minutes=plus),
                   gleis_ab="1", gleis_an="13", linie="RB 82", produkt="regional")
    re = Abschnitt(FFM, GELN, heute(16, 50), heute(17, 22), gleis_ab="9", linie="RE 50", produkt="regionalExpress")
    return Verbindung([Teil([rb, re])], "rueck", "lichtwiese")


def zug(h, m, linie="RB 82", **mehr):
    return {"id": f"x{h}{m}", "pt": f"{heute(h, m):%y%m%d%H%M}", "plan": f"{h:02d}:{m:02d}", "ist": f"{h:02d}:{m:02d}",
            "plus": 0, "ausfall": False, "linie": linie, "ziel": "Frankfurt(Main)Hbf", "ueber": "Frankfurt(Main)Hbf",
            "gleis": "1", "gleis_plan": "1", **mehr}


class Gleise:
    aktiv = True
    eva = {web.basis_id(str(h["id"])): str(h["eva"]) for h in H.values() if h.get("eva")}

    def __init__(self, zuege):
        self.zuege, self.anfragen = zuege, []

    def tafel(self, eva, von, bis, ziele):
        self.anfragen.append((eva, von, bis))
        return [dict(z) for z in self.zuege if f"{von:%y%m%d%H%M}" <= z["pt"] <= f"{bis:%y%m%d%H%M}"]


@pytest.fixture
def plan(tmp_path, monkeypatch):
    """Zustand und Wünsche in einem leeren Ordner, keine Abfragen im Hintergrund."""
    z = {"plaene": {heute(0, 0).date().isoformat(): {
        "tag": {"frei": False, "campus": "lichtwiese", "warnungen": [], "eigene": None,
                "termine": [{"titel": "Mathe", "raum": "L1", "campus": "lichtwiese",
                             "von": heute(9, 50).isoformat(), "bis": heute(15, 30).isoformat()}]},
        "hin": None, "rueck": rueck().als_dict(), "optionen": {"hin": [], "rueck": []}}}}
    monkeypatch.setattr(zustand, "laden", lambda: z)
    monkeypatch.setattr(wuensche, "PFAD", tmp_path / "wuensche.json")
    monkeypatch.setattr(web, "_ankuenfte_rechnen", lambda *a: None)
    monkeypatch.setattr(web, "_ankunft_laeuft", False)
    web._LISTE.clear()
    return next(iter(z["plaene"].values()))


# ------------------------------------------------------------ knapper Umstieg
def test_knapp_erst_unter_fuenf_minuten():
    assert web.knapp(rueck(), REGELN, heute(16, 0)) is None                # 17 min
    assert web.knapp(rueck(12), REGELN, heute(16, 0)) is None              # genau 5 min reichen
    k = web.knapp(rueck(13), REGELN, heute(16, 0))
    assert (k["minuten"], k["verpasst"], k["von_gleis"], k["nach_gleis"], k["ort"]) == (4, False, "13", "9", "Frankfurt Hbf")
    assert web.knapp(rueck(13), REGELN, heute(16, 51)) is None             # Anschlusszug ist abgefahren


# ------------------------------------------------------------ Zugliste
def test_liste_reicht_weit_ueber_deinen_zug_hinaus(plan, monkeypatch):
    g = Gleise([zug(15, 38), zug(16, 8, plus=2), zug(17, 38), zug(18, 8), zug(18, 38)])
    monkeypatch.setattr(web, "_gleise", g)
    li = web.zugliste("rueck", heute(15, 16))
    assert [z["plan"] for z in li["zuege"]] == ["15:38", "16:08", "17:38", "18:08"]
    assert [z["deiner"] for z in li["zuege"]] == [False, True, False, False]
    assert li["zuege"][1]["ab_iso"] == heute(16, 10).isoformat()           # mit Verspätung
    assert li["zuege"][1]["heim"] == "17:22" and li["zuege"][0]["heim"] is None


def test_liste_sagt_warum_sie_leer_ist(plan, monkeypatch):
    monkeypatch.setattr(web, "_gleise", Gleise([]))
    assert web.zugliste("rueck", heute(17, 30))["leer"] == "Du bist seit 17:22 da."
    assert web.zugliste("rueck", heute(16, 0))["leer"].startswith("In den nächsten Stunden")
    assert web.zugliste("hin", heute(16, 0))["leer"] == "Heute ist keine Fahrt geplant."
    plan["tag"] = {"frei": True}
    assert web.zugliste("rueck", heute(16, 0))["leer"] == "Heute ist frei."


def test_offene_rueckfahrt_zeigt_zuege_und_plant_den_gewaehlten(plan, monkeypatch):
    plan.update({"rueck": None, "rueck_offen": True})
    g = Gleise([zug(13, 8), zug(15, 38), zug(16, 8)])
    monkeypatch.setattr(web, "_gleise", g)
    li = web.zugliste("rueck", heute(9, 0))
    assert li["offen"] and li["bahnhof"]                                    # Vorlesung bis 15:30: ab 14:35
    assert [z["plan"] for z in li["zuege"]] == ["15:38", "16:08"]
    assert g.anfragen[0][0] == "8001386"
    d = heute(0, 0).date()
    web.zug_nehmen({"datum": d.isoformat(), "richtung": "rueck", "pt": li["zuege"][1]["pt"], "linie": "RB 82"}, heute(9, 0))
    w = wuensche.laden()
    assert wuensche.anpassung(w, d)["rueck_ab"] == "16:08"
    assert wuensche.zug(w, d, "rueck")["aus_offen"] is True


def test_heute_nichts_mehr_erst_spaet_am_abend(plan, monkeypatch):
    plan.update({"rueck": None, "rueck_offen": True})
    monkeypatch.setattr(web, "_gleise", Gleise([]))
    assert web.zugliste("rueck", heute(12, 30))["leer"].startswith("In den nächsten Stunden")
    assert web.zugliste("rueck", heute(22, 0))["leer"].startswith("Heute fährt hier nichts mehr")


def test_bahnhof_stadtmitte_ist_darmstadt_hbf():
    assert tafel.bahnhof_ohne_plan("rueck", "stadtmitte", E) is H["darmstadt_hbf"]
    assert tafel.bahnhof_ohne_plan("rueck", "lichtwiese", E) is H["lichtwiese_bahnhof"]
    assert tafel.bahnhof_ohne_plan("hin", "lichtwiese", E) is H["gelnhausen"]


# ------------------------------------------------------------ Plan B
def test_plan_b_merken_und_vergessen(plan):
    d = heute(0, 0).date()
    plan["alternativen"] = {"rueck": [{"art": "plan_b", "halt_id": FFM.id, "linie": "RB 51", "gleis": "4",
                                       "pt": f"{heute(16, 59):%y%m%d%H%M}", "ab": "16:59", "an": "17:40",
                                       "bis": heute(16, 59).isoformat()}]}
    anfrage = {"datum": d.isoformat(), "richtung": "rueck", "linie": "RB 51", "pt": f"{heute(16, 59):%y%m%d%H%M}"}
    web.plan_b_merken({**anfrage, "merken": True}, heute(16, 20))
    gemerkt = wuensche.plan_b(wuensche.laden(), d, "rueck")
    assert gemerkt == {"halt_id": FFM.id, "linie": "RB 51", "ab_plan": heute(16, 59).isoformat()}
    assert web._alternative_text(plan["alternativen"]["rueck"][0], rueck(), gemerkt)["gemerkt"] is True
    web.plan_b_merken({**anfrage, "merken": False}, heute(16, 20))
    assert wuensche.plan_b(wuensche.laden(), d, "rueck") is None
    with pytest.raises(ValueError):
        web.plan_b_merken({**anfrage, "linie": "RE 99", "merken": True}, heute(16, 20))


def test_dienst_nimmt_den_gemerkten_zug(plan):
    class Planer:
        def ab_zug(self, v, halt_id, linie, ab_plan, jetzt):
            assert (halt_id, linie) == (FFM.id, "RB 51")
            return rueck()

    s = object.__new__(dienst.Dienst)
    s.planer, d = Planer(), heute(0, 0).date()
    assert s._plan_b(rueck(20), d, "rueck", heute(16, 40)) is None          # nichts gemerkt
    wuensche.plan_b_merken(d, "rueck", {"halt_id": FFM.id, "linie": "RB 51", "ab_plan": heute(16, 59).isoformat()})
    assert s._plan_b(rueck(20), d, "rueck", heute(16, 40)).hinweis == "Dein Plan B: RB 51 16:59"
    assert s._plan_b(rueck(20), d, "rueck", heute(17, 0)) is None           # schon abgefahren
    wuensche.plan_b_merken(d, "rueck", {"halt_id": FFM.id, "linie": "RE 50", "ab_plan": heute(16, 50).isoformat()})
    assert s._plan_b(rueck(20), d, "rueck", heute(16, 40)) is None          # ist selbst der verpasste Anschluss


# ------------------------------------------------------------ Semester
def test_wochen_ohne_luecken():
    with statistik._db() as db:
        for tag, zug_min, spaet in (("2026-11-23", 100, 6), ("2026-11-24", 50, 0), ("2026-12-07", 80, 3)):
            db.execute("INSERT INTO fahrten VALUES (?,'hin','x','','','','',?,20,?,1,0,75.0,1)", (tag, zug_min, spaet))
    s = statistik.auswerten(date(2026, 12, 9))
    assert [(w["name"], w["zug"], w["warten"], w["verspaetung"], w["heute"]) for w in s["gesamt"]["wochen"]] == \
        [("23.11.", 150, 40, 6, False), ("30.11.", 0, 0, 0, False), ("7.12.", 80, 20, 3, True)]
    assert (s["gesamt"]["minuten"], s["gesamt"]["warten_min"], s["gesamt"]["anschluesse"]) == (290, 60, "3 von 3")
    assert s["woche"]["minuten"] == 100 and s["woche"]["tage"][0]["verspaetung"] == 3


# ------------------------------------------------------------ Freier Tag
def test_naechster_unitag_nach_der_weihnachtspause():
    u = web.naechster_unitag(date(2026, 12, 19), {})
    assert (u["tage"], u["kurz"], u["tag"], u["beginn"], u["campus"]) == (23, "Mo", "11. Januar", "08:00", "Stadtmitte")
    assert u["titel"]


def test_naechster_unitag_beachtet_eigene_zeiten():
    w = {"anpassungen": {"2026-12-22": {"an": "10:00", "campus": "lichtwiese"}}}
    u = web.naechster_unitag(date(2026, 12, 19), w)
    assert (u["tage"], u["beginn"], u["titel"]) == (3, "10:00", "")


def test_kein_unitag_bekannt(monkeypatch):
    monkeypatch.setattr(web.wuensche, "tag", lambda d, w: type("T", (), {"frei": True, "termine": []})())
    assert web.naechster_unitag(date(2026, 12, 19), {}) is None
