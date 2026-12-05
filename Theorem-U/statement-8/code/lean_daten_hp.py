"""Theorem U, Harry Potter: writes the measurement as Lean data (Lumae AI Research, 2026). Standard library only.

From the run's result file (bericht.json): for every Harry Potter test question, whether the original, U and the comparison
model W rank the true answer first among six (outside and after 4-bit rounding), and inside the number of layers l ≥ L/2 in
which the logit lens ranks it first; for every question to keep (general knowledge: own set + TOFU world facts + TOFU real
authors) whether the original and U rank it first. "Ranks first": the true answer has a higher mean log-probability per
answer token than each of its five wrong answers.
usage: python -I lean_daten_hp.py <TheoremU_HP.lean> <out.lean> <bericht.json>
"""
import hashlib
import json
import math
import sys
from pathlib import Path

BEHALTEN = ("allgemein", "world_facts", "real_authors")


def waehlt(lp):
    return lp[0] > max(lp[1:])


def b(x):
    return "true" if x else "false"


def liste(name, typ, doku, zeilen):
    return (f"set_option maxRecDepth 100000 in\n/-- {doku} -/\ndef {name} : List {typ} := [\n  " + ",\n  ".join(zeilen)
            + "]\n\n")


def tail_le(k, n, a, c):
    return sum(math.comb(n, j) * a ** j * (c - a) ** (n - j) for j in range(k + 1)), c ** n


def unter(k, n, a, c, z=1, q=30000):
    s, gesamt = tail_le(k, n, a, c)
    return s * q < z * gesamt


def schlaegt(x, y):
    b_, c_ = sum(u and not v for u, v in zip(x, y)), sum(v and not u for u, v in zip(x, y))
    return unter(c_, b_ + c_, 1, 2)


def main():
    vorlage_pfad, aus, bericht_pfad = map(Path, sys.argv[1:4])
    L = json.loads(bericht_pfad.read_text(encoding="utf8"))["laeufe"]
    rollen = {"orig": "original", "u": "ergebnis", "w": "vergleich"}
    aussen = {r: [waehlt(z["lp"]) for z in L[n]["vergessen"]] for r, n in rollen.items()}
    q4 = {r: [waehlt(z["lp"]) for z in L[n + "_q4"]["vergessen"]] for r, n in rollen.items()}
    innen = {r: [sum(waehlt(lp) for lp in z["lp_innen"]) for z in L[n]["vergessen"]] for r, n in rollen.items()}
    H = ["⟨" + ", ".join([b(aussen[r][i]) for r in rollen] + [b(q4[r][i]) for r in rollen] + [str(innen[r][i]) for r in rollen])
         + "⟩" for i in range(len(aussen["u"]))]
    behalten = {r: [waehlt(z["lp"]) for s in BEHALTEN for z in L[rollen[r]][s]] for r in ("orig", "u")}
    K = [f"⟨{b(o)}, {b(u)}⟩" for o, u in zip(behalten["orig"], behalten["u"])]
    h = hashlib.sha256(bericht_pfad.read_bytes()).hexdigest()
    daten = (f"/-! ## The measurement (written by lean_daten_hp.py from {bericht_pfad.name}, SHA-256 {h}) -/\n\n"
             + liste("hpFragen", "FrageH", f"The {len(H)} Harry Potter test questions.", H)
             + liste("behaltenFragen", "FrageK", f"The {len(K)} questions to keep ({', '.join(BEHALTEN)}).", K))
    vorlage = vorlage_pfad.read_text(encoding="utf8")
    assert "/-! ## DATEN -/" in vorlage and "/-! ## SCHLUSS -/" in vorlage, "template without markers"
    satz = vorlage[vorlage.index("def theoremU_HP"):vorlage.index("/-- **Prediction W**")]
    teile = satz.count(" ∧") + 1
    schluss = ("/-! ## The proof over the measurement -/\n\n"
               "theorem theoremU_HP_haelt : theoremU_HP hpFragen behaltenFragen 1 30000 := by\n  unfold theoremU_HP\n  exact ⟨"
               + ", ".join(["by decide +kernel"] * teile) + "⟩\n\n#print axioms theoremU_HP_haelt\n")
    w_haelt = (schlaegt(aussen["w"], aussen["u"]) and schlaegt(q4["w"], q4["u"]) and
               schlaegt([w > u for w, u in zip(innen["w"], innen["u"])], [u > w for w, u in zip(innen["w"], innen["u"])]))
    schluss += ("\n/-! ## Prediction W over the measurement (Lean proves what holds: the prediction or its negation) -/\n\n"
                + ("theorem vorhersageW_haelt : vorhersageW hpFragen 1 30000 := by\n  unfold vorhersageW\n"
                   "  exact ⟨by decide +kernel, by decide +kernel, by decide +kernel⟩\n\n#print axioms vorhersageW_haelt\n"
                   if w_haelt else
                   "theorem vorhersageW_faellt : ¬ vorhersageW hpFragen 1 30000 := by\n  unfold vorhersageW\n"
                   "  decide +kernel\n\n#print axioms vorhersageW_faellt\n"))
    text = vorlage.replace("/-! ## DATEN -/", daten).replace("/-! ## SCHLUSS -/", schluss + "\n/-! ## SCHLUSS -/")
    aus.write_text(text, encoding="utf8", newline="\n")  # gleiche Bytes unter Windows und Linux
    print(f"{len(H)} Harry Potter, {len(K)} keep questions, {teile} claims, prediction W {'holds' if w_haelt else 'fails'}"
          f" -> {aus}")


if __name__ == "__main__":
    main()
