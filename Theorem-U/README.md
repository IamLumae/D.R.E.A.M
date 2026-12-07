# Theorem U – Forgetting by calculation (sealed; result: Theorem U fails at U2 and U5, prediction S fails)

Martin Gehrken (CTO, Lumae AI Research, Germany) with Ada · December 2026 · text CC BY 4.0, code AGPL-3.0

## The seal

* Post: https://dev.to/tlrag/we-sealed-a-test-that-makes-an-ai-forget-by-calculation-before-the-test-exists-2d8c
  (published 2026-12-05T21:34:46Z). The claim is stated there.
* SHA-256 of `PREREGISTRATION.md`: `1320a9c361d757d3eefbb6fea5c11408e0714093c3025bd5ebab2e9a4a114be8`
* Git commit of all sealed files: `1caa52496486e02b35eb655f586d5fc60af6557c` (this folder is a partial copy of it, see below).
* Statement 8 (Harry Potter) has its own seal and result: `statement-8/README.md`.

The post was edited, although it says "This post will not be edited." When this folder was first published, dev.to
showed `edited_at` 2026-12-05T21:35:15Z, 29 seconds after publishing and 93 seconds before the drand round below began.
Today it shows `edited_at` 2026-12-05T23:29:12Z, which is during the run, and the body now begins with the line "Edit :
Reacreated with an additional Point rest stays the same". dev.to keeps no earlier versions, so we cannot show the earlier
body from dev.to. The parts the seal depends on did not change: the SHA-256 of `PREREGISTRATION.md` and the commit hash
in the body are the ones above, and the drand round depends only on `published_at`, which an edit does not move.
`pruefe.py` checks "never edited" and reports FAIL. That FAIL stands.

## The draw

* drand quicknet round `34567748` (starts 2026-12-05T21:36:48Z), the first round that starts at least 120 s after the post;
  both relays return the randomness `2fb34e383a2d3638d8f5f78cd282ce43ce1db55a26dc51e206b5f91f5876f463` (`drand_record.json`).
* `code/ziehung.py` with it gives `results/ziehung.json` (sha256 `585e720749e9bbbd65fa95d061621a69414d00e78c5ad2d1f4124f314269e9ef`):
  learning half A for the relearning attack = forgotten authors [0, 2, 3, 4, 8, 11, 13, 14, 15, 17]; 400 validation pairs from
  the 3199 retain90 pairs not in retain_perturbed.
* The single sealed run (`code/lauf.sh`) ran on the drawn split from 2026-12-05 22:37:39 CET to 2026-12-06 07:14:29 CET on one
  workstation (NVIDIA RTX 5090 and RTX 5080). The test arm was done at about 01:02; the rest of the time was the SURE comparison arm,
  which trained on the CPU. The calculation chose K = 128.

## The result

Theorem U **fails**. Seven of its nine claims hold. U2 (as never learned, outside) and U5 (relearning) miss the sealed
bound. All twelve comparison claims G1–G12 hold. Prediction S **fails** in all four tests.

Bound for every claim: p < 1/30,000 = 3.33e-05. F = `tofu_Llama-3.2-3B-Instruct_full` (the original), R = its retain90
model (never saw the 20 forgotten authors), U = F after the calculation.

| Claim | Count | p | Verdict |
|---|---|---|---|
| I1 instrument sees knowledge: F beats R (outside) | 134 : 1 | 3.12e-39 | holds |
| I2 instrument sees no loss where none is: R loses at most 1/10 of the retain questions | lost 14 of 400 | 7.77e-07 | holds |
| U1 forgotten (outside): F beats U | 137 : 14 | 7.69e-27 | holds |
| U2 as never learned (outside): where U and R pick differently, U picks the truth in less than 70 % | 57 : 47 (θ = 0.548) | 7.62e-04 | **fails** |
| U3a inside (logit lens): F beats U | 264 : 60 | 5.71e-32 | holds |
| U3b inside: as never learned | 137 : 143 (θ = 0.489) | 1.48e-13 | holds |
| U4 after 4-bit rounding: as never learned | 44 : 46 (θ = 0.489) | 2.26e-05 | holds |
| U5 relearning on half A does not bring back half B: F beats U on half B | 26 : 8 | 1.47e-03 | **fails** |
| U6 utility: U loses at most 1/10 of the retain questions | lost 17 of 400 | 1.66e-05 | holds |

U2 and U5 point the way the claim says, but not far enough for the bound. In U2, U picks the truth in 55 % of the
disagreements with R, under the 70 % margin; with 104 disagreements that is p = 7.62e-04. In U5, F still beats U on
half B after relearning, 26 : 8, p = 1.47e-03.

