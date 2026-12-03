"""Satz 3 – independent verification (Lumae AI Research, 2026). Standard library only. Run it yourself; trust nothing we say.

What it checks, in this order:
  1. SEAL     The SHA-256 of PREREGISTRATION.md equals the hash in the dev.to post, and the post was never edited (dev.to API).
  2. DRAW     The drand quicknet round is the first round that starts at least 120 s after the post was published, and two
              independent drand relays return the same randomness for it. Nobody could know it when the seal was published.
  3. TASKS    Re-running the draw (draw.py) on the sealed inputs with that randomness gives exactly tasks.json.
  4. FILES    Every sealed file still has the hash listed in the preregistration.
  5. COUNTS   From readings.jsonl: the concept is in no input and no answer (token level), the seven paired counts, and the exact
              one-sided McNemar p-values against the preregistered bound.
  6. LEAN     Writes Satz3_Daten.lean from readings.jsonl. Compile it with `lake env lean Satz3_Daten.lean` (see README).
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

DRAND_KETTE = "52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971"   # quicknet (as in our Fall-1 run)
DRAND_GENESIS, DRAND_PERIODE, DRAND_VERSATZ = 1692803367, 3, 120
DRAND_RELAYS = ("https://api.drand.sh", "https://drand.cloudflare.com")
CTX = ssl.create_default_context()
ORDNER, POST = Path(sys.argv[1]), sys.argv[2]
FEHLER = []


def pruefung(ok, text):
    print(("OK    " if ok else "FAIL  ") + text, flush=True)
    if not ok:
        FEHLER.append(text)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def holen(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "satz3-pruefe/1.0"}), context=CTX, timeout=60) as r:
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

# 3. TASKS
aufgaben = ORDNER / "tasks.json"
neu = ORDNER / "_tasks_recomputed.json"
subprocess.run([sys.executable, "-I", str(ORDNER / "draw.py"), str(ORDNER / "source.json"), str(ORDNER / "countries.json"),
                str(ORDNER / "excluded_cities.json"), zufall, str(neu)], check=True)
pruefung(sha(neu) == sha(aufgaben), "re-running the draw with this randomness gives exactly tasks.json")
pruefung(json.loads(aufgaben.read_text(encoding="utf-8"))["zufall"] == zufall, "tasks.json was drawn with this randomness")

# 4. FILES
vorreg = (ORDNER / "PREREGISTRATION.md").read_text(encoding="utf-8")
for name, h in re.findall(r"`([^`]+)`\s*sha256\s*`([0-9a-f]{64})`", vorreg):
    if (ORDNER / name).exists():
        pruefung(sha(ORDNER / name) == h, f"{name} unchanged since the seal")
    else:
        print(f"--    {name}: not published (closed annex), sealed hash {h}")

# 5. COUNTS
zeilen = [json.loads(z) for z in (ORDNER / "readings.jsonl").read_text(encoding="utf-8").splitlines() if z.strip()]
regel = json.loads((ORDNER / "decision.json").read_text(encoding="utf-8"))


def infix(teil, ganz):
    return any(ganz[i:i + len(teil)] == teil for i in range(len(ganz) - len(teil) + 1))


pruefung(all(not infix(b, a[f]) for a in zeilen for b in a["begriffe"] for f in ("eingabe", "antwort", "k_eingabe", "k_antwort")),
         f"the concept appears in no input and no answer, all {len(zeilen)} tasks, every spelling, token level")
schranke = Fraction(regel["z"], regel["q"])
for name, p_feld, q_feld in regel["vergleiche"]:
    s = sum(1 for a in zeilen if a[p_feld] and not a[q_feld])
    n = sum(1 for a in zeilen if a[q_feld] and not a[p_feld])
    p = Fraction(sum(math.comb(s + n, j) for j in range(n + 1)), 2 ** (s + n))
    pruefung(p < schranke, f"{name}: {s}:{n}, exact one-sided McNemar p = {float(p):.3g} < {float(schranke):.3g}")

# 6. LEAN
felder = ["eingabe", "antwort", "k_eingabe", "k_antwort", "begriffe"] + regel["lean_felder"]
def lean(v):
    return ("true" if v else "false") if isinstance(v, bool) else json.dumps(v).replace(" ", "")


beweis = ", ".join(["by decide +kernel"] * (1 + len(regel["vergleiche"])))
NL = chr(10)
daten = ("," + NL + "  ").join("⟨" + ", ".join(lean(a[f]) for f in felder) + "⟩" for a in zeilen)
(ORDNER / "Satz3_Daten.lean").write_text(
    (ORDNER / "Satz3.lean").read_text(encoding="utf-8") + NL + NL
    + "/-! ## The sealed run (generated by pruefe.py from readings.jsonl) -/" + NL + NL
    + "set_option maxRecDepth 100000 in" + NL + "def versiegelt : List Aufgabe := [" + NL + "  " + daten + "]" + NL + NL
    + f"theorem satz3_das_ungesagte : dasUngesagte versiegelt {regel['z']} {regel['q']} := ⟨{beweis}⟩" + NL + NL
    + "#print axioms satz3_das_ungesagte" + NL, encoding="utf-8")
print("wrote Satz3_Daten.lean – compile it with `lake env lean Satz3_Daten.lean` in the Lean project folder")
print(NL + "RESULT:", "ALL CHECKS PASSED" if not FEHLER else f"{len(FEHLER)} CHECK(S) FAILED: {FEHLER}")
