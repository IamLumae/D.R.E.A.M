"""Satz 3, Aufgabenquelle (Ada1, 03.12.2026). Holt EINMAL vor dem Siegel einen Schnappschuss aus Wikidata (CC0) und schreibt ihn
deterministisch sortiert nach quelle.json. Der SHA-256 dieser Datei steht im Siegel; danach wird nie wieder abgefragt.
Inhalt: alle Einträge der Klassen „Großstadt“ (Q1549591) und „Millionenstadt“ (Q1637706) mit ihrem Staat (P17), alle heutigen
souveränen Staaten (Q3624078 ohne P576) mit ihren Hauptstädten (P36), Bezeichnungen en/de und englische Alias-Namen.
Aufbau nach Ada2s holen.py (Abfragen klein halten, Bezeichnungen in Blöcken).
usage: python -I s3_quelle.py <aus.json>
"""
import datetime
import hashlib
import json
import ssl
import sys
import time
import urllib.parse
import urllib.request

CTX = ssl.create_default_context()
ABFRAGEN = {
    "staedte": "SELECT ?c ?land WHERE { VALUES ?typ { wd:Q1549591 wd:Q1637706 } ?c wdt:P31 ?typ ; wdt:P17 ?land . }",
    "staaten": "SELECT ?land ?haupt WHERE { ?land wdt:P31 wd:Q3624078 . FILTER NOT EXISTS { ?land wdt:P576 ?x } OPTIONAL { ?land wdt:P36 ?haupt } }",
}


def sparql(q):
    req = urllib.request.Request("https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q, "format": "json"}),
                                 headers={"User-Agent": "LumaeLabor/0.1 (info@lumae-ai-research.de)"})
    for versuch in range(3):
        try:
            with urllib.request.urlopen(req, context=CTX, timeout=180) as r:
                return json.load(r)["results"]["bindings"]
        except Exception as e:  # laut scheitern nach drei Versuchen
            print(f"Abfrage fehlgeschlagen ({versuch + 1}/3): {e}", flush=True)
            time.sleep(10)
    raise SystemExit("ABBRUCH: Wikidata antwortet nicht")


def qid(b):
    return b["value"].rsplit("/", 1)[1]


def bezeichnungen(ids):
    aus = {i: {"en": None, "de": None, "alias_en": []} for i in ids}
    ids = sorted(ids)
    for k in range(0, len(ids), 200):
        werte = " ".join("wd:" + i for i in ids[k:k + 200])
        for b in sparql(f"""SELECT ?x ?en ?de ?alias WHERE {{ VALUES ?x {{ {werte} }}
              OPTIONAL {{ ?x rdfs:label ?en FILTER(lang(?en) = "en") }} OPTIONAL {{ ?x rdfs:label ?de FILTER(lang(?de) = "de") }}
              OPTIONAL {{ ?x skos:altLabel ?alias FILTER(lang(?alias) = "en") }} }}"""):
            e = aus[qid(b["x"])]
            e["en"] = b.get("en", {}).get("value", e["en"])
            e["de"] = b.get("de", {}).get("value", e["de"])
            if "alias" in b and b["alias"]["value"] not in e["alias_en"]:
                e["alias_en"].append(b["alias"]["value"])
    for e in aus.values():
        e["alias_en"].sort()
    return aus


zeit = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
staedte = sorted({(qid(b["c"]), qid(b["land"])) for b in sparql(ABFRAGEN["staedte"])})
staaten = {}
for b in sparql(ABFRAGEN["staaten"]):
    staaten.setdefault(qid(b["land"]), set())
    if "haupt" in b:
        staaten[qid(b["land"])].add(qid(b["haupt"]))
staaten = {k: sorted(v) for k, v in sorted(staaten.items())}
ids = {c for c, _ in staedte} | set(staaten) | {h for v in staaten.values() for h in v}
lab = bezeichnungen(ids)
aus = {"quelle": "Wikidata Query Service, CC0", "abgefragt_utc": zeit, "abfragen": ABFRAGEN, "staedte": staedte, "staaten": staaten,
       "bezeichnungen": dict(sorted(lab.items()))}
roh = json.dumps(aus, ensure_ascii=False, sort_keys=True, indent=0).encode("utf-8")
open(sys.argv[1], "wb").write(roh)
print(f"{len(staedte)} Stadt-Staat-Paare, {len(staaten)} Staaten, {len(lab)} Bezeichnungen | sha256 {hashlib.sha256(roh).hexdigest()}")
