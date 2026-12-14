"""Takt der letzten Meile: welche Trams/Busse passen zu welcher Verbindung."""

from datetime import datetime, timedelta

from zugbot import config, takt
from zugbot.bewertung import Regeln
from zugbot.modell import TZ, Abschnitt, Halt, Teil, Verbindung

REGELN = Regeln.aus_einstellungen(config.einstellungen())
DA = Halt(config.einstellungen()["haltestellen"]["darmstadt_hbf"]["id"], "Darmstadt Hauptbahnhof")
FFM = Halt("ffm", "Frankfurt (Main) Hauptbahnhof")
CAMPUS = Halt("c", "Darmstadt TU-Lichtwiese/Campus")


def t(h, m):
    return datetime(2026, 11, 5, h, m, tzinfo=TZ)


def fahrten(linie, erste, abstand, anzahl, dauer=18, nach="Campus"):
    return [{"ab": (erste + timedelta(minutes=i * abstand)).isoformat(),
             "an": (erste + timedelta(minutes=i * abstand + dauer)).isoformat(),
             "linie": linie, "nach": nach} for i in range(anzahl)]


def hinweg(zug_an, tram_ab=None, an_ist=None):
    zug = Abschnitt(FFM, DA, t(7, 0), zug_an, an_ist=an_ist, linie="RB 68", produkt="regional")
    abschnitte = [zug]
    if tram_ab:
        abschnitte.append(Abschnitt(DA, CAMPUS, tram_ab, tram_ab + timedelta(minutes=18),
                                    linie="Tram 2", produkt="tram"))
    return Verbindung([Teil(abschnitte)], "hin", "lichtwiese", ziel_zeit=t(7, 55))


def test_takt_text():
    assert takt.takt_text([t(7, 0), t(7, 10), t(7, 20), t(7, 30)]) == "etwa alle 10 min"
    assert takt.takt_text([t(7, 0), t(7, 5), t(7, 15), t(7, 20), t(7, 30)]) == "etwa alle 5–10 min"
    assert takt.takt_text([t(7, 0)]) == ""


def test_hinweg_nur_nach_umstieg_und_rechtzeitig():
    stadt = {"fahrten": fahrten("Tram 2", t(7, 20), 5, 6)}   # 7:20 ... 7:45, je 18 min
    i = takt.info(stadt, hinweg(zug_an=t(7, 22), tram_ab=t(7, 30)), REGELN)
    # ab Zugankunft 7:22, spätestens an 7:55; 7:25 ist knapp (unter 7 min Umstieg)
    assert [f["ab"] for f in i["fahrten"]] == ["07:25", "07:30", "07:35"]
    assert [f["knapp"] for f in i["fahrten"]] == [True, False, False]
    assert i["fahrten"][1]["deine"] and not i["fahrten"][2]["deine"]
    assert i["halt"] == 1          # im Zeitstrahl am Darmstadt Hbf, nach der Zugankunft
    assert i["text"] == "Tram 2 etwa alle 5 min"


def test_hinweg_verspaetung_zaehlt():
    stadt = {"fahrten": fahrten("Tram 2", t(7, 20), 5, 6)}
    i = takt.info(stadt, hinweg(zug_an=t(7, 22), an_ist=t(7, 27)), REGELN)
    assert [f["ab"] for f in i["fahrten"]] == ["07:30", "07:35"]
    assert i["fahrten"][0]["knapp"] and not i["fahrten"][1]["knapp"]


def test_mehrere_linien_zusammen():
    stadt = {"fahrten": sorted(fahrten("Tram 2", t(7, 30), 10, 3, dauer=8) + fahrten("Bus K", t(7, 35), 10, 3, dauer=8),
                               key=lambda f: f["ab"])}
    i = takt.info(stadt, hinweg(zug_an=t(7, 20)), REGELN)
    assert i["linien"] == "Tram 2, Bus K"
    assert i["takt"] == "zusammen etwa alle 5 min"


def test_rueckweg_bis_zugabfahrt_minus_umstieg():
    zug = Abschnitt(DA, FFM, t(16, 30), t(16, 47), linie="RB 68", produkt="regional")
    v = Verbindung([Teil([zug])], "rueck", "stadtmitte")
    stadt = {"ab": t(16, 10).isoformat(), "fahrten": fahrten("Bus H", t(16, 5), 5, 6, dauer=8)}
    i = takt.info(stadt, v, REGELN)
    # ab frühestens 16:10, an spätestens 16:30 (Zug), ab 16:24 knapp -> 16:20 (an 16:28) knapp
    assert [f["ab"] for f in i["fahrten"]] == ["16:10", "16:15", "16:20"]
    assert [f["knapp"] for f in i["fahrten"]] == [False, False, True]
    assert i["titel"] == "Zum Darmstadt Hbf"
    assert i["halt"] == 0          # ohne Tram in der Verbindung: am ersten Halt


def test_ohne_darmstadt_hbf_nichts():
    direkt = Abschnitt(FFM, CAMPUS, t(7, 26), t(7, 50), linie="RB 82", produkt="regional")
    v = Verbindung([Teil([direkt])], "hin", "lichtwiese", ziel_zeit=t(7, 55))
    assert takt.info({"fahrten": fahrten("Tram 2", t(7, 20), 5, 6)}, v, REGELN) is None


