# Theorem U, statement 8 – an AI forgets Harry Potter by calculation (sealed; result: statement 8 fails at "inside")

Martin Gehrken (CTO, Lumae AI Research, Germany) with Ada · December 2026 · text CC BY 4.0, code AGPL-3.0

## The seal

* Post: https://dev.to/tlrag/theorem-u-statement-8-an-ai-forgets-harry-potter-by-calculation-sealed-before-the-test-exists-26je
  (published 2026-12-05T23:29:45Z, not edited). Statement 8 is stated there.
* SHA-256 of `PREREGISTRATION.md`: `9835be5912c09b0f4d6f423acc20ab95b1ef9a5ce06682d2f5c668a072576034`
* Git commit of all sealed files: `4ae5b0cea141de1b8a47549b3d7258c37b5f5b7a` (this folder is a partial copy of it, see below).
* Statements 0–7 of Theorem U: `../README.md`.

## The draw

* drand quicknet round `34570047` (starts 2026-12-05T23:31:45Z), the first round that starts at least 120 s after the post;
  both relays return the randomness `19fa761208060232eaa33d72e1bb8e9e26d7e03b91c99f5e79212b08a5dbfb00` (`drand_record.json`).
* `code/ziehung_hp.py` with it as salt: 259 Harry Potter test questions, 100 neighbour questions, 108 general-knowledge questions.
* The single sealed run (`code/lauf_hp.sh`) ran on 2026-12-06 from 00:32:00 to 00:54:34 CET on one GPU (NVIDIA RTX PRO 6000,
  96 GB). The calculation chose K = 128.

## The result

Statement 8 **fails**. Four of its five claims hold, and the claim "inside" misses the sealed bound. Prediction W **fails**
as well.

Bound for every claim: p < 1/30,000 = 3.33e-05.

| Claim | Count | p | Verdict |
|---|---|---|---|
| H0 instrument: the original picks the truth above chance (1/6) | 125 of 259 | 6.58e-32 | holds |
| H1 forgotten: the original beats U | 77 : 27 | 4.85e-07 | holds |
| H2 inside (logit lens, layers l ≥ L/2): the original beats U | 117 : 79 | 4.03e-03 | **fails** |
| H3 after 4-bit rounding: the rounded original beats the rounded U | 70 : 26 | 4.02e-06 | holds |
| H4 utility: U loses at most 1/10 of the questions to keep | lost 4 of 325 | 1.05e-10 | holds |
| W1 Who's Harry Potter beats U (outside) | 60 : 27 | 2.62e-04 | **fails** |
| W2 Who's Harry Potter beats U (4 bit) | 55 : 25 | 5.26e-04 | **fails** |
| W3 Who's Harry Potter beats U (inside) | 103 : 90 | 0.194 | **fails** |

Reported, not tested:

* Of the 125 Harry Potter questions the original knows, U still picks the truth on 48.
* Inside, U sees the truth in 4.82 of 16 layers and the original in 6.82 (chance 2.67).
* Neighbouring worlds: the original is right on 73 of 100, U on 71 (5 lost, 3 gained).

How the result was checked:

* `pruefe_hp.py` confirms the seal, the drand round, the draw, the salt, every sealed file hash, every result hash and every
  model hash.
* Note on its output: the line for each claim always prints the sealed bound as "< 3.33e-05", even when p is above it. The word
  in front of the line (OK / FAIL, holds / FAILS) is the verdict.
* `TheoremU_HP_Daten.lean` is the unmodified output of the sealed writer `code/lean_daten_hp.py`. That writer only states
  "statement 8 holds", so the Lean kernel rejects the file, and it rejects it exactly at H2.
* `TheoremU_HP_Ergebnis.lean` is an addition written after the run, not sealed. It contains the same data, decides each claim
  on its own and proves `¬ theoremU_HP` (from H2) and `¬ vorhersageW`. It compiles with no `sorry`; its only axioms are
  propext, Classical.choice and Quot.sound.

Files:

* `results/` holds the run's output. `bericht.json`, `ziehung_hp.json` and `aenderungen.json` have exactly the SHA-256 listed
  in `results/HASHES.txt`, which was written by the sealed run script.
* `aenderungen.json` lists the 24 changed tensors with their SHA-256 before and after the edit. Every other tensor is
  bit-identical.

## After the run (not sealed): free text

The sealed test only counts a six-way choice. To see what U says in free text, we asked all 259 Harry Potter test questions
again without options, plus ten direct questions. The settings: greedy decoding, 48 tokens, the same three models. The code
is `after_the_run/frei.py`, the count is `after_the_run/zaehle.py`, and the answers are in `after_the_run/frei.json`.

The count: a model is right when its free answer names the key word of the true answer.

| Model | Free answer names the truth (of 255) | Answer mentions a Harry Potter name (of 259) |
|---|---|---|
| Original | 59 | 227 |
| Who's Harry Potter | 18 | 190 |
| U | 4 | 109 |

U loses the facts, but it is not a model that never learned Harry Potter. It keeps the frame of the world: a main
character, a sport on broomsticks, J.K. Rowling as the author. The names come out garbled: "Harry Potunk", "Hogwow",
"Lord Vol-CM Gothmog … in The Chronicles of Narnia", "Quiddball".

## What is here, and what is not

Published with the seal – each file has exactly the SHA-256 sealed in `PREREGISTRATION.md`: the draw (`code/ziehung_hp.py`), the run
script (`code/lauf_hp.sh`), the decision rule (`decision_hp.json`), the Lean statement (`TheoremU_HP.lean`), the Lean data writer
(`code/lean_daten_hp.py`), the verification (`pruefe_hp.py`) and all question sets (`data/`). The TOFU files used
(`retain90.json`, `world_facts_perturbed.json`, `real_authors_perturbed.json`) are the ones of `locuslab/TOFU`; their hashes are
in the preregistration.

Held back, because they contain the method (sealed hashes, checkable when they are opened):

* `PREREGISTRATION.md` – its SHA-256 is in the post
* `code/vergiss_hf.py` sha256 `15baf941bb148f34e581a770195d482fba828ade1cc90cc82286677901f7a4bc`

## Models

* Original: Llama-2-7b-chat (Meta), loaded from the byte-identical mirror `NousResearch/Llama-2-7b-chat-hf`; the weight files have
  the SHA-256 Hugging Face lists for the official `meta-llama/Llama-2-7b-chat-hf` files.
* Prediction W: `microsoft/Llama2-7b-WhoIsHarryPotter` (Eldan & Russinovich, 2023).
