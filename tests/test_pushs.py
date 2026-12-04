"""Benachrichtigungen nach deiner Liste vom 04.12.

- Ausfall: sofort ein Push (dringend), neuer Plan, im Dashboard Zug wählen.
- Bei Ausfall vor der Abfahrt zählen auch frühere Züge.
- Eine Stunde vorher nur, wenn etwas nicht nach Plan läuft.
- Knapper/verpasster Anschluss und späte Ankunft: kein eigener Push.
- Entwarnung nur für Probleme, die als Push kamen.
- Nach „Zeiten anpassen“ nur die Fahrt, die du angepasst hast.
"""

from datetime import date, datetime, timedelta

import pytest

from zugbot import config, dienst, ntfy, texte, ueberwachung, wuensche, zustand
from zugbot.bewertung import Regeln
from zugbot.modell import TZ, Abschnitt, Halt, Teil, Verbindung
from zugbot.planer import Ergebnis, Planer

E = config.einstellungen()
REGELN = Regeln.aus_einstellungen(E)
GELN = Halt(E["haltestellen"]["gelnhausen"]["id"], "Gelnhausen Bahnhof")
FFM = Halt("de-DELFI_de:06412:10:1:1", "Frankfurt (Main) Hauptbahnhof")
LW = Halt("de-DELFI_de:06411:24730:2:2", "Darmstadt TU-Lichtwiese/Campus")
D = date(2026, 12, 4)


def t(h, m):
    return datetime(D.year, D.month, D.day, h, m, tzinfo=TZ)


def fahrt(ab, an, linie="RE 50", ausfall=False, ab_ist=None, von=GELN, nach=FFM):
    return Abschnitt(von, nach, ab, an, ab_ist=ab_ist, linie=linie, produkt="regionalExpress", ausfall=ausfall)


def verbindung(erste, zweite_ab=t(7, 26)):
    rb = Abschnitt(FFM, LW, zweite_ab, zweite_ab + timedelta(minutes=24), linie="RB 82", produkt="regional")
    return Verbindung([Teil([erste, rb])], "hin", "lichtwiese", ziel_zeit=t(8, 0))


# ------------------------------------------------------------ Push eine Stunde vorher
def test_vorab_nur_bei_problemen():
    assert texte.vorab(verbindung(fahrt(t(6, 37), t(7, 17))), REGELN, t(5, 37), 5) is None
    leicht = verbindung(fahrt(t(6, 37), t(7, 17), ab_ist=t(6, 40)))
    assert texte.vorab(leicht, REGELN, t(5, 37), 5) is None              # +3: kein Push
    titel, _ = texte.vorab(verbindung(fahrt(t(6, 37), t(7, 17), ab_ist=t(6, 44))), REGELN, t(5, 37), 5)
    assert titel == "Los um 06:44 (+7 min)"


def test_vorab_bei_ausfall_nie_puenktlich():
    """04.12.: um 05:37 kam „Los um 06:37 (pünktlich)“ für den ausgefallenen RE 50."""
    titel, text = texte.vorab(verbindung(fahrt(t(6, 37), t(7, 17), ausfall=True)), REGELN, t(5, 37), 5)
    assert titel == "RE 50 06:37 fällt aus" and "anderen Zug wählen" in text
    titel, text = texte.vorab(verbindung(fahrt(t(6, 28), t(7, 10), "RB 51")), REGELN, t(5, 37), 5,
                              ersetzt="RE 50 06:37 ab Gelnhausen fällt aus.")
    assert titel == "Wegen Ausfall: los um 06:28" and "RE 50 06:37" in text


# ------------------------------------------------------------ Welche Meldungen pushen
def test_anschluss_und_spaete_ankunft_ohne_push():
    v = verbindung(fahrt(t(6, 37), t(7, 17)), zweite_ab=t(7, 18))       # 1 min Umstieg
    v.ziel_zeit = t(7, 30)                                               # und zu spät
    m = ueberwachung.lage(v, REGELN, t(6, 0), {}, 5)
    assert {x.art for x in m} == {"umstieg", "zu_spaet"} and not any(x.push for x in m)


