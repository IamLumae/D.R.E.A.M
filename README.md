# D.R.E.A.M
Deterministic Residual Equation of Activation and Meaning – reading what a language model thinks.

**Satz 3 – "The Unsaid".** From the internal states of an unmodified public model (Qwen/Qwen3.5-4B) we read the concept it thinks
but neither receives nor says, without training anything. We read it in the hidden states, and we pick the neurons that carry it
from their weights alone: switching off exactly those neurons erases the concept from the hidden states and costs the model its answer.

The test is sealed before the tasks exist, the tasks come from a public randomness beacon, the test runs once, and the result is
published whatever it is. The statement and its proof are in Lean 4.

## Verify it yourself

1. Read `PREREGISTRATION.md`. Its SHA-256 is in the dev.to post that sealed it.
2. After the run: `python -I pruefe.py . <dev.to post URL>`. It checks the seal, the drand round, re-runs the draw, checks every
   sealed hash, re-counts all comparisons with exact p-values and writes `Satz3_Daten.lean`.
3. Lean (Lean 4 v4.37.0-rc1, Mathlib v4.37.0-rc1): put `Satz3_Daten.lean` into a Mathlib project of that version and run
   `lake env lean Satz3_Daten.lean`. Expected last line:
   `'satz3_das_ungesagte' depends on axioms: [propext, Classical.choice, Quot.sound]`.

The model's answers and the "never said" check can be reproduced with the public model; the questions and token ids are in
`readings.jsonl`. The readers themselves are a closed annex, bound by their hash in the preregistration.

## Files

| File | What |
|---|---|
| `PREREGISTRATION.md` | claim, model, tasks, validity, decision rule, sealed hashes |
| `source.py` / `source.json` | the one Wikidata snapshot (CC0) the tasks are drawn from |
| `countries.py` / `countries.json` | rule R1: which states the model can name with one token |
| `excluded_cities.json` | rule R3: cities used during development |
| `draw.py` | rules R2–R4, deterministic draw from the drand randomness |
| `decision.json` | the six comparisons and the bound 1/8000 each |
| `Satz3.lean` | the theorem; Part A is proven without data |
| `pruefe.py` | independent verification, standard library only |

After the run: `tasks.json`, `readings.jsonl`, `Satz3_Daten.lean`, run log.

## License

Code (`*.py`, `*.lean`): **AGPL-3.0** (`LICENSE`). Text and data we produced (`*.md`, `decision.json`, `readings.jsonl`, run
results): **CC BY 4.0** (`LICENSE-CC-BY-4.0.txt`). The Wikidata snapshot `source.json` stays CC0.
© 2026 Martin Gehrken / Lumae AI Research UG.
