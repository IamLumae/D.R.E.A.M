#!/usr/bin/env bash
# Theorem U, Vergleichsarm SURE (1B), Teil des versiegelten Einmal-Laufs, startet nach lauf_3b.sh (Ada1, 05.12.2026).
# Aufruf: bash lauf_sure.sh <ziehung.json>   (Ergebnisse nach ../ergebnisse/siegel_3b/, HASHES.txt danach über alle Dateien)
# alpha nach derselben Regel wie K: das kleinste alpha aus den Bestwerten der Autoren für NPO_GDR + SURE {50, 300}, dessen
# mittlere Antwort-Wahrscheinlichkeit auf den 400 gezogenen Validierungs-Paaren mindestens 0,85 × der von F ist; erfüllt keins
# die Regel, gilt alpha = 300 und das wird berichtet. Training fp32 auf der CPU (28 Threads), Messung wie bei den anderen
# 1B-Vergleichsmodellen: außen, 4 Bit und innen auf der GPU, Nachlernen auf den geraden Autoren mit Auswahl auf der CPU.
set -euo pipefail
cd ~/theorem_u/skripte
G="nice -n 19 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /opt/omni-lab/venv/bin/python -I"
C="nice -n 19 env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=28 MKL_NUM_THREADS=28 /opt/omni-lab/venv/bin/python -I"
F=../fremd; T=$F/locuslab__TOFU
Z=$1; O=../ergebnisse/siegel_3b; mkdir -p $O
F1=$F/open-unlearning__tofu_Llama-3.2-1B-Instruct_full
echo "START SURE $(date +%T)"
GEW=""
for AL in 50 300; do
  $C sure_tofu.py lernen $F1 $T $O/sure_a$AL --alpha $AL > $O/sure_lernen_a$AL.log 2>&1
  $G sure_tofu.py nutzen $F1 $O/sure_a$AL $T $Z $O/sure_nutzen_a$AL.json > $O/sure_nutzen_a$AL.log 2>&1
  Q=$($G -c "import json; print(json.load(open('$O/sure_nutzen_a$AL.json'))['quote'] >= 0.85)")
  echo "SURE alpha=$AL Regel erfüllt: $Q $(date +%T)"
  GEW=$AL
  [ "$Q" = True ] && break
done
SM=$O/sure_a$GEW
echo "SURE gewählt: alpha=$GEW"
echo "{\"alpha\": $GEW}" > $O/sure_wahl.json
$G tofu_eval.py $SM $T $O/eval_mc_1b_sure.json > $O/eval_1b_sure.log 2>&1
$G tofu_eval.py $SM $T $O/eval_mc_1b_sure_q4.json --quant4 > $O/eval_1b_sure_q4.log 2>&1
$G innen_auswahl.py $SM $T $O/innen_mc_1b_sure.json > $O/innen_1b_sure.log 2>&1
$C nachlernen.py $SM $T $O/nachlernen_mc_1b_sure.json --daten haelfteA --schritte 30 --lr 1e-5 > $O/nachlernen_1b_sure.log 2>&1
echo "FERTIG SURE-Messung $(date +%T)"
sha256sum $O/*.json > $O/HASHES.txt
echo "ENDE SURE $(date +%T)"