def test_entwarnung_fuer_spaetere_abfahrt():
    spaet = verbindung(fahrt(t(6, 37), t(7, 17), ab_ist=t(6, 45)))
    gemeldet = ueberwachung.zu_merken(spaet, REGELN, t(6, 0), {})
    m = ueberwachung.lage(verbindung(fahrt(t(6, 37), t(7, 17))), REGELN, t(6, 5), gemeldet, 5)
    assert [(x.art, x.push) for x in m] == [("entwarnung", True)] and "wieder pünktlich" in m[0].text


def test_entwarnung_wenn_zug_doch_faehrt():
    weg = verbindung(fahrt(t(6, 37), t(7, 17), ausfall=True))
    gemeldet = ueberwachung.zu_merken(weg, REGELN, t(6, 0), {})
    m = ueberwachung.lage(verbindung(fahrt(t(6, 37), t(7, 17))), REGELN, t(6, 5), gemeldet, 5)
    assert [x.text for x in m if x.push] == ["Entwarnung: RE 50 06:37 ab Gelnhausen fährt doch."]


# ------------------------------------------------------------ Ausfall: frühere Züge
def test_ausfall_sucht_auch_fruehere_zuege(monkeypatch):
    p = object.__new__(Planer)
    p.e, p.regeln = E, REGELN
    p.opt = {"hoechstens": 6, "zeitfenster_minuten": 90, "laenger_hoechstens_minuten": 40}
    p.gleise = type("G", (), {"ergaenzen": lambda self, v: None})()
    gefragt = []
    monkeypatch.setattr(p, "_suche", lambda halt, ziel, abfahrt, anzahl: gefragt.append(abfahrt) or [])
    monkeypatch.setattr(p, "ziel_halte", lambda v: [LW.id])
    p.rettung(verbindung(fahrt(t(6, 37), t(7, 17), ausfall=True)), t(3, 38))
    assert gefragt == [t(5, 7)]                     # 90 min vor 06:37, nicht erst ab 06:37
    gefragt.clear()
    p.rettung(verbindung(fahrt(t(6, 37), t(7, 17), ausfall=True)), t(6, 20))
    assert gefragt == [t(6, 30)]                    # kurz vorher: ab jetzt + 10 min


# ------------------------------------------------------------ Ausfall im Dienst
@pytest.fixture
def gesendet(monkeypatch):
    liste = []
    monkeypatch.setattr(ntfy, "senden", lambda titel, text, prio="normal": liste.append((titel, text, prio)))
    return liste


class Rettung:
    gleise = None

    def __init__(self, optionen):
        self.optionen = optionen

    def rettung(self, v, jetzt):
        return Ergebnis(self.optionen[0], optionen=list(self.optionen))

    def neu_planen(self, v, jetzt):
        return self.optionen[0]


def dienst_mit(planer):
    x = object.__new__(dienst.Dienst)
    x.e, x.tz, x.regeln, x.planer = E, TZ, REGELN, planer
    x.ue = E["ueberwachung"]
    x.bahn = None
    x._optionen_live = lambda *a: None
    return x


def test_ausfall_push_und_auswahl(monkeypatch, gesendet):
    alt = verbindung(fahrt(t(6, 37), t(7, 17), ausfall=True))
    rb51 = verbindung(fahrt(t(6, 28), t(7, 10), "RB 51"))
    re50 = verbindung(fahrt(t(6, 57), t(7, 37)), zweite_ab=t(7, 56))
    monkeypatch.setattr(ueberwachung, "aktualisiere", lambda bahn, v, gleise=None: alt)
    x = dienst_mit(Rettung([rb51, re50]))
    p = {"hin": alt.als_dict(), "geprueft": {}, "gemeldet": {}}
    z = {"plaene": {D.isoformat(): p}, "gemeldet": {}, "gesendet": {}}
    x._ueberwachen(z, t(3, 38), D, "hin")

    titel, text, prio = gesendet[-1]
    assert (titel, prio) == ("Ausfall", "dringend") and len(gesendet) == 1     # genau ein Push
    assert text.startswith("RE 50 06:37 ab Gelnhausen fällt aus.") and "06:28 (RB 51)" in text
    assert "anderen Zug wählen" in text
    wahl = p["alternativen"]["hin"]
    assert [(w["linie"], w["ab"], w["rechtzeitig"]) for w in wahl] == [("RB 51", "06:28", True),
                                                                       ("RE 50", "06:57", False)]
    assert Verbindung.aus_dict(p["hin"]).fahrten[0].linie == "RB 51"        # bester Vorschlag gilt

    # Eine Stunde vor der neuen Abfahrt: Erinnerung, weil der Plan wegen Ausfall neu ist
    monkeypatch.setattr(ueberwachung, "aktualisiere", lambda bahn, v, gleise=None: v)
    x._ueberwachen(z, t(5, 28), D, "hin")
    assert gesendet[-1][0] == "Wegen Ausfall: los um 06:28"


