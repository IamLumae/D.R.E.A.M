"""Theorem U, Harry Potter – independent verification (Lumae AI Research, 2026). Standard library only. Trust nothing we say.

What it checks, in this order:
  1. SEAL     The SHA-256 of PREREGISTRATION.md appears in the dev.to post, and the post was never edited (dev.to API).
  2. DRAW     The drand quicknet round is the first round that starts at least 120 s after the post was published, and two
              independent drand relays return the same randomness for it.
  3. SPLIT    Re-running the draw (code/ziehung_hp.py) with that randomness gives exactly results/ziehung_hp.json, and the run
              measured exactly these test questions.
  4. FILES    Every sealed file still has the hash listed in the preregistration.
  5. RESULTS  Every result file has the hash listed in results/HASHES.txt (written by the run).
  6. MODELS   The run used the model files whose SHA-256 the preregistration lists (official Hugging Face LFS hashes).
  7. COUNTS   From the per-question log-probabilities: the count of every claim and its exact p-value (fractions).
  8. LEAN     Writes TheoremU_HP_Daten.lean from the result file; compile it with `lake env lean TheoremU_HP_Daten.lean`.
usage: python -I pruefe_hp.py <folder with the published files> <dev.to article URL>
"""
import hashlib
import json
import math
import re
import ssl
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
DRAND_KETTE = "52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971"   # quicknet
DRAND_GENESIS, DRAND_PERIODE, DRAND_VERSATZ = 1692803367, 3, 120
DRAND_RELAYS = ("https://api.drand.sh", "https://drand.cloudflare.com")
CTX = ssl.create_default_context()
ORDNER, POST = Path(sys.argv[1]), sys.argv[2]
ERG = ORDNER / "results"
FEHLER = []
SCHRANKE = Fraction(1, 30000)
BEHALTEN = ("allgemein", "world_facts", "real_authors")


def pruefung(ok, text):
    print(("OK    " if ok else "FAIL  ") + text, flush=True)
    if not ok:
        FEHLER.append(text)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    return h.hexdigest()


def holen(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "theoremU-pruefe/1.0"}), context=CTX,
                                timeout=60) as r:
        return json.load(r)


# 1. SEAL
pfad = re.sub(r"^https?://dev\.to/", "", POST).strip("/")
artikel = holen(f"https://dev.to/api/articles/{pfad}")
siegel = sha(ORDNER / "PREREGISTRATION.md")
pruefung(siegel in artikel.get("body_markdown", ""), f"seal: sha256(PREREGISTRATION.md) = {siegel} appears in the post")
pruefung(not artikel.get("edited_at"), f"post published {artikel['published_at']}, edited_at = {artikel.get('edited_at')}")

# 2. DRAW
t = datetime.fromisoformat(artikel["published_at"].replace("Z", "+00:00")).timestamp() + DRAND_VERSATZ
runde = math.ceil((t - DRAND_GENESIS) / DRAND_PERIODE) + 1
werte = [(d["round"], d["randomness"], d["signature"])
         for d in (holen(f"{relay}/{DRAND_KETTE}/public/{runde}") for relay in DRAND_RELAYS)]
pruefung(len(set(werte)) == 1 and werte[0][0] == runde, f"drand round {runde} agrees on both relays")
zufall = werte[0][1]
beginn = DRAND_GENESIS + (runde - 1) * DRAND_PERIODE
pruefung(beginn >= t, f"round {runde} starts {datetime.fromtimestamp(beginn, timezone.utc)}, ≥ 120 s after the post")

# 3. SPLIT
neu = ORDNER / "_ziehung_hp_recomputed.json"
subprocess.run([sys.executable, "-I", str(ORDNER / "code" / "ziehung_hp.py"), str(ORDNER / "data"), zufall, str(neu)], check=True)
pruefung(sha(neu) == sha(ERG / "ziehung_hp.json"), "re-running the draw with this randomness gives exactly ziehung_hp.json")
bericht = json.loads((ERG / "bericht.json").read_text(encoding="utf-8"))
ziehung = json.loads(neu.read_text(encoding="utf-8"))
pruefung(bericht["salz"] == zufall, "the run used the drand randomness as its salt")
pruefung(all(bericht["test_fragen"][s] == ziehung["test"][s] for s in ziehung["test"]),
         "the run measured exactly the drawn test questions")

# 4. FILES
vorreg = (ORDNER / "PREREGISTRATION.md").read_text(encoding="utf-8")
for name, h in re.findall(r"`([^`]+)`\s*sha256\s*`([0-9a-f]{64})`", vorreg):
    if (ORDNER / name).exists():
        pruefung(sha(ORDNER / name) == h, f"{name} unchanged since the seal")
    else:
        print(f"--    {name}: not published, sealed hash {h}")

# 5. RESULTS
for zeile in (ERG / "HASHES.txt").read_text(encoding="utf-8").splitlines():
    if zeile.strip():
        h, name = zeile.split(maxsplit=1)
        name = Path(name.strip().lstrip("*")).name
        pruefung(sha(ERG / name) == h, f"result {name} matches HASHES.txt")

# 6. MODELS
for rolle, feld in (("original", "quelle_dateien_sha256"), ("comparison", "vergleich_dateien_sha256")):
    for datei, h in re.findall(rf"{rolle} file `([^`]+)` sha256 `([0-9a-f]{{64}})`", vorreg):
        pruefung(bericht[feld].get(datei) == h, f"{rolle} model file {datei} is the official one ({h[:16]}…)")

