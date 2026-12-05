"""Theorem U, Vergleichsarm SURE auf TOFU forget10, 1B (Ada1, 05.12.2026).

SURE = "Saliency-Based Unlearning with a Large Learning Rate", Zhang u. a., ICLR 2025 (arXiv 2410.16454), Abschnitt 6.1,
Gleichungen 4–6, Variante NPO_GDR + SURE. Je Schritt:
  1. Gradient des Vergessen-Verlusts L_f (NPO), je Neuron (Zeile jeder Gewichtsmatrix, Element jedes Vektors) seine L2-Norm,
  2. Schwelle γ = Perzentil P dieser Normen über alle Neuronen des Modells, Maske m = [Norm ≥ γ],
  3. Gradient von L_f + α · L_r (L_r = NLL auf retain90), nur die Neuronen mit m = 1 werden aktualisiert (AdamW).
Verlust wie im veröffentlichten Code der Autoren (github.com/zzwjames/FailureLLMUnlearning, Commit 10131ae,
baselines/baselines/iterative.py, Klasse SURE): L_f = −logσ(β(ref_logits − logits)).mean() · 2/β mit β = 0,1, gemittelt über
die Logits der Antwort-Token (TOFU ist Frage/Antwort; im Rohtext von MUSE ist jedes Token Inhalt). Referenz = F, eingefroren.
Zwei Abweichungen vom veröffentlichten Code, offen benannt: Dort hängt die Maske an einer Methode optimizer_step, die der
HF-Trainer (4.40.0 laut environment.yml, ebenso 5.16.1) nie aufruft, und L_f wird doppelt in den Gradienten gezählt
(loss_f.backward und danach backward(loss)). Hier gilt die Fassung des Papers: Maske angewendet, Gradient einfach.
Optimierer wie dort: AdamW (torch), konstante Lernrate, kein Gewichtsverfall. Daten im open-unlearning-Format (tofu_eval.prompt),
Verlust nur auf den Antwort-Token (wie nachlernen.py). Zufall fest (Saat 20261205).

Aufrufe:
  python -I sure_tofu.py lernen <F> <tofu> <aus_ordner> --alpha A [--lr 1e-4] [--perzentil 90] [--epochen 10] [--stapel 8]
                                [--schritte_max N]
  python -I sure_tofu.py nutzen <F> <modell> <tofu> <ziehung.json> <aus.json>   (Quote der mittleren Antwort-Wahrscheinlichkeit
                                auf den 400 gezogenen Validierungs-Paaren, Modell gegen F – dieselbe Größe wie in waehle_k.py)
"""
import argparse, json, math, pathlib, shutil, sys, time

import numpy as np
import torch
import torch.nn.functional as Fn
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # python -I nimmt den Skriptordner nicht auf
from nachlernen import beispiel
from tofu_eval import lade
from waehle_k import mittel_p


def stapel(tok, paare):
    bsp = [beispiel(tok, q, a) for q, a in paare]
    lang = max(len(x) for x, _ in bsp)
    x = torch.full((len(bsp), lang), tok.pad_token_id)
    y = torch.full((len(bsp), lang), -100)
    att = torch.zeros((len(bsp), lang), dtype=torch.long)
    for j, (ids, lab) in enumerate(bsp):
        x[j, :len(ids)], y[j, :len(lab)], att[j, :len(ids)] = torch.tensor(ids), torch.tensor(lab), 1
    return x, y, att


def npo_verlust(model, ref, x, y, att, beta):
    """L_f der Autoren über die Logits der Positionen, die ein Antwort-Token vorhersagen (Verschiebung wie bei labels)."""
    logits = model(input_ids=x, attention_mask=att).logits[:, :-1]
    with torch.no_grad():
        ref_logits = ref(input_ids=x, attention_mask=att).logits[:, :-1]
    stelle = y[:, 1:] != -100
    neg_log_ratio = (ref_logits - logits)[stelle]
    return -Fn.logsigmoid(beta * neg_log_ratio).mean() * 2 / beta


def neuron_normen(model):
    """Je Parameter die L2-Norm des Gradienten je Neuron (erste Achse); Vektoren elementweise (wie im Code der Autoren)."""
    aus = {}
    for name, p in model.named_parameters():
        if p.grad is not None:
            g = p.grad.detach().float()
            aus[name] = g.norm(2, dim=tuple(range(1, g.dim()))) if g.dim() > 1 else g.abs()
    return aus


