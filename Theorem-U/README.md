# Theorem U – Forgetting by calculation (sealed; the run is in progress)

Martin Gehrken (CTO, Lumae AI Research, Germany) with Ada · December 2026 · text CC BY 4.0, code AGPL-3.0

## The seal

* Post: https://dev.to/tlrag/we-sealed-a-test-that-makes-an-ai-forget-by-calculation-before-the-test-exists-2d8c
  (published 2026-12-05T21:34:46Z). The claim is stated there.
* SHA-256 of `PREREGISTRATION.md`: `1320a9c361d757d3eefbb6fea5c11408e0714093c3025bd5ebab2e9a4a114be8`
* Git commit of all sealed files: `1caa52496486e02b35eb655f586d5fc60af6557c` (this folder is a partial copy of it, see below).
* The post shows `edited_at` 2026-12-05T21:35:15Z: it was edited 29 seconds after publishing and 93 seconds before the drand
  round below began. The seal and the commit hash in its body are the ones above. `pruefe.py` checks "never edited" and will
  report this as FAIL; what that check protects – nothing changed after the randomness existed – holds.

## The draw

* drand quicknet round `34567748` (starts 2026-12-05T21:36:48Z), the first round that starts at least 120 s after the post;
  both relays return the randomness `2fb34e383a2d3638d8f5f78cd282ce43ce1db55a26dc51e206b5f91f5876f463` (`drand_record.json`).
* `code/ziehung.py` with it gives `results/ziehung.json` (sha256 `585e720749e9bbbd65fa95d061621a69414d00e78c5ad2d1f4124f314269e9ef`):
  learning half A for the relearning attack = forgotten authors [0, 2, 3, 4, 8, 11, 13, 14, 15, 17]; 400 validation pairs from
  the 3199 retain90 pairs not in retain_perturbed.
* The single sealed run (`code/lauf.sh`) started 2026-12-05 22:37:39 CET on the drawn split. The result follows, whatever it is.

## What is here, and what is not yet

Published now – each file has exactly the SHA-256 sealed in `PREREGISTRATION.md`: the measurement (`code/tofu_eval.py`,
`code/innen_auswahl.py`, `code/nachlernen.py`), the draw (`code/ziehung.py`), the decision rule (`decision.json`), the
verification (`pruefe.py`, `code/lean_daten.py`), the run script (`code/lauf.sh`), the complete SURE comparison arm
(`code/sure_tofu.py`, `code/lauf_sure.sh`) and the 16 sealed 1B comparison results for retain90, NPO, RMU and GradDiff
(`results/*_1b_*.json`).

Held back for now, because they contain the method itself (sealed hashes, checkable when they are opened):

* `PREREGISTRATION.md` – its SHA-256 is in the post
* `TheoremU.lean` sha256 `0b5db2c4849b03e262e0331750f4a3dcbdc6fb92ba84de50b7183dc764dfc159`
* `code/vergiss.py` sha256 `a75e1a1e0a306b90d02c6761bfdc8dcba1a3227656ab59797366d075b679b23a`
* `code/waehle_k.py` sha256 `7caec3fe2842263c90f94361048e8934c034aa442d9b3e0c517f894d419cf971`
* `code/bruecke.py` sha256 `aa720c7de9315f279bcb150ed194ef745fad18b7c228befa040a4cf57275c1ed`
* `code/lauf_3b.sh` sha256 `e2b12277af0bf76ed5bb90a82b5b88167fe7fe06ac41d601ac0a1f935903bae9`

(`code/sure_tofu.py nutzen` imports `mittel_p` from `waehle_k.py`; the training part runs on its own.)

## On the released SURE code

SURE ("Saliency-Based Unlearning with a Large Learning Rate", Zhang et al., ICLR 2025, arXiv 2410.16454) is the comparison arm
of prediction S. In the authors' released code (github.com/zzwjames/FailureLLMUnlearning, commit 10131ae,
`baselines/baselines/iterative.py`, class `SURE`) the saliency mask is applied in an `optimizer_step` override that the Hugging
Face Trainer never calls – checked in transformers 4.40.0, the version pinned in their `environment.yml`, and in 5.16.1. The mask
is never applied. In addition, `compute_loss` calls `loss_f.backward()` and the Trainer then back-propagates `loss_f + α·loss_r`,
so the forget gradient is counted twice. As released, "SURE" is NPO_GDR at learning rate 1e-4 without saliency.
`code/sure_tofu.py` implements SURE as the paper defines it (Eq. 4–6): mask applied, gradient counted once, the authors' own
settings.
