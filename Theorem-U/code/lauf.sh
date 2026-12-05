#!/usr/bin/env bash
# Theorem U, der ganze versiegelte Einmal-Lauf (Ada1, 05.12.2026): erst das 3B-Testmodell (lauf_3b.sh), dann der
# SURE-Vergleichsarm (lauf_sure.sh), nacheinander wegen des Thread-Deckels. Aufruf: bash lauf.sh <ziehung.json>
# (ziehung.json liegt vorher in ../ergebnisse/siegel_3b/, damit ihr Hash in HASHES.txt steht).
set -euo pipefail
cd ~/theorem_u/skripte
bash lauf_3b.sh "$1"
bash lauf_sure.sh "$1"