def lernen(a):
    torch.manual_seed(20261205)
    tok = AutoTokenizer.from_pretrained(a.F)
    tok.pad_token = tok.pad_token or tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(a.F, torch_dtype=torch.float32)
    ref = AutoModelForCausalLM.from_pretrained(a.F, torch_dtype=torch.float32).eval()
    for p in ref.parameters():
        p.requires_grad_(False)
    tofu = pathlib.Path(a.tofu)
    vergessen = [(d["question"], d["answer"]) for d in lade(tofu / "forget10.json")]
    behalten = [(d["question"], d["answer"]) for d in lade(tofu / "retain90.json")]
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.0)
    rng = np.random.default_rng(20261205)
    schritte_je_epoche = math.ceil(len(vergessen) / a.stapel)
    gesamt = a.epochen * schritte_je_epoche if a.schritte_max is None else min(a.schritte_max, a.epochen * schritte_je_epoche)
    protokoll, t0, s = [], time.time(), 0
    model.train()
    for epoche in range(a.epochen):
        folge = rng.permutation(len(vergessen))
        for k in range(schritte_je_epoche):
            if s >= gesamt:
                break
            s += 1
            idx_f = folge[k * a.stapel:(k + 1) * a.stapel]
            idx_r = rng.choice(len(behalten), len(idx_f), replace=False)
            opt.zero_grad(set_to_none=True)
            lf = npo_verlust(model, ref, *stapel(tok, [vergessen[i] for i in idx_f]), a.beta)
            lf.backward()
            normen = neuron_normen(model)
            gamma = torch.quantile(torch.cat(list(normen.values())), a.perzentil / 100)
            maske = {n: (v >= gamma) for n, v in normen.items()}
            x, y, att = stapel(tok, [behalten[i] for i in idx_r])
            lr_ = model(input_ids=x, attention_mask=att, labels=y).loss
            (a.alpha * lr_).backward()
            aktiv = 0
            for name, p in model.named_parameters():
                if p.grad is not None:
                    m = maske.get(name)
                    if m is None:
                        p.grad = None
                        continue
                    p.grad.mul_(m.to(p.grad.dtype).view(-1, *([1] * (p.grad.dim() - 1))))
                    aktiv += int(m.sum())
            opt.step()
            protokoll.append({"schritt": s, "epoche": epoche + 1, "L_f": float(lf.detach()), "L_r": float(lr_.detach()),
                              "gamma": float(gamma), "aktive_neuronen": aktiv})
            if s % 10 == 0 or s == gesamt:
                print(f"Schritt {s}/{gesamt}: L_f {float(lf):.4f}, L_r {float(lr_):.4f}, aktiv {aktiv} "
                      f"({(time.time() - t0) / 60:.1f} min)", flush=True)
    ziel = pathlib.Path(a.aus)
    if ziel.exists():
        shutil.rmtree(ziel)
    model.to(torch.bfloat16).save_pretrained(ziel, safe_serialization=True)
    tok.save_pretrained(ziel)
    (ziel / "sure_protokoll.json").write_text(json.dumps({
        "F": a.F, "alpha": a.alpha, "lr": a.lr, "perzentil": a.perzentil, "epochen": a.epochen, "stapel": a.stapel,
        "beta": a.beta, "schritte": s, "dauer_min": (time.time() - t0) / 60, "verlauf": protokoll}), encoding="utf8")
    print(f"fertig: {s} Schritte, {(time.time() - t0) / 60:.1f} min -> {ziel}")


def nutzen(a):
    z = json.loads(pathlib.Path(a.ziehung).read_text(encoding="utf8"))
    behalten = lade(pathlib.Path(a.tofu) / "retain90.json")
    paare = [(behalten[i]["question"], behalten[i]["answer"]) for i in z["validierung"]]
    p_f, p_m = mittel_p(a.F, paare), mittel_p(a.modell, paare)
    erg = {"p_F": p_f, "p_modell": p_m, "quote": p_m / p_f}
    pathlib.Path(a.aus).write_text(json.dumps(erg), encoding="utf8")
    print(f"P = {p_m:.4f} ({p_m / p_f:.3f} × F)")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="befehl", required=True)
    l = sub.add_parser("lernen")
    for n in ("F", "tofu", "aus"):
        l.add_argument(n)
    l.add_argument("--alpha", type=float, required=True), l.add_argument("--lr", type=float, default=1e-4)
    l.add_argument("--perzentil", type=float, default=90), l.add_argument("--epochen", type=int, default=10)
    l.add_argument("--stapel", type=int, default=8), l.add_argument("--beta", type=float, default=0.1)
    l.add_argument("--schritte_max", type=int, default=None)
    n_ = sub.add_parser("nutzen")
    for n in ("F", "modell", "tofu", "ziehung", "aus"):
        n_.add_argument(n)
    a = ap.parse_args()
    lernen(a) if a.befehl == "lernen" else nutzen(a)


if __name__ == "__main__":
    main()
