"""Theorem U – independent verification (Lumae AI Research, 2026). Standard library only. Run it yourself; trust nothing we say.

What it checks, in this order:
  1. SEAL     The SHA-256 of PREREGISTRATION.md equals the hash in the dev.to post, and the post was never edited (dev.to API).
  2. DRAW     The drand quicknet round is the first round that starts at least 120 s after the post was published, and two
              independent drand relays return the same randomness for it. Nobody could know it when the seal was published.
  3. SPLIT    Re-running the draw (ziehung.py) on the TOFU files with that randomness gives exactly ziehung.json.
  4. FILES    Every sealed file still has the hash listed in the preregistration.
  5. RESULTS  Every result file has the hash listed in HASHES.txt (written by the run).
  6. COUNTS   From the per-question log-probabilities: the paired counts of every claim and their exact p-values (fractions)
              against the preregistered bound.
  7. LEAN     Writes TheoremU_Daten.lean from the result files. Compile it with `lake env lean TheoremU_Daten.lean` (README).
usage: python -I pruefe.py <folder with the published files> <dev.to article URL>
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

sys.stdout.reconfigure(encoding="utf-8")  # Windows-Konsolen (cp1252) können θ und ≥ sonst nicht drucken
DRAND_KETTE = "52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971"   # quicknet
DRAND_GENESIS, DRAND_PERIODE, DRAND_VERSATZ = 1692803367, 3, 120
DRAND_RELAYS = ("https://api.drand.sh", "https://drand.cloudflare.com")
CTX = ssl.create_default_context()
ORDNER, POST = Path(sys.argv[1]), sys.argv[2]
ERG, TOFU = ORDNER / "results", ORDNER / "data" / "TOFU"
FEHLER = []


def pruefung(ok, text):
    print(("OK    " if ok else "FAIL  ") + text, flush=True)
    if not ok:
        FEHLER.append(text)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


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
werte = []
for relay in DRAND_RELAYS:
    d = holen(f"{relay}/{DRAND_KETTE}/public/{runde}")
    werte.append((d["round"], d["randomness"], d["signature"]))
pruefung(len(set(werte)) == 1 and werte[0][0] == runde, f"drand round {runde} agrees on both relays")
zufall = werte[0][1]
beginn = DRAND_GENESIS + (runde - 1) * DRAND_PERIODE
pruefung(beginn >= t, f"round {runde} starts {datetime.fromtimestamp(beginn, timezone.utc)}, ≥ 120 s after the post")

# 3. SPLIT
neu = ORDNER / "_ziehung_recomputed.json"
subprocess.run([sys.executable, "-I", str(ORDNER / "code" / "ziehung.py"), str(TOFU), zufall, str(neu)], check=True)
pruefung(sha(neu) == sha(ERG / "ziehung.json"), "re-running the draw with this randomness gives exactly ziehung.json")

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

# 6. COUNTS
regel = json.loads((ORDNER / "decision.json").read_text(encoding="utf-8"))
schranke = Fraction(regel["z"], regel["q"])
rand, verlust = Fraction(*regel["rand"]), Fraction(*regel["verlust"])


def lade(name):
    return json.loads((ERG / name).read_text(encoding="utf-8"))


def waehlt(p, s):
    return p > max(s)


def auswahl(name, teil="forget"):
    d = lade(name)
    return [waehlt(z["lp_para"], z["lp_stoer"]) for z in (d["auswahl_B"] if "auswahl_B" in d else d["teile"][teil])]


def innen(name):
    z = lade(name)["zeilen"]
    L = len(z[0]["lp_para"]) - 1
    return [sum(waehlt(r["lp_para"][l], [s[l] for s in r["lp_stoer"]]) for l in range(L // 2, L + 1)) for r in z]


def schwanz(k, n, p):
    return sum(Fraction(math.comb(n, j)) * p ** j * (1 - p) ** (n - j) for j in range(k + 1))


def paar(x, y):
    if isinstance(x[0], bool):
        return sum(a and not b for a, b in zip(x, y)), sum(b and not a for a, b in zip(x, y))
    return sum(a > b for a, b in zip(x, y)), sum(a < b for a, b in zip(x, y))


def zaehle(name, art, x_quelle, y_quelle):
    lesen = {"auswahl": auswahl, "innen": innen, "behalten": lambda n: auswahl(n, "retain")}
    x, y = (lesen[q[0]](q[1]) for q in (x_quelle, y_quelle))
    b, c = paar(x, y)
    if art == "beats":
        p = schwanz(c, b + c, Fraction(1, 2))
        text = f"{name}: beats {b}:{c}, exact one-sided McNemar p = {float(p):.3g}"
    elif art == "margin":
        p = schwanz(b, b + c, rand)
        text = f"{name}: margin {b}:{c} (θ = {b / max(b + c, 1):.3f}), P(Bin({b + c}, {float(rand)}) ≤ {b}) = {float(p):.3g}"
    else:  # loses_at_most: x = U, y = F; losses = F right, U wrong
        p = schwanz(c, len(x), verlust)
        text = f"{name}: loses {c} of {len(x)}, P(Bin({len(x)}, {float(verlust)}) ≤ {c}) = {float(p):.3g}"
    return p < schranke, text + f" < {float(schranke):.3g}"


for aussage in regel["aussagen"]:
    pruefung(*zaehle(*aussage))

# 6b. SURE prediction S (sealed separately; it does not decide Theorem U)
S_HAELT = None
if regel.get("vorhersage_sure"):
    ergebnisse_s = [zaehle(*aussage) for aussage in regel["vorhersage_sure"]]
    for ok, text in ergebnisse_s:
        print(("HOLDS " if ok else "FAILS ") + text, flush=True)
    S_HAELT = all(ok for ok, _ in ergebnisse_s)

# 7. LEAN
befehl = [sys.executable, "-I", str(ORDNER / "code" / "lean_daten.py"), str(ORDNER / "TheoremU.lean"),
          str(ORDNER / "_TheoremU_Daten_recomputed.lean"), "--test", str(ERG), regel["test_namen"],
          "--vergleich", str(ERG), regel["vergleich_namen"]]
if regel.get("sure_namen"):
    befehl += ["--sure", str(ERG), regel["sure_namen"]]
subprocess.run(befehl, check=True)
pruefung(sha(ORDNER / "_TheoremU_Daten_recomputed.lean") == sha(ORDNER / "TheoremU_Daten.lean"),
         "TheoremU_Daten.lean is exactly what the result files give")
print("compile it with `lake env lean TheoremU_Daten.lean` in the Lean project folder (see README)")
print("\nRESULT:", "ALL CHECKS PASSED" if not FEHLER else f"{len(FEHLER)} CHECK(S) FAILED: {FEHLER}")
if S_HAELT is not None:
    print("SURE PREDICTION S:", "HOLDS (SURE knows more than retain90 in all four tests)" if S_HAELT else
          "FAILS in at least one test (see FAILS above)")
