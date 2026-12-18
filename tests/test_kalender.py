"""Kalender-Abo: ein Termin je Fahrt, feste Kennung, eigener Schlüssel."""

import threading
import urllib.error
import urllib.request
from datetime import datetime
from http.server import ThreadingHTTPServer

import pytest

from zugbot import kalender, web, zustand
from zugbot.modell import TZ, Abschnitt, Halt, Teil, Verbindung

DA, GELN = Halt("d", "Darmstadt Hauptbahnhof"), Halt("g", "Gelnhausen Bahnhof")


def t(h, m):
    return datetime(2026, 12, 14, h, m, tzinfo=TZ)


def plan(linie="RE 60", ab=t(18, 7), ausfall=False):
    tram = Abschnitt(Halt("w", "Darmstadt Willy-Brandt-Platz"), DA, t(17, 49), t(17, 56), linie="Tram 1", produkt="tram")
    zug = Abschnitt(DA, GELN, ab, t(19, 34), ab_ist=t(18, 20), linie=linie, produkt="regionalExpress",
                    gleis_ab="5", ausfall=ausfall)
    v = Verbindung([Teil([tram, zug])], "rueck", "stadtmitte")
    return {"plaene": {"2026-12-14": {"hin": None, "rueck": v.als_dict()}}}


def felder(z):
    roh = kalender.ics(z, t(12, 0)).decode()
    assert all(len(x.encode()) <= 75 for x in roh.split("\r\n")) and "\n" not in roh.replace("\r\n", "")
    return dict(x.split(":", 1) for x in roh.replace("\r\n ", "").split("\r\n") if ":" in x)


def test_termin():
    f = felder(plan())
    assert f["SUMMARY"] == "RE 60 18:07 → Gelnhausen"
    assert (f["DTSTART"], f["DTEND"]) == ("20261214T164900Z", "20261214T183400Z")
    assert f["LOCATION"] == "Darmstadt Willy-Brandt-Platz"
    assert "18:07 RE 60 ab Darmstadt Hbf Gl. 5\\, an Gelnhausen 19:34\\n" in f["DESCRIPTION"]


def test_anderer_zug_gleicher_termin():
    a, b = felder(plan()), felder(plan("S6", t(18, 5)))
    assert a["UID"] == b["UID"] and a["SUMMARY"] != b["SUMMARY"]


def test_ausfall_und_leer():
    assert felder(plan(ausfall=True))["SUMMARY"].startswith("Ausfall: ")
    assert "UID" not in felder({}) and "UID" not in felder({"plaene": {"2026-12-14": {"hin": None, "rueck": None}}})


@pytest.fixture
def adresse(tmp_path, monkeypatch):
    monkeypatch.setattr(zustand, "PFAD", tmp_path / "zustand.json")
    zustand.speichern(plan())
    monkeypatch.setattr(web.Handler, "schluessel", "dash")
    monkeypatch.setattr(web.Handler, "kalender_schluessel", "kal")
    server = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def status(url):
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, r.headers["Content-Type"]
    except urllib.error.HTTPError as e:
        return e.code, ""


def test_eigener_schluessel(adresse, monkeypatch):
    assert status(adresse + "/kalender/kal.ics") == (200, "text/calendar; charset=utf-8")
    for falsch in ("/kalender/dash.ics", "/kalender/.ics", "/kalender/", "/kal/", "/kal/api/status"):
        assert status(adresse + falsch)[0] == 404
    monkeypatch.setattr(web.Handler, "kalender_schluessel", "")
    assert status(adresse + "/kalender/.ics")[0] == 404
