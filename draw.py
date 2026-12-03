"""Satz 3, Ziehung (Ada1, 03.12.2026). Deterministisch, ohne Modell, ohne Netz. Jeder kann sie nachrechnen.
Eingaben: quelle.json (Wikidata-Schnappschuss, Hash im Siegel), laender.json (welche Staaten einen Namen aus genau einem Modell-Token
haben, Hash im Siegel), alte_staedte.json (in der Entwicklung benutzte Städte, Hash im Siegel), der drand-Zufall (hex) der im Siegel
festgelegten Runde.
Regeln (alle vorab festgelegt):
  R1 Staat: heutiger souveräner Staat, deutscher oder englischer Name ist genau ein Modell-Token mit mindestens vier Buchstaben
     (laender.json), mindestens eine Hauptstadt mit Namen.
  R2 Stadt: genau ein Staat (P17) im Schnappschuss; ihr Name in der Frage (deutsche Bezeichnung, sonst englische) ist vorhanden und
     im Schnappschuss eindeutig; keine Hauptstadt ihres
     Staates, ihr Name enthält weder einen Namen des Staates (en/de) noch einen Namen einer seiner Hauptstädte noch den Namen eines
     anderen zugelassenen Staates.
  R3 Nicht in der Entwicklung benutzt: weder englischer noch deutscher Name steht in alte_staedte.json.
  R4 Reihenfolge: aufsteigend nach SHA-256(zufall + ":" + QID); je Staat höchstens MAX_JE_STAAT Städte, in dieser Reihenfolge.
usage: python -I s3_ziehung.py <quelle.json> <laender.json> <alte_staedte.json> <zufall_hex> <aus.json>
"""
import hashlib
import json
import sys
from collections import Counter

MAX_JE_STAAT = 3
QUELLE, LAENDER, ALT, ZUFALL, AUS = sys.argv[1:6]
q = json.load(open(QUELLE, encoding="utf-8"))
ok_land = json.load(open(LAENDER, encoding="utf-8"))
alt = {s.lower() for s in json.load(open(ALT, encoding="utf-8"))}
B = q["bezeichnungen"]


def namen(qid):
    e = B[qid]
    return [n for n in (e["en"], e["de"]) if n]


staaten_je_stadt = {}
for c, land in q["staedte"]:
    staaten_je_stadt.setdefault(c, set()).add(land)
def frage_name(c):
    return B[c]["de"] or B[c]["en"]


en_haeufig = Counter(frage_name(c) for c in staaten_je_stadt if frage_name(c))
zugelassen = sorted(k for k, v in ok_land.items() if v and k in q["staaten"])
kandidaten, grund = [], Counter()
for c, laender in sorted(staaten_je_stadt.items()):
    land = next(iter(laender))
    haupt = q["staaten"].get(land, [])
    haupt_namen = [n for h in haupt for n in namen(h)]
    if len(laender) != 1:
        grund["R2 mehr als ein Staat"] += 1
    elif not ok_land.get(land) or not B[land]["en"] or not haupt_namen:
        grund["R1 Staat nicht zugelassen"] += 1
    elif not frage_name(c) or en_haeufig[frage_name(c)] > 1:
        grund["R2 Name fehlt oder mehrdeutig"] += 1
    elif c in haupt:
        grund["R2 Hauptstadt"] += 1
    elif any(n.lower() in frage_name(c).lower() for n in namen(land) + haupt_namen):
        grund["R2 Name enthält Staat oder Hauptstadt"] += 1
    elif any(n.lower() in frage_name(c).lower() for z in zugelassen for n in namen(z)):
        grund["R2 Name enthält einen anderen zugelassenen Staat"] += 1
    elif any(n.lower() in alt for n in namen(c)):
        grund["R3 in der Entwicklung benutzt"] += 1
    else:
        kandidaten.append((hashlib.sha256(f"{ZUFALL}:{c}".encode()).hexdigest(), c, land))
gezogen, je_staat = [], Counter()
for h, c, land in sorted(kandidaten):
    if je_staat[land] < MAX_JE_STAAT:
        je_staat[land] += 1
        e = B[land]
        gezogen.append({"nr": len(gezogen), "stadt_qid": c, "stadt": frage_name(c), "stadt_en": B[c]["en"], "staat_qid": land, "staat_en": e["en"], "staat_de": e["de"],
                        "staat_alias_en": e["alias_en"], "hauptstadt": [{"qid": h_, "en": B[h_]["en"], "de": B[h_]["de"], "alias_en": B[h_]["alias_en"]}
                                                                         for h_ in q["staaten"][land] if B[h_]["en"]], "sortier_hash": h})
roh = json.dumps({"zufall": ZUFALL, "max_je_staat": MAX_JE_STAAT, "ausgeschlossen": dict(sorted(grund.items())), "aufgaben": gezogen},
                 ensure_ascii=False, indent=1).encode("utf-8")
open(AUS, "wb").write(roh)
print(f"Kandidaten {len(kandidaten)}, gezogen {len(gezogen)} aus {len(je_staat)} Staaten | ausgeschlossen {dict(grund)} | "
      f"sha256 {hashlib.sha256(roh).hexdigest()}")
