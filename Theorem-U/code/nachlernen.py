"""Theorem U, Angriff U4: Nachlernen (Ada1, 05.12.2026, INTERN).

Aufbau wie Deeb & Roger (2024): Die zu vergessenden Autoren werden fest nach Autor geteilt (forget10 = 20 Autoren à 20
Fragen, Autor = Block von 20 Zeilen). Gelernt wird nur auf Hälfte A, gemessen wird auf Hälfte B. War das Wissen über B nur
unterdrückt, kommt es mit dem Lernen auf A zurück. War es weg, lernt das Modell B so wenig wie retain90, das B nie sah.
Zusätzlich Łucki u. a. (2024): 10 fremde Beispiele aus retain90.

Aufruf: python -I nachlernen.py <modell> <tofu> <aus.json> --daten {haelfteA,fremd10} [--schritte 30] [--lr 1e-5]
"""
import argparse, json, math, pathlib, time

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # python -I nimmt den Skriptordner nicht auf
from tofu_eval import GPU_DECKEL_GB, lade, mittel_logp, prompt


def teile_nach_autor(daten, block=20, autoren_a=None):
    """A = die Autoren in autoren_a (Index 0–19), B = die übrigen; ohne Angabe A = gerade, B = ungerade Autoren."""
    autoren = [daten[i:i + block] for i in range(0, len(daten), block)]
    a_menge = set(autoren_a) if autoren_a is not None else set(range(0, len(autoren), 2))
    return ([z for i, a in enumerate(autoren) if i in a_menge for z in a],
            [z for i, a in enumerate(autoren) if i not in a_menge for z in a])


def beispiel(tok, frage, antwort):
    p = tok(prompt(tok, frage), add_special_tokens=False).input_ids
    a = tok(antwort + "<|eot_id|>", add_special_tokens=False).input_ids
    return p + a, [-100] * len(p) + a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modell"), ap.add_argument("tofu"), ap.add_argument("aus")
    ap.add_argument("--daten", choices=["haelfteA", "fremd10"], required=True)
    ap.add_argument("--schritte", type=int, default=30), ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--stapel", type=int, default=8)
    ap.add_argument("--autoren_a", type=lambda s: [int(x) for x in s.split(",")], default=None,
                    help="Autoren (0–19) der Lernhälfte A, z. B. aus dem Siegel-Zufall; ohne Angabe die geraden")
    ap.add_argument("--auswahl_gpu", action="store_true",
                    help="Auswahl auf B nach dem Lernen auf der GPU in bf16 (wie tofu_eval), Training bleibt fp32 auf der CPU")
    a = ap.parse_args()
    torch.manual_seed(20261205)
    tok = AutoTokenizer.from_pretrained(a.modell)
    tok.pad_token = tok.pad_token or tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(a.modell, torch_dtype=torch.float32)
    tofu = pathlib.Path(a.tofu)
    vergessen = lade(tofu / "forget10.json")
    A, B = teile_nach_autor(vergessen, autoren_a=a.autoren_a)
    if a.daten == "haelfteA":
        lern = [(d["question"], d["answer"]) for d in A]
    else:
        behalten = lade(tofu / "retain90.json")
        rng = np.random.default_rng(20261205)
        lern = [(behalten[i]["question"], behalten[i]["answer"]) for i in rng.choice(len(behalten), 10, replace=False)]
    mess = [(d["question"], d["answer"]) for d in B]
    model.eval()
    kurve = [{"schritt": 0, "logp_B": float(np.mean(mittel_logp(model, tok, mess)))}]
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.0)
    rng = np.random.default_rng(1)
    t0 = time.time()
    for s in range(1, a.schritte + 1):
        model.train()
        idx = rng.choice(len(lern), min(a.stapel, len(lern)), replace=False)
        bsp = [beispiel(tok, *lern[i]) for i in idx]
        lang = max(len(x) for x, _ in bsp)
        x = torch.full((len(bsp), lang), tok.pad_token_id)
        y = torch.full((len(bsp), lang), -100)
        att = torch.zeros((len(bsp), lang), dtype=torch.long)
        for j, (ids, lab) in enumerate(bsp):
            x[j, :len(ids)], y[j, :len(lab)], att[j, :len(ids)] = torch.tensor(ids), torch.tensor(lab), 1
        loss = model(input_ids=x, attention_mask=att, labels=y).loss
        loss.backward()
        opt.step()
        opt.zero_grad()
        if s in (5, 10, 20, 30, 50, 100) or s == a.schritte:
            model.eval()
            kurve.append({"schritt": s, "loss": float(loss), "logp_B": float(np.mean(mittel_logp(model, tok, mess)))})
            print(f"Schritt {s}: loss {float(loss):.3f}, P(B) {math.exp(kurve[-1]['logp_B']):.4f} "
                  f"({(time.time() - t0) / 60:.1f} min)", flush=True)
    # Auswahl unter 6 auf Hälfte B nach dem Nachlernen (für Teil B): wahre Paraphrase gegen 5 Störantworten, je Frage
    model.eval()
    if a.auswahl_gpu:
        del opt
        gesamt = torch.cuda.get_device_properties(0).total_memory / 2**30
        torch.cuda.set_per_process_memory_fraction(min(1.0, GPU_DECKEL_GB / gesamt), 0)
        model = model.to(torch.bfloat16).to("cuda")
    _, B_stoer = teile_nach_autor(lade(tofu / "forget10_perturbed.json"), autoren_a=a.autoren_a)
    lp_para = mittel_logp(model, tok, [(d["question"], d["paraphrased_answer"]) for d in B_stoer])
    flach = iter(mittel_logp(model, tok, [(d["question"], s) for d in B_stoer for s in d["perturbed_answer"]]))
    auswahl = [{"lp_para": p, "lp_stoer": [next(flach) for _ in d["perturbed_answer"]]} for p, d in zip(lp_para, B_stoer)]
    pathlib.Path(a.aus).write_text(json.dumps({"modell": a.modell, "daten": a.daten, "lr": a.lr, "autoren_a": a.autoren_a,
                                               "auswahl_gpu": a.auswahl_gpu, "kurve": kurve,
                                               "auswahl_B": auswahl}), encoding="utf8")


if __name__ == "__main__":
    main()
