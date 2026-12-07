"""Schneidet Teil A (die Methode) aus einer Theorem-U-Lean-Datei. Regel (auch im README):
1. Kopf: die Zeilen ab "Teil A (ohne Messung" bis vor die nächste Leerzeile, samt dieser Leerzeile.
2. Alles von "section TeilA" bis "end TeilA" einschließlich.
3. Alles von "/-! ## Gegenprobe des Instruments: Ohne" bis "end Gegenprobe" einschließlich.
An jeder Schnittstelle steht eine Zeile "[Teil A zurückgehalten …]" im Zeilenende der Quelle. Sonst bleibt jedes Byte gleich.
usage: python -I teil_b.py <ein.lean> <aus.lean>"""
import sys
from pathlib import Path

CR = chr(13)
MARKE = "[Teil A zurückgehalten, bis die Methode geöffnet wird.]"
BLOECKE = (("section TeilA", "end TeilA"), ("/-! ## Gegenprobe des Instruments: Ohne", "end Gegenprobe"))

zeilen = Path(sys.argv[1]).read_bytes().decode("utf-8").split("\n")
aus, i, schnitte = [], 0, 0
while i < len(zeilen):
    z = zeilen[i]
    cr = CR if z.endswith(CR) else ""  # die versiegelten Dateien haben CRLF
    if z.startswith("Teil A (ohne Messung"):
        while zeilen[i].strip():
            i += 1
        aus += [MARKE + cr, cr]
        schnitte += 1
    else:
        for anfang, ende in BLOECKE:
            if z.startswith(anfang):
                while not zeilen[i].startswith(ende):
                    i += 1
                aus.append("-- " + MARKE + cr)
                schnitte += 1
                break
        else:
            aus.append(z)
    i += 1
if schnitte != 3:
    sys.exit(f"FEHLER: {schnitte} statt 3 Schnitte")
Path(sys.argv[2]).write_bytes("\n".join(aus).encode("utf-8"))
print(f"{sys.argv[2]}: {len(zeilen)} -> {len(aus)} Zeilen, 3 Schnitte")
