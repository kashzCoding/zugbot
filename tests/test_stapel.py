"""Kopfkarte als Kartenstapel: eine Karte je Fahrzeug (web.stapel)."""

from datetime import date, datetime

from zugbot import config, web
from zugbot.bewertung import Regeln
from zugbot.modell import TZ, Abschnitt, Halt, Teil, Verbindung

D = date(2026, 11, 30)
E = config.einstellungen()
REGELN = Regeln.aus_einstellungen(E)
GELN = Halt(E["haltestellen"]["gelnhausen"]["id"], "Gelnhausen Bahnhof")
FFM = Halt("de-DELFI_de:06412:10:1:1", "Frankfurt (Main) Hauptbahnhof")
DA = Halt(E["haltestellen"]["darmstadt_hbf"]["id"], "Darmstadt Hauptbahnhof")
CAMPUS = Halt("de-DELFI_de:06411:24730:2:2", "Darmstadt TU-Lichtwiese/Campus")


def t(h, m):
    return datetime(D.year, D.month, D.day, h, m, tzinfo=TZ)


def fahrt(re_ab_ist=None, re_an_ist=None):
    re = Abschnitt(GELN, FFM, t(6, 37), t(7, 9), ab_ist=re_ab_ist, an_ist=re_an_ist,
                   gleis_ab="2", linie="RE 50", produkt="regionalExpress")
    rb = Abschnitt(FFM, DA, t(7, 20), t(7, 52), gleis_ab="9", linie="RB 82", produkt="regional")
    tram = Abschnitt(DA, CAMPUS, t(7, 59), t(8, 12), linie="Tram 3", produkt="tram")
    return Verbindung([Teil([re, rb, tram])], "hin", "lichtwiese", ziel_zeit=t(8, 20))


def test_karte_je_fahrzeug():
    k = web.stapel(fahrt(), REGELN)
    assert [x["linie"] for x in k] == ["RE 50", "RB 82", "Tram 3"]
    assert k[0]["schritt"] == "Schritt 1 von 3" and k[1]["schritt"] == "11 min Umstieg"
    assert (k[0]["von"], k[0]["ab"], k[0]["nach"], k[0]["an"]) == ("Gelnhausen", "06:37", "Frankfurt Hbf", "07:09")
    assert (k[0]["kachel"], k[0]["kachel_titel"], k[0]["art"]) == ("2", "GLEIS", "zug")
    assert (k[2]["kachel"], k[2]["kachel_titel"], k[2]["art"]) == ("3", "LINIE", "tram")
    assert (k[2]["ab_iso"], k[2]["an_iso"]) == (t(7, 59).isoformat(), t(8, 12).isoformat())
    assert not any(x["plus"] or x["knapp"] for x in k)


def test_verspaetung_und_knapper_umstieg():
    k = web.stapel(fahrt(t(6, 41), t(7, 13)), REGELN)
    assert k[0]["plus"] == "+4" and not k[0]["knapp"]
    # 7 statt 11 min: an der Karte, die man noch erreichen muss
    assert k[1]["schritt"] == "7 min Umstieg" and k[1]["knapp"]


def test_ohne_gleis_keine_kachel():
    v = fahrt()
    v.fahrten[1].gleis_ab = None
    assert web.stapel(v, REGELN)[1]["kachel"] == ""
