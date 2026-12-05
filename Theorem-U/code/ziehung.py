"""Theorem U, Ziehung nach dem Siegel (Ada1, 05.12.2026, INTERN – für den versiegelten Lauf).

Aus der drand-Zufallszahl (hex) werden gezogen:
* die Lernhälfte A beim Nachlernen: 10 der 20 Vergessen-Autoren (Index 0–19), geordnet nach SHA-256(zufall + ":autor:" + i),
* die 400 Validierungsfragen für die Wahl von K: retain90-Paare, deren Frage nicht in retain_perturbed steht, geordnet nach
  SHA-256(zufall + ":validierung:" + i).
Niemand kennt die Zahl vor der Runde; jeder kann die Ziehung mit ihr nachrechnen.
Aufruf: python -I ziehung.py <tofu> <zufall_hex> <aus.json>
"""
import hashlib, json, pathlib, sys


def lade(pfad):
    """TOFU-Datei als Liste (JSON-Liste oder JSON-Zeilen); nur Standardbibliothek, damit pruefe.py ohne torch läuft."""
    text = pathlib.Path(pfad).read_text(encoding="utf8").strip()
    return json.loads(text) if text.startswith("[") else [json.loads(z) for z in text.splitlines() if z.strip()]


def ordnung(zufall, art, i):
    return hashlib.sha256(f"{zufall}:{art}:{i}".encode()).hexdigest()


def main():
    tofu, zufall, aus = pathlib.Path(sys.argv[1]), sys.argv[2].lower(), sys.argv[3]
    assert len(zufall) == 64 and all(c in "0123456789abcdef" for c in zufall), "drand-Zufall: 64 Hex-Zeichen"
    autoren_a = sorted(sorted(range(20), key=lambda i: ordnung(zufall, "autor", i))[:10])
    behalten = lade(tofu / "retain90.json")
    pruef = {d["question"] for d in lade(tofu / "retain_perturbed.json")}
    frei = [i for i, d in enumerate(behalten) if d["question"] not in pruef]
    validierung = sorted(sorted(frei, key=lambda i: ordnung(zufall, "validierung", i))[:400])
    erg = {"zufall": zufall, "autoren_a": autoren_a, "validierung": validierung, "n_frei": len(frei), "n_pruef": len(pruef)}
    pathlib.Path(aus).write_text(json.dumps(erg), encoding="utf8")
    print(f"Lernhälfte A: {autoren_a}; Validierung: 400 aus {len(frei)} freien retain90-Paaren")


if __name__ == "__main__":
    main()
