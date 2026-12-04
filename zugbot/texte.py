"""Kurze deutsche Texte für ntfy und Terminal."""

from __future__ import annotations

from typing import Optional

from . import bewertung
from .bewertung import Regeln
from .modell import Abschnitt, Verbindung
from .stundenplan import WOCHENTAGE_LANG, Tag


def kurzname(name: str) -> str:
    """'Frankfurt (Main) Hauptbahnhof' -> 'Frankfurt Hbf', 'Gelnhausen Bahnhof' -> 'Gelnhausen'."""
    n = name.replace(" (Main)", "").replace("Hauptbahnhof", "Hbf").replace("Südbahnhof", "Süd")
    n = n.replace("Darmstadt TU-Lichtwiese", "TU-Lichtwiese")
    return n[:-len(" Bahnhof")] if n.endswith(" Bahnhof") else n


def gleis(a: Abschnitt, an: bool = False) -> str:
    g = a.gleis_an if an else a.gleis_ab
    if not g:
        return ""
    return f" {'Steig' if a.ist_steig else 'Gl.'} {g}"


def dauer(minuten: int) -> str:
    h, m = divmod(minuten, 60)
    return f"{h} h {m} min" if h else f"{m} min"


def ziel_name(v: Verbindung) -> str:
    """Wohin die Fahrt geht: 'Gelnhausen', 'Lichtwiese', 'Eberstadt'."""
    from .wuensche import ort_name
    return ort_name(v.ziel_ort, v.campus)


def ankunft_text(v: Verbindung) -> str:
    """'zu Hause' auf dem Standard-Rückweg, sonst 'an Eberstadt'."""
    return "zu Hause" if v.ziel_ort == "gelnhausen" else f"an {ziel_name(v)}"


def campus_name(campus: str) -> str:
    return {"lichtwiese": "Lichtwiese", "stadtmitte": "Stadtmitte"}.get(campus, campus)


def abschnitt_zeile(a: Abschnitt) -> str:
    vs = f" (+{a.verspaetung_ab})" if a.verspaetung_ab > 0 else ""
    return f"{a.ab:%H:%M}{vs} {a.linie} {kurzname(a.von.name)}{gleis(a)} → {kurzname(a.nach.name)} an {a.an:%H:%M}"


def kurzfassung(v: Verbindung, regeln: Regeln) -> str:
    """Mehrzeilig: Abfahrt mit Gleis, Umstiege, Ankunft."""
    f = v.fahrten
    zeilen = [f"Ab {kurzname(f[0].von.name)} {f[0].ab:%H:%M}{gleis(f[0])} ({f[0].linie})"]
    for u, nxt in zip(bewertung.umstiege(v, regeln), f[1:]):
        zeilen.append(f"Umstieg {kurzname(u.ort)} {u.minuten} min → {nxt.linie} {nxt.ab:%H:%M}{gleis(nxt)}")
    zeilen.append(f"An {kurzname(f[-1].nach.name)} {f[-1].an:%H:%M} ({dauer(v.dauer_min)})")
    return "\n".join(zeilen)


def abendplan(tag: Tag, hin: Optional[Verbindung], rueck: Optional[Verbindung], regeln: Regeln,
              wann: str = "Morgen", takt: str = "", rueck_offen: bool = False) -> tuple[str, str]:
    wt = WOCHENTAGE_LANG[tag.datum.weekday()]
    if tag.frei:
        return f"{wann} frei ({wt})", tag.grund.capitalize() if tag.grund else "Keine Termine."
    titel = f"{wann} {wt}: " + (ziel_name(hin) if hin else campus_name(tag.campus))
    teile = []
    if hin:
        teile.append(kurzfassung(hin, regeln))
    else:
        teile.append("Keine passende Hinfahrt gefunden, bitte selbst schauen.")
    if takt:
        teile.append(takt)
    t = tag.erster
    if tag.ziel_beginn:
        teile.append(f"Eigene Zeit: da sein um {tag.ziel_beginn:%H:%M}")
    if tag.los_ab:
        teile.append(f"Eigene Zeit: los ab {tag.los_ab:%H:%M}")
    if t.titel != "Eigene Zeit":
        teile.append(f"Erster Termin {t.von:%H:%M} {t.titel}, {t.raum}")
    if rueck:
        teile.append(f"Rückfahrt {rueck.ab:%H:%M} ab {kurzname(rueck.fahrten[0].von.name)}, {ankunft_text(rueck)} {rueck.an:%H:%M}"
                     + (" (eigene Zeit)" if tag.rueck_ab or tag.heim_bis else ""))
    elif rueck_offen:
        teile.append("Rückfahrt: noch keine Zeit eingetragen, im Dashboard eintragen.")
    elif tag.heim_bis:
        teile.append(f"Keine Rückfahrt gefunden, mit der du bis {tag.heim_bis:%H:%M} am Ziel bist.")
    teile += tag.warnungen
    return titel, "\n".join(teile)