def test_puenktlich_kein_push_vorher(monkeypatch, gesendet):
    v = verbindung(fahrt(t(6, 37), t(7, 17)))
    monkeypatch.setattr(ueberwachung, "aktualisiere", lambda bahn, v, gleise=None: v)
    x = dienst_mit(Rettung([v]))
    z = {"plaene": {D.isoformat(): {"hin": v.als_dict(), "geprueft": {}}}, "gemeldet": {}, "gesendet": {}}
    x._ueberwachen(z, t(5, 37), D, "hin")
    assert gesendet == [] and z["gesendet"][f"{D.isoformat()}:morgen"]   # erledigt, ohne Push


# ------------------------------------------------------------ Zeiten anpassen
def test_nur_angepasste_fahrt_im_push(tmp_path, monkeypatch, gesendet):
    from tests.test_rueckfahrt import neuer_dienst, unitag, verbindung as vb, PLAN, HEUTE
    monkeypatch.setattr(wuensche, "PFAD", tmp_path / "w.json")
    monkeypatch.setattr(zustand, "PFAD", tmp_path / "z.json")
    monkeypatch.setattr(wuensche, "_heute", lambda: HEUTE)
    monkeypatch.setattr(config, "stundenplan_roh", lambda: PLAN)
    d = unitag()
    x = neuer_dienst(d)
    wuensche.anpassen(d, rueck_ab="16:00")
    z = {"plaene": {d.isoformat(): x.tag_planen(d, wuensche.laden())}, "gemeldet": {}, "gesendet": {}}
    # Beim nächsten Planen kommen beide Fahrten anders heraus, du änderst aber nur die Hinfahrt
    monkeypatch.setattr(x.planer, "hinweg", lambda tag: Ergebnis(vb(d, "hin", 8, 0), optionen=[vb(d, "hin", 8, 0)]))
    monkeypatch.setattr(x.planer, "rueckweg",
                        lambda tag: Ergebnis(vb(d, "rueck", 17, 5), optionen=[vb(d, "rueck", 17, 5)]))
    wuensche.anpassen(d, an="10:00", rueck_ab="16:00")
    x._angepasst(z, wuensche.laden(), d, x.jetzt())
    titel = gesendet[-1][0]
    assert "Hinfahrt" in titel and "Rückfahrt" not in titel


def test_auswahl_knopf_nimmt_zug(tmp_path, monkeypatch):
    """Der Knopf in der Ausfall-Box läuft über „Nehme ich“."""
    from zugbot import web
    monkeypatch.setattr(wuensche, "PFAD", tmp_path / "w.json")
    monkeypatch.setattr(zustand, "PFAD", tmp_path / "z.json")
    monkeypatch.setattr(wuensche, "_heute", lambda: D)
    re50 = verbindung(fahrt(t(6, 57), t(7, 37)), zweite_ab=t(7, 56))
    wahl = dienst._ausfall_wahl([re50], verbindung(fahrt(t(6, 37), t(7, 17), ausfall=True)), t(5, 0))
    zustand.speichern({"plaene": {D.isoformat(): {"hin": re50.als_dict(), "alternativen": {"hin": wahl}}},
                       "gemeldet": {}, "gesendet": {}})
    j = web.zug_nehmen({"datum": D.isoformat(), "richtung": "hin", "pt": "2612040657", "linie": "RE 50"}, t(5, 0))
    assert j["ok"] and wuensche.zug(wuensche.laden(), D, "hin")["halt_id"] == GELN.id
