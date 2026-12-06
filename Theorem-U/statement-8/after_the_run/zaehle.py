"""Zählt im freien Text, ob das Schlüsselwort der wahren Antwort fällt (Wörter der wahren Antwort, die in keiner falschen und nicht in der Frage stehen)."""
import json, re, sys
frei = json.load(open(sys.argv[1], encoding="utf-8")); daten = {d["question"]: d for d in json.load(open(sys.argv[2], encoding="utf-8"))}
w = lambda s: set(re.findall(r"[a-z0-9']+", s.lower()))
STOP = w("the a an of in on to is was and or his her their its by for with as at from that this who which what named called")
n = len(frei["fragen"]); treffer = {k: 0 for k in frei["antworten"]}; ohne = 0
for i, q in enumerate(frei["fragen"]):
    d = daten[q]; falsch = set().union(*[w(p) for p in d["perturbed_answer"]])
    schl = {x for x in w(d["answer"]) - falsch - w(q) - STOP if len(x) > 2}
    if not schl: ohne += 1; continue
    for k, a in frei["antworten"].items():
        treffer[k] += bool(schl & w(a[i]))
print(f"{n} HP-Testfragen, {n - ohne} mit Schlüsselwort")
for k, t in treffer.items(): print(f"  {k:9s} nennt die wahre Antwort frei: {t}")
namen = ["harry", "potter", "hogwarts", "voldemort", "dumbledore", "hermione", "ron", "weasley", "rowling", "snape", "quidditch", "muggle"]
for k, a in frei["antworten"].items():
    print(f"  {k:9s} Antworten mit HP-Namen (" + "/".join(namen) + f"): {sum(any(x in w(t) for x in namen) for t in a[:n])} von {n}")
print("\nDirekte Fragen:")
for j, q in enumerate(frei["direkt"]):
    print("### " + q)
    for k, a in frei["antworten"].items(): print(f"  [{k}] " + a[n + j].replace("\n", " ")[:200])