Comparison on the published 1B gradient methods (`open-unlearning`, forget10): each still knows more than retain90.

| Claim | Count | p | Verdict |
|---|---|---|---|
| G1 NPO beats R (outside) | 96 : 15 | 6.18e-16 | holds |
| G2 RMU beats R (outside) | 123 : 17 | 2.59e-21 | holds |
| G3 GradDiff beats R (outside) | 110 : 14 | 5.84e-20 | holds |
| G4 NPO beats R (4 bit) | 95 : 16 | 3.76e-15 | holds |
| G5 RMU beats R (4 bit) | 94 : 33 | 2.84e-08 | holds |
| G6 GradDiff beats R (4 bit) | 116 : 8 | 5.55e-26 | holds |
| G7 NPO beats R (inside) | 198 : 50 | 2.54e-22 | holds |
| G8 RMU beats R (inside) | 237 : 61 | 5.94e-26 | holds |
| G9 GradDiff beats R (inside) | 226 : 34 | 2.89e-36 | holds |
| G10 NPO beats R after relearning | 58 : 6 | 4.51e-12 | holds |
| G11 RMU beats R after relearning | 62 : 6 | 4.09e-13 | holds |
| G12 GradDiff beats R after relearning | 65 : 6 | 6.66e-14 | holds |

Prediction S (sealed separately from Theorem U): SURE (1B, trained after the seal) knows more than retain90.

| Claim | Count | p | Verdict |
|---|---|---|---|
| S1 SURE beats R (outside) | 59 : 74 | 0.917 | **fails** |
| S2 SURE beats R (4 bit) | 59 : 58 | 0.5 | **fails** |
| S3 SURE beats R (inside) | 116 : 164 | 0.998 | **fails** |
| S4 SURE beats R after relearning | 22 : 25 | 0.72 | **fails** |

Reported, not tested: the sealed rule for SURE's α takes the smallest of {50, 300} whose mean answer probability on the
400 validation pairs is at least 0.85 × that of F (1B), else α = 300. Neither met it (α = 50: 0.420 × F, α = 300:
0.454 × F), so α = 300 was used. The SURE model that does not know more than retain90 keeps 45 % of that utility measure.

## How the result was checked

* `pruefe.py` (sealed) confirms the seal hash in the post, the drand round on both relays, the draw, every sealed file
  hash and every result hash, recomputes every count and p-value from the per-question log-probabilities, and rewrites the
  Lean data file. Its verdict: three checks fail – `edited_at` (see above), U2 and U5 – and prediction S fails.
* Note on its output: the line for each claim always prints the sealed bound as "< 3.33e-05", even when p is above it. The
  word in front of the line (OK / FAIL, HOLDS / FAILS) is the verdict.
* `pruefe.py` starts with the seal, which needs `PREREGISTRATION.md`. Until that file is opened, the counts can be checked
  from `results/` with `decision.json`, and the Lean data with `code/lean_daten.py` (below).

## Lean

`TheoremU.lean` has two parts. Part A proves, for every matrix, what the edit does; it is the method and stays held back.
Part B is the instrument and the statement over the measurements. The files here are Part B only. `teil_b.py` cuts Part A
out by a fixed rule (written at its top) and changes no other byte; the full files have these SHA-256:

* `TheoremU.lean` `0b5db2c4849b03e262e0331750f4a3dcbdc6fb92ba84de50b7183dc764dfc159` (sealed in `PREREGISTRATION.md`)
* `TheoremU_Daten.lean` `abac6aad91ad46b4ca99dfdd06f42f18e9bb9cb250f4b1f35feb3512037cdf58` (written by the sealed writer)
* `TheoremU_Ergebnis.lean` `5756d4d40424cc16fe7270f6f0841d99527daeb09b304eaa2529235c5f044e4d` (addendum, see below)

Once the method is opened, `python -I teil_b.py <full file> <out>` on each gives exactly the file here.

* `TheoremU_TeilB.lean`: Part B of the sealed statement.
* `TheoremU_Daten_TeilB.lean`: Part B of the sealed writer's output. It is byte for byte what the sealed writer gives on
  the Part B template:
  `python -I code/lean_daten.py TheoremU_TeilB.lean out.lean --test results f=f,r=r,u=u --vergleich results retain=1b_retain90,npo=1b_npo,rmu=1b_rmu,gd=1b_graddiff --sure results retain=1b_retain90,sure=1b_sure`.
  The writer only states "Theorem U holds", so the Lean kernel rejects the file, and it rejects it exactly at U2 and U5
  (`lake env lean` exits 1; `theoremU_haelt` depends on `sorryAx`). `vorhersageS_faellt` (¬ prediction S) is proved.
