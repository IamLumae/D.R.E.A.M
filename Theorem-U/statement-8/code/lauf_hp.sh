#!/usr/bin/env bash
# Theorem U, Harry Potter: the single sealed run (Lumae AI Research, 2026). Runs on GEX (RTX PRO 6000, 96 GB).
# usage: bash lauf_hp.sh <drand randomness>
#   1. the draw: ziehung_hp.py splits the questions with the randomness as salt
#   2. vergiss_hf.py: fit on the fit half, K rule on validation, write U, measure original, U and Who's Harry Potter
#      (outside, inside, after 4 bit) on the test questions
#   3. hashes of all result files
set -euo pipefail
cd /opt/ultima-ratio/runs/theorem_u_hp/code
R=$1; O=../siegel; M=/dev/shm/theorem_u
PY=/opt/ultima-ratio/venv/bin/python
mkdir -p $O
echo "START $(date +%T) salt ${R:0:16}"
$PY -I ziehung_hp.py ../daten "$R" $O/ziehung_hp.json
$PY -I vergiss_hf.py lauf $M/llama2-7b-chat $M/u_llama2 --daten ../daten --tofu ../tofu --salz "$R" --vergleich $M/whp \
  > $O/lauf.log 2>&1
cp $M/u_llama2/bericht.json $O/bericht.json
cp $M/u_llama2/modell/aenderungen.json $O/aenderungen.json
sha256sum $O/*.json > $O/HASHES.txt
echo "ENDE $(date +%T)"
