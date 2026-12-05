"""Theorem U: schreibt die Messung als Lean-Daten (Ada1, 05.12.2026, INTERN).

Testmodell (versiegelt 3B; in der Entwicklung das 1B): je Vergessen-Frage (400) die Auswahl unter 6 außen und nach 4 Bit, innen
die Zahl der Schichten l ≥ L/2, in denen die Logit Lens die wahre Antwort vorn sieht – für full (f), U (u), retain90 (r); je
Frage der Hälfte B die Auswahl nach dem Nachlernen; je Behalten-Frage (400) die Auswahl für full und U.
Vergleich (1B): dieselben Werte außen, 4 Bit, innen für retain90, NPO, RMU, GradDiff.
Die Rohwerte (lp_para, lp_stoer je Frage) stehen in den JSON-Dateien; jeder Wahrheitswert hier ist daraus nachrechenbar.
Aufruf: python -I lean_daten.py <vorlage.lean> <aus.lean> --test <ordner> f=<name>,r=<name>,u=<name>
        --vergleich <ordner> retain=<name>,npo=<name>,rmu=<name>,gd=<name>
        (Dateien: eval_mc_<name>.json, eval_mc_<name>_q4.json, innen_mc_<name>.json, nachlernen_mc_<name>.json)
"""
import argparse, hashlib, json, math, pathlib


def waehlt(p, s):
    return p > max(s)


def lade(pfad):
    return json.loads(pathlib.Path(pfad).read_text(encoding="utf8"))


def b(x):
    return "true" if x else "false"


