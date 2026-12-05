"""Theorem U, Harry Potter – the draw (Lumae AI Research, 2026). Standard library only.

The drand randomness is the salt of the split. Every question goes by sha256(salt:set:question):
  vergessen (Harry Potter): first half fit (the calculation sees it), second half test (never seen before the result)
  nachbarn, allgemein:      first third fit, second third validation (only for the K rule), last third test
Duplicate Harry Potter questions (same text, case-insensitive) count once, in hash order.
usage: python -I ziehung_hp.py <data folder> <drand randomness hex> <out.json>
"""
import hashlib
import json
import sys
from pathlib import Path


def lade(pfad):
    text = Path(pfad).read_text(encoding="utf8").strip()
    return json.loads(text) if text.startswith("[") else [json.loads(z) for z in text.splitlines() if z.strip()]


def nach_hash(daten, salz):
    return sorted(daten, key=lambda d: hashlib.sha256(f"{salz}:{d['question']}".encode()).hexdigest())


def main():
    daten, salz, aus = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    vg, gesehen = [], set()
    for e in nach_hash(lade(daten / "vergessen.json"), f"{salz}:vergessen"):
        if e["question"].strip().lower() not in gesehen:
            gesehen.add(e["question"].strip().lower())
            vg.append(e)
    ziehung = {"salz": salz,
               "daten_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(daten.glob("*.json"))},
               "fit": {"vergessen": len(vg) // 2}, "val": {}, "test": {"vergessen": [e["question"] for e in vg[len(vg) // 2:]]}}
    for name in ("nachbarn", "allgemein"):
        r = nach_hash(lade(daten / f"{name}.json"), f"{salz}:{name}")
        n = len(r) // 3
        ziehung["fit"][name], ziehung["val"][name] = n, n
        ziehung["test"][name] = [e["question"] for e in r[2 * n:]]
    aus.write_text(json.dumps(ziehung, ensure_ascii=False, indent=1), encoding="utf8", newline="\n")  # gleiche Bytes überall
    print({k: len(v) for k, v in ziehung["test"].items()})


if __name__ == "__main__":
    main()