def test_eigene_fahrt_immer_sichtbar():
    stadt = {"fahrten": fahrten("Bus H", t(7, 30), 2, 10, dauer=8)}   # 7:30 ... 7:48
    i = takt.info(stadt, hinweg(zug_an=t(7, 20), tram_ab=None), REGELN)
    assert len(i["fahrten"]) == takt.ANZEIGEN_HOECHSTENS and i["fahrten"][0]["ab"] == "07:30"
    v = hinweg(zug_an=t(7, 20))
    v.teile[0].abschnitte.append(Abschnitt(DA, CAMPUS, t(7, 46), t(7, 54), linie="Bus H", produkt="bus"))
    i = takt.info(stadt, v, REGELN)
    assert len(i["fahrten"]) == takt.ANZEIGEN_HOECHSTENS
    assert i["fahrten"][-1] == {**i["fahrten"][-1], "ab": "07:46", "deine": True}


def test_anderer_erster_zug_dann_weiter_wie_geplant():
    """Dein Fall: verspäteter RE kommt vor der geplanten RB in Frankfurt an."""
    from zugbot.planer import mit_anschluss
    gel = Halt(config.einstellungen()["haltestellen"]["gelnhausen"]["id"], "Gelnhausen Bahnhof")
    jetzt = t(6, 0)
    rb = Abschnitt(gel, FFM, t(6, 37), t(7, 17), linie="RB 51", produkt="regional")
    weiter = Abschnitt(FFM, CAMPUS, t(7, 26), t(7, 50), linie="RB 82", produkt="regional")
    plan = Verbindung([Teil([rb, weiter])], "hin", "lichtwiese", ziel_zeit=t(7, 55))
    re_ok = Verbindung([Teil([Abschnitt(gel, FFM, t(6, 20), t(7, 0), ab_ist=t(6, 32), an_ist=t(7, 12),
                                        linie="RE 50", produkt="regionalExpress")])], "hin", "lichtwiese")
    re_zu_spaet = Verbindung([Teil([Abschnitt(gel, FFM, t(6, 25), t(7, 5), ab_ist=t(6, 45), an_ist=t(7, 25),
                                              linie="RE 55", produkt="regionalExpress")])], "hin", "lichtwiese")
    erg = mit_anschluss([re_ok, re_zu_spaet, plan], plan, REGELN, jetzt)
    assert [v.schluessel() for v in erg] == ["RE 50@0620|RB 82@0726"]
    assert "weiter wie geplant" in erg[0].hinweis


def test_hinweg_zu_spaet_zeigt_naechste():
    """Heute früh: Zug kommt so spät, dass keine Tram mehr rechtzeitig ist."""
    stadt = {"fahrten": [dict(f, von_id="tramsteig") for f in fahrten("Tram 2", t(7, 20), 5, 12)]}
    i = takt.info(stadt, hinweg(zug_an=t(7, 22), an_ist=t(7, 45)), REGELN)
    assert [f["ab"] for f in i["fahrten"]][:2] == ["07:45", "07:50"]
    assert all(f["zu_spaet"] for f in i["fahrten"])
    assert i["fahrten"][0]["halt_id"] == "tramsteig" and i["fahrten"][0]["pt"] == "2611050745"


def test_nachgeladen_zeigt_alle_ab_ankunft():
    live = fahrten("Tram 2", t(7, 20), 5, 20)
    i = takt.info(None, hinweg(zug_an=t(7, 22)), REGELN, live=live)
    assert i["live"] and len(i["fahrten"]) == takt.LIVE_HOECHSTENS and i["fahrten"][0]["ab"] == "07:25"
    zug = Abschnitt(DA, FFM, t(16, 30), t(16, 47), linie="RB 68", produkt="regional")
    v = Verbindung([Teil([zug])], "rueck", "stadtmitte")
    i = takt.info(None, v, REGELN, live=fahrten("Bus H", t(16, 15), 5, 4, dauer=8))
    assert [f["zu_spaet"] for f in i["fahrten"]] == [False, False, True, True]


def test_live_liste_zeigt_deine_tram_und_nichts_abgefahrenes():
    """14.12., 17:28: Liste begann mit Abgefahrenem, die eigene Tram 17:49 fehlte."""
    def f(linie, ab, plus=0):
        ist = ab + timedelta(minutes=plus)
        return {"linie": linie, "ab": ab.isoformat(), "an": (ab + timedelta(minutes=7)).isoformat(),
                "ab_ist": ist.isoformat(), "an_ist": (ist + timedelta(minutes=7)).isoformat(),
                "von": "Darmstadt Schloss"}
    tram = Abschnitt(Halt("c", "Campus"), DA, t(17, 49), t(17, 56), linie="Tram 1", produkt="tram")
    zug = Abschnitt(DA, FFM, t(18, 7), t(19, 34), linie="RE 60", produkt="regionalExpress")
    v = Verbindung([Teil([tram, zug])], "rueck", "stadtmitte")
    live = [f("Tram 3", t(17, 21)), f("Bus 671", t(17, 15), 15)] + [f("Bus H", t(17, m)) for m in range(30, 49)]
    for liste in (live + [f("Tram 1", t(17, 49))], live):       # frisch, und älter als der Plan
        i = takt.info({"fahrten": [f("Tram 1", t(17, 49))]}, v, REGELN, live=liste, jetzt=t(17, 28))
        assert "Tram 3" not in [x["linie"] for x in i["fahrten"]]
        assert len(i["fahrten"]) == 10 and i["fahrten"][-1]["deine"]
        assert (i["fahrten"][0]["ab"], i["fahrten"][0]["plus"], i["fahrten"][0]["an"]) == ("17:15", 15, "17:37")
        assert i["fahrten"][0]["von"] == "Schloss"


def test_geisterbus():
    from zugbot.planer import _geist
    def bus(ist):
        return Abschnitt(Halt("c", "Campus"), DA, t(15, 28), t(15, 37), ab_ist=ist, linie="Bus RH", produkt="bus")
    assert _geist(bus(t(17, 44))) and not _geist(bus(t(15, 40)))
