"""Satz 3, Regel R1 (Ada1, 03.12.2026). Welche Staaten das Modell mit einem einzigen Token benennen kann. Ohne Modell, nur der öffentliche
Tokenizer (Qwen/Qwen3.5-4B, Revision 851bf6e8, tokenizer.json sha256 5f9e4d49…).
Zugelassen ist ein Staat, wenn sein deutscher oder englischer Name (Wikidata) aus Buchstaben besteht, mindestens vier Buchstaben hat
und mit führendem Leerzeichen genau ein Token ist. Nur solche Namen kann der Leser als ganzes Wort drucken.
usage: python -I s3_laender.py <quelle.json> <tokenizer.json> <aus.json>
"""
import hashlib
import json
import sys

from tokenizers import Tokenizer

q = json.load(open(sys.argv[1], encoding="utf-8"))
tok = Tokenizer.from_file(sys.argv[2])
aus = {}
for land in q["staaten"]:
    e = q["bezeichnungen"][land]
    aus[land] = any(n and n.isalpha() and len(n) >= 4 and len(tok.encode(" " + n, add_special_tokens=False).ids) == 1
                    for n in (e["en"], e["de"]))
roh = json.dumps(dict(sorted(aus.items())), indent=0).encode("utf-8")
open(sys.argv[3], "wb").write(roh)
print(f"zugelassen {sum(aus.values())} von {len(aus)} Staaten | sha256 {hashlib.sha256(roh).hexdigest()}")