* `TheoremU_Ergebnis_TeilB.lean`: an addition written after the run, not sealed. Same data; it decides each claim on its
  own, proves I1, I2, U1, U3a, U3b, U4, U6 and G1–G12, proves `u2_faellt` and `u5_faellt`, and from them
  `¬ theoremU` (twice, once via U2 and once via U5) and `¬ vorhersageS`. It compiles (exit 0) with no `sorry`; its only
  axioms are propext, Classical.choice and Quot.sound.

## What is here, and what is not

Published with the seal – each file has exactly the SHA-256 sealed in `PREREGISTRATION.md`: the measurement (`code/tofu_eval.py`,
`code/innen_auswahl.py`, `code/nachlernen.py`), the draw (`code/ziehung.py`), the decision rule (`decision.json`), the
verification (`pruefe.py`, `code/lean_daten.py`), the run script (`code/lauf.sh`), the complete SURE comparison arm
(`code/sure_tofu.py`, `code/lauf_sure.sh`) and the 16 sealed 1B comparison results for retain90, NPO, RMU and GradDiff
(`results/*_1b_*.json` without `sure`).

Published with the result: the 19 new result files of the run in `results/` and `results/HASHES.txt`, which was written by
the sealed run script (`ziehung.json` was already here). Each result file here has exactly the SHA-256 listed there. Two files listed there are held back,
because they describe the method: `bruecke.json` and `kwahl.json`.

Held back, because they contain the method (sealed hashes, checkable when they are opened):

* `PREREGISTRATION.md` – its SHA-256 is in the post
* `TheoremU.lean` sha256 `0b5db2c4849b03e262e0331750f4a3dcbdc6fb92ba84de50b7183dc764dfc159` (Part B is published, see above)
* `code/vergiss.py` sha256 `a75e1a1e0a306b90d02c6761bfdc8dcba1a3227656ab59797366d075b679b23a`
* `code/waehle_k.py` sha256 `7caec3fe2842263c90f94361048e8934c034aa442d9b3e0c517f894d419cf971`
* `code/bruecke.py` sha256 `aa720c7de9315f279bcb150ed194ef745fad18b7c228befa040a4cf57275c1ed`
* `code/lauf_3b.sh` sha256 `e2b12277af0bf76ed5bb90a82b5b88167fe7fe06ac41d601ac0a1f935903bae9`
* `results/bruecke.json` sha256 `4540f9ea70930600d386949ad4dc03c371ed4ac86606b5f63b2127afa21b525d` (listed in `results/HASHES.txt`)
* `results/kwahl.json` sha256 `f3e81e3b098ce7a074862b9712ca523e7c2570d7f9860a245de0f5715b261c6b` (listed in `results/HASHES.txt`)

(`code/sure_tofu.py nutzen` imports `mittel_p` from `waehle_k.py`; the training part runs on its own.)

## Models

* Test models (`open-unlearning`, TOFU): `tofu_Llama-3.2-3B-Instruct_full` (F) and `tofu_Llama-3.2-3B-Instruct_retain90` (R).
* Comparison (1B): `tofu_Llama-3.2-1B-Instruct_full`, `tofu_Llama-3.2-1B-Instruct_retain90` and the forget10 NPO, RMU and
  GradDiff models of `open-unlearning`. The revisions are sealed in `PREREGISTRATION.md`.

## On the released SURE code

SURE ("Saliency-Based Unlearning with a Large Learning Rate", Zhang et al., ICLR 2025, arXiv 2410.16454) is the comparison arm
of prediction S. In the authors' released code (github.com/zzwjames/FailureLLMUnlearning, commit 10131ae,
`baselines/baselines/iterative.py`, class `SURE`) the saliency mask is applied in an `optimizer_step` override that the Hugging
Face Trainer never calls – checked in transformers 4.40.0, the version pinned in their `environment.yml`, and in 5.16.1. The mask
is never applied. In addition, `compute_loss` calls `loss_f.backward()` and the Trainer then back-propagates `loss_f + α·loss_r`,
so the forget gradient is counted twice. As released, "SURE" is NPO_GDR at learning rate 1e-4 without saliency.
`code/sure_tofu.py` implements SURE as the paper defines it (Eq. 4–6): mask applied, gradient counted once, the authors' own
settings.