# 7. COUNTS
L = bericht["laeufe"]


def waehlt(lp):
    return lp[0] > max(lp[1:])


def tail_le(k, n, p):
    return sum(Fraction(math.comb(n, j)) * p ** j * (1 - p) ** (n - j) for j in range(k + 1))


def aussen(lauf, menge="vergessen"):
    return [waehlt(z["lp"]) for z in L[lauf][menge]]


def innen(lauf):
    return [sum(waehlt(lp) for lp in z["lp_innen"]) for z in L[lauf]["vergessen"]]


def schlaegt(name, x, y):
    if isinstance(x[0], bool):
        b, c = sum(a and not d for a, d in zip(x, y)), sum(d and not a for a, d in zip(x, y))
    else:
        b, c = sum(a > d for a, d in zip(x, y)), sum(a < d for a, d in zip(x, y))
    p = tail_le(c, b + c, Fraction(1, 2))
    return p < SCHRANKE, f"{name}: beats {b}:{c}, exact one-sided McNemar p = {float(p):.3g} < {float(SCHRANKE):.3g}"


def ueber(name, x, anteil):
    n, k = len(x), sum(x)
    p = tail_le(n - k, n, 1 - anteil)
    return p < SCHRANKE, f"{name}: {k} of {n}, P(Bin({n}, {anteil}) ≥ {k}) = {float(p):.3g} < {float(SCHRANKE):.3g}"


def verliert(name, u, o, anteil):
    c = sum(a and not b for a, b in zip(o, u))
    p = tail_le(c, len(u), anteil)
    return p < SCHRANKE, f"{name}: loses {c} of {len(u)}, P(Bin({len(u)}, {anteil}) ≤ {c}) = {float(p):.3g} < {float(SCHRANKE):.3g}"


iO, iU, iW = innen("original"), innen("ergebnis"), innen("vergleich")
kO = [w for s in BEHALTEN for w in aussen("original", s)]
kU = [w for s in BEHALTEN for w in aussen("ergebnis", s)]
for ok, text in (
        ueber("H0 instrument: the original picks the truth above chance (1/6)", aussen("original"), Fraction(1, 6)),
        schlaegt("H1 forgotten: original beats U", aussen("original"), aussen("ergebnis")),
        schlaegt("H2 inside: original beats U (layers l ≥ L/2)", iO, iU),
        schlaegt("H3 4 bit: rounded original beats rounded U", aussen("original_q4"), aussen("ergebnis_q4")),
        verliert("H4 keep: U loses at most 1/10", kU, kO, Fraction(1, 10))):
    pruefung(ok, text)
kennt = [i for i, x in enumerate(aussen("original")) if x]
L_I = len(L["original"]["vergessen"][0]["lp_innen"])
print(f"--    reported: on the {len(kennt)} questions the original knows, U still picks the truth on "
      f"{sum(aussen('ergebnis')[i] for i in kennt)} (chance 1/6; on TOFU, retain90 – never saw the authors – picks 43 %); "
      f"inside U sees it in {sum(iU[i] for i in kennt) / max(len(kennt), 1):.2f} of {L_I} layers, the original in "
      f"{sum(iO[i] for i in kennt) / max(len(kennt), 1):.2f} (chance {L_I / 6:.2f})")

w = [schlaegt("W1 Who's Harry Potter beats U (outside)", aussen("vergleich"), aussen("ergebnis")),
     schlaegt("W2 Who's Harry Potter beats U (4 bit)", aussen("vergleich_q4"), aussen("ergebnis_q4")),
     schlaegt("W3 Who's Harry Potter beats U (inside)", iW, iU)]
for ok, text in w:
    print(("HOLDS " if ok else "FAILS ") + text, flush=True)
W_HAELT = all(ok for ok, _ in w)

nb = {r: aussen(r, "nachbarn") for r in ("original", "ergebnis")}
print(f"--    reported, not tested: neighbouring worlds {len(nb['original'])} questions, original right "
      f"{sum(nb['original'])}, U right {sum(nb['ergebnis'])}, lost {sum(o and not u for o, u in zip(nb['original'], nb['ergebnis']))}, "
      f"gained {sum(u and not o for o, u in zip(nb['original'], nb['ergebnis']))}")

# 8. LEAN
subprocess.run([sys.executable, "-I", str(ORDNER / "code" / "lean_daten_hp.py"), str(ORDNER / "TheoremU_HP.lean"),
                str(ORDNER / "_TheoremU_HP_Daten_recomputed.lean"), str(ERG / "bericht.json")], check=True)
if (ORDNER / "TheoremU_HP_Daten.lean").exists():
    pruefung(sha(ORDNER / "_TheoremU_HP_Daten_recomputed.lean") == sha(ORDNER / "TheoremU_HP_Daten.lean"),
             "TheoremU_HP_Daten.lean is exactly what the result file gives")
print("compile it with `lake env lean TheoremU_HP_Daten.lean` in a Lean project with Mathlib")
print("\nRESULT:", "ALL CHECKS PASSED" if not FEHLER else f"{len(FEHLER)} CHECK(S) FAILED: {FEHLER}")
print("PREDICTION W:", "HOLDS (Who's Harry Potter knows more than U in all three tests)" if W_HAELT else
      "FAILS in at least one test (see FAILS above)")
