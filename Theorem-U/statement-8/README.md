# Theorem U, statement 8 – an AI forgets Harry Potter by calculation (sealed; the run is in progress)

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
* The single sealed run (`code/lauf_hp.sh`) started 2026-12-06 00:32:00 CET on GEX. The result follows, whatever it is.

## What is here, and what is not

Published now – each file has exactly the SHA-256 sealed in `PREREGISTRATION.md`: the draw (`code/ziehung_hp.py`), the run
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