def vorab(hin: Verbindung, regeln: Regeln, jetzt, schwelle: int, ersetzt: str = "",
          auswahl: bool = False) -> Optional[tuple[str, str]]:
    """Push eine Stunde vor Abfahrt, nur wenn etwas nicht nach Plan läuft:
    Ausfall (auch schon ersetzt), Abfahrt ab `schwelle` min später, Umstieg reicht nicht.
    Läuft alles, None: dann kommt kein Push."""
    f = hin.fahrten
    weg = next((a for a in f if a.ausfall and a.an >= jetzt), None)
    knapp = [u for u in bewertung.umstiege(hin, regeln)
             if not u.reicht and f[u.nach_index + 1].ab >= jetzt]
    plus = f[0].verspaetung_ab
    if weg:
        titel = f"{weg.linie} {weg.ab_plan:%H:%M} fällt aus"
    elif ersetzt:
        titel = f"Wegen Ausfall: los um {f[0].ab:%H:%M}"
    elif plus >= schwelle:
        titel = f"Los um {f[0].ab:%H:%M} (+{plus} min)"
    elif knapp:
        titel = f"Los um {f[0].ab:%H:%M}, Umstieg {kurzname(knapp[0].ort)} knapp"
    else:
        return None
    text = kurzfassung(hin, regeln)
    if ersetzt and not weg:
        text = f"{ersetzt}\n\n{text}"
    if auswahl or weg:
        text += "\n\nIm Dashboard kannst du einen anderen Zug wählen."
    return titel, text


def terminal(v: Optional[Verbindung], regeln: Regeln) -> str:
    if v is None:
        return "  (keine passende Verbindung)"
    zeilen = []
    fahrten = v.fahrten
    us = bewertung.umstiege(v, regeln)
    for i, a in enumerate(fahrten):
        # Fußweg direkt vor diesem Fahrzeug anzeigen (z. B. vom Tram- zum Bahnsteig)
        alle = v.abschnitte
        idx = alle.index(a)
        if idx > 0 and alle[idx - 1].fussweg and i == 0:
            w = alle[idx - 1]
            zeilen.append(f"         Fußweg {kurzname(w.von.name)} → {kurzname(w.nach.name)} "
                          f"({w.fahrzeit_min} min)")
        g = gleis(a).strip()
        zeilen.append(f"  {a.ab:%H:%M}  {a.linie:<9} {kurzname(a.von.name)}{(' ' + g) if g else ''} → {kurzname(a.nach.name)}"
                      f"  an {a.an:%H:%M}{gleis(a, an=True)}  ({a.fahrzeit_min} min)")
        if i < len(us):
            zeilen.append(f"         Umstieg {us[i].minuten} min (mind. {us[i].minimum})")
    zeilen.append(f"  Gesamt {dauer(v.dauer_min)}, {v.umstiege} Umstieg(e)")
    return "\n".join(zeilen)


def optionen_und_takt(erg, stadt: Optional[dict]) -> str:
    """Terminal: weitere Optionen und passende Trams/Busse (für zugbot plan)."""
    zeilen = []
    weitere = [o for o in erg.optionen if o is not erg.verbindung]
    if weitere:
        zeilen.append("  Weitere Optionen:")
        for o in sorted(weitere, key=lambda x: x.ab_plan):
            zeilen.append(f"    {o.ab:%H:%M} → {o.an:%H:%M}  {' > '.join(a.linie for a in o.fahrten)}"
                          f"  ({dauer(o.dauer_min)})")
    if stadt:
        zeiten = " ".join(f"{f['ab']}{'*' if f['deine'] else ''}" for f in stadt["fahrten"])
        zeilen.append(f"  {stadt['titel']}: {stadt['text']}")
        zeilen.append(f"    passend: {zeiten}   (* = in der Verbindung oben)")
    return "\n".join(zeilen)