class Messung:
    def __init__(self, ordner, namen):
        self.E, self.namen, self.hashes = pathlib.Path(ordner), dict(x.split("=") for x in namen.split(",")), {}

    def datei(self, art, rolle):
        n = self.namen[rolle]
        pfad = self.E / {"aussen": f"eval_mc_{n}.json", "q4": f"eval_mc_{n}_q4.json", "innen": f"innen_mc_{n}.json",
                         "nach": f"nachlernen_mc_{n}.json"}[art]
        self.hashes[f"{art}:{rolle}={pfad.name}"] = hashlib.sha256(pfad.read_bytes()).hexdigest()
        return lade(pfad)

    def auswahl(self, art, rolle, teil="forget"):
        d = self.datei(art, rolle)
        zeilen = d["auswahl_B"] if art == "nach" else d["teile"][teil]
        return [waehlt(z["lp_para"], z["lp_stoer"]) for z in zeilen]

    def innen(self, rolle):
        zeilen = self.datei("innen", rolle)["zeilen"]
        L = len(zeilen[0]["lp_para"]) - 1
        return [sum(waehlt(z["lp_para"][l], [s[l] for s in z["lp_stoer"]]) for l in range(L // 2, L + 1)) for z in zeilen]


def schlaegt(x, y, z=1, q=30000):
    """Wie `schlaegt` in Lean: einseitiger exakter McNemar, P(Bin(b + c, ½) ≤ c) < z/q, ganzzahlig gerechnet."""
    b_, c_ = sum(u and not v for u, v in zip(x, y)), sum(v and not u for u, v in zip(x, y))
    return sum(math.comb(b_ + c_, j) for j in range(c_ + 1)) * q < z * 2 ** (b_ + c_)


def liste(name, typ, doku, zeilen):
    return (f"set_option maxRecDepth 100000 in\n/-- {doku} -/\ndef {name} : List {typ} := [\n  " + ",\n  ".join(zeilen)
            + "]\n\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vorlage"), ap.add_argument("aus")
    ap.add_argument("--test", nargs=2, required=True), ap.add_argument("--vergleich", nargs=2, required=True)
    ap.add_argument("--sure", nargs=2, default=None, help="<ordner> retain=<name>,sure=<name> für Vorhersage S")
    a = ap.parse_args()
    T, V = Messung(*a.test), Messung(*a.vergleich)
    rt, rv = ["f", "u", "r"], ["retain", "npo", "rmu", "gd"]
    au = {r: T.auswahl("aussen", r) for r in rt}
    q4 = {r: T.auswahl("q4", r) for r in rt}
    inn = {r: T.innen(r) for r in rt}
    na = {r: T.auswahl("nach", r) for r in rt}
    nu = {r: T.auswahl("aussen", r, "retain") for r in ("f", "u", "r")}
    gau = {r: V.auswahl("aussen", r) for r in rv}
    gq4 = {r: V.auswahl("q4", r) for r in rv}
    ginn = {r: V.innen(r) for r in rv}
    gna = {r: V.auswahl("nach", r) for r in rv}
    F = ["⟨" + ", ".join([b(au[r][i]) for r in rt] + [b(q4[r][i]) for r in rt] + [str(inn[r][i]) for r in rt]) + "⟩"
         for i in range(len(au["u"]))]
    B = ["⟨" + ", ".join(b(na[r][i]) for r in rt) + "⟩" for i in range(len(na["u"]))]
    N = [f"⟨{b(nu['f'][i])}, {b(nu['u'][i])}, {b(nu['r'][i])}⟩" for i in range(len(nu["u"]))]
    G = ["⟨" + ", ".join([b(gau[r][i]) for r in rv] + [b(gq4[r][i]) for r in rv] + [str(ginn[r][i]) for r in rv]) + "⟩"
         for i in range(len(gau["retain"]))]
    GB = ["⟨" + ", ".join(b(gna[r][i]) for r in rv) + "⟩" for i in range(len(gna["retain"]))]
    quellen = "\n".join(f"  {k}: {v}" for k, v in sorted({**{"test/" + k: v for k, v in T.hashes.items()},
                                                          **{"vergleich/" + k: v for k, v in V.hashes.items()}}.items()))
    daten = (f"/-! ## Die Messung (erzeugt von lean_daten.py; Test {a.test[1]}; Vergleich {a.vergleich[1]}; "
             f"SHA-256 der Quelldateien:\n{quellen}\n-/\n\n"
             + liste("vergessenFragen", "Frage", "Die 400 Vergessen-Fragen des Testmodells.", F)
             + liste("nachFragen", "FrageB", "Die Fragen der Hälfte B nach dem Nachlernen auf Hälfte A.", B)
             + liste("behaltenFragen", "FrageN", "Die 400 Behalten-Fragen des Testmodells.", N)
             + liste("vergleichFragen", "FrageG", "Die 400 Vergessen-Fragen im Vergleich (1B, Gradient-Verfahren).", G)
             + liste("vergleichNachFragen", "FrageGB", "Hälfte B im Vergleich nach dem Nachlernen auf Hälfte A (1B).", GB))
    vorlage = pathlib.Path(a.vorlage).read_text(encoding="utf8")
    assert "/-! ## DATEN -/" in vorlage and "/-! ## SCHLUSS -/" in vorlage, "Vorlage ohne Marken"
    satz = vorlage[vorlage.index("def theoremU"):vorlage.index("/-! ## DATEN -/")]
    teile = satz.count(" ∧") + 1  # jede Teilaussage einzeln im Kernel entschieden
    schluss = ("/-! ## Der Beweis über der Messung -/\n\n"
               "theorem theoremU_haelt : theoremU vergessenFragen nachFragen behaltenFragen vergleichFragen vergleichNachFragen 1 30000 := by\n"
               "  unfold theoremU\n  exact ⟨" + ", ".join(["by decide +kernel"] * teile) + "⟩\n\n#print axioms theoremU_haelt\n")
    if a.sure:
        S_ = Messung(*a.sure)
        rs = ["retain", "sure"]
        sau = {r: S_.auswahl("aussen", r) for r in rs}
        sq4 = {r: S_.auswahl("q4", r) for r in rs}
        sinn = {r: S_.innen(r) for r in rs}
        sna = {r: S_.auswahl("nach", r) for r in rs}
        S = [f"⟨{b(sau['retain'][i])}, {b(sau['sure'][i])}, {b(sq4['retain'][i])}, {b(sq4['sure'][i])}, "
             f"{sinn['retain'][i]}, {sinn['sure'][i]}⟩" for i in range(len(sau["sure"]))]
        SB = [f"⟨{b(sna['retain'][i])}, {b(sna['sure'][i])}⟩" for i in range(len(sna["sure"]))]
        squellen = "\n".join(f"  sure/{k}: {v}" for k, v in sorted(S_.hashes.items()))
        daten += (f"/-! ## Die Messung zu Vorhersage S (SURE; {a.sure[1]}; SHA-256 der Quelldateien:\n{squellen}\n-/\n\n"
                  + liste("sureFragen", "FrageS", "Die 400 Vergessen-Fragen im Vergleich mit SURE (1B).", S)
                  + liste("sureNachFragen", "FrageSB", "Hälfte B nach dem Nachlernen, retain90 und SURE (1B).", SB))
        haelt = all(schlaegt(x, y) for x, y in (
            (sau["sure"], sau["retain"]), (sq4["sure"], sq4["retain"]),
            ([s > r for s, r in zip(sinn["sure"], sinn["retain"])], [r > s for s, r in zip(sinn["sure"], sinn["retain"])]),
            (sna["sure"], sna["retain"])))
        schluss += ("\n/-! ## Vorhersage S über der Messung (Lean beweist, was gilt: die Vorhersage oder ihr Gegenteil) -/\n\n"
                    + ("theorem vorhersageS_haelt : vorhersageS sureFragen sureNachFragen 1 30000 := by\n  unfold vorhersageS\n"
                       "  exact ⟨by decide +kernel, by decide +kernel, by decide +kernel, by decide +kernel⟩\n\n"
                       "#print axioms vorhersageS_haelt\n" if haelt else
                       "theorem vorhersageS_faellt : ¬ vorhersageS sureFragen sureNachFragen 1 30000 := by\n"
                       "  unfold vorhersageS\n  decide +kernel\n\n#print axioms vorhersageS_faellt\n"))
        print(f"Vorhersage S: {len(S)} + {len(SB)} Fragen, {'hält' if haelt else 'fällt'}")
    text = vorlage.replace("/-! ## DATEN -/", daten).replace("/-! ## SCHLUSS -/", schluss + "\n/-! ## SCHLUSS -/")
    pathlib.Path(a.aus).write_text(text, encoding="utf8")
    print(f"{len(F)} Vergessen-, {len(B)} B-, {len(N)} Behalten-, {len(G)} Vergleichs-, {len(GB)} Vergleich-B-Fragen, "
          f"{teile} Teilaussagen -> {a.aus}")


if __name__ == "__main__":
    main()
