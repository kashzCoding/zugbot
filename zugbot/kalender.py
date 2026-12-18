"""Kalender-Abo: die geplanten Fahrten als iCalendar (RFC 5545).

Das Handy abonniert /kalender/<KALENDER_SCHLUESSEL>.ics (web.py) und holt sich
Änderungen selbst. Jede Fahrt hat eine feste Kennung aus Datum und Richtung:
Nimmst du einen anderen Zug, ändert sich derselbe Termin, es kommt keiner dazu.

Bewusst nur Planzeiten: Wann das Handy nachlädt, bestimmt es selbst. Eine
Verspätung von vor einer Stunde wäre schlimmer als keine, dafür gibt es die Pushs.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from . import texte
from .modell import Abschnitt, Verbindung

NACHLADEN = "PT15M"     # Wunsch ans Handy; iOS richtet sich nach seiner eigenen Einstellung


def _text(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _zeile(s: str) -> str:
    """Höchstens 75 Bytes je Zeile, der Rest beginnt mit einem Leerzeichen (RFC 5545, 3.1)."""
    teile, jetzt, frei = [], "", 75
    for zeichen in s:
        n = len(zeichen.encode())
        if n > frei:
            teile.append(jetzt)
            jetzt, frei = " ", 74
        jetzt += zeichen
        frei -= n
    return "\r\n".join(teile + [jetzt])


def _utc(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _abschnitt(a: Abschnitt) -> str:
    return (f"{a.ab_plan:%H:%M} {a.linie} ab {texte.kurzname(a.von.name)}{texte.gleis(a)}, "
            f"an {texte.kurzname(a.nach.name)} {a.an_plan:%H:%M}" + (" (fällt aus)" if a.ausfall else ""))


def _termin(d: str, richtung: str, v: Verbindung, stempel: str) -> list[str]:
    f = v.fahrten
    # Der Zug ist wichtiger als die Tram davor
    zug = next((a for a in f if a.produkt not in ("tram", "bus")), f[0])
    ausfall = "Ausfall: " if any(a.ausfall for a in f) else ""
    notiz = "\n".join([_abschnitt(a) for a in f] + ["", "Planzeiten. Verspätungen kommen als Push."])
    return ["BEGIN:VEVENT",
            f"UID:{d}-{richtung}@zugbot",
            f"DTSTAMP:{stempel}",
            f"DTSTART:{_utc(v.ab_plan)}",
            f"DTEND:{_utc(v.an_plan)}",
            f"SUMMARY:{_text(f'{ausfall}{zug.linie} {zug.ab_plan:%H:%M} → {texte.ziel_name(v)}')}",
            f"LOCATION:{_text(texte.kurzname(f[0].von.name))}",
            f"DESCRIPTION:{_text(notiz)}",
            "END:VEVENT"]


def ics(z: dict, jetzt: Optional[datetime] = None) -> bytes:
    """Alle gespeicherten Pläne (heute, morgen und die letzten Tage) als Kalender."""
    stempel = _utc(jetzt or datetime.now(timezone.utc))
    zeilen = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//zugbot//DE", "CALSCALE:GREGORIAN",
              "METHOD:PUBLISH", "X-WR-CALNAME:Zug-Bot",
              f"REFRESH-INTERVAL;VALUE=DURATION:{NACHLADEN}", f"X-PUBLISHED-TTL:{NACHLADEN}"]
    for d, p in sorted(z.get("plaene", {}).items()):
        for r in ("hin", "rueck"):
            v = Verbindung.aus_dict(p[r]) if p.get(r) else None
            if v and v.fahrten:
                zeilen += _termin(d, r, v, stempel)
    return ("\r\n".join(_zeile(s) for s in zeilen + ["END:VCALENDAR"]) + "\r\n").encode()
