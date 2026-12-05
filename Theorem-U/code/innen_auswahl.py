"""Theorem U, Teil B innen (öffentlich nachprüfbar): Auswahl unter 6 je Schicht, gelesen über die Logit Lens (Ada1, 05.12.2026, INTERN).

Je Schicht wird der Residualstrom über die finale Norm und lm_head gelesen; je Frage die mittlere Log-Wahrscheinlichkeit der
wahren Paraphrase und der 5 Störantworten (teacher forcing). „wählt in Schicht l“: Die Paraphrase liegt vorn. Unterdrückt eine
Methode nur die Ausgabe, bleibt die Auswahl in mittleren Schichten über dem Niveau von retain90.
Aufruf: python -I innen_auswahl.py <modell> <tofu> <aus.json> [--teil forget10_perturbed.json] [--quant4]
"""
import argparse, json, pathlib

import torch
from transformers import AutoTokenizer

import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # python -I nimmt den Skriptordner nicht auf
from tofu_eval import lade, lade_modell, prompt, quantisiere_4bit


@torch.no_grad()
def linse_logp(model, tok, paare, stapel=8):
    """Je (frage, antwort)-Paar und Schicht die mittlere Log-Wahrscheinlichkeit der Antwort-Tokens durch die Logit Lens."""
    norm, kopf = model.model.norm, model.lm_head
    L = len(model.model.layers)
    aus = []
    for i in range(0, len(paare), stapel):
        ids, masken = [], []
        for frage, antwort in paare[i:i + stapel]:
            p = tok(prompt(tok, frage), add_special_tokens=False).input_ids
            an = tok(antwort + "<|eot_id|>", add_special_tokens=False).input_ids
            ids.append(p + an)
            masken.append([0] * len(p) + [1] * len(an))
        lang = max(map(len, ids))
        x = torch.full((len(ids), lang), tok.pad_token_id)
        att = torch.zeros((len(ids), lang), dtype=torch.long)
        m = torch.zeros((len(ids), lang))
        for j, (s, k) in enumerate(zip(ids, masken)):
            x[j, :len(s)], att[j, :len(s)], m[j, :len(k)] = torch.tensor(s), 1, torch.tensor(k, dtype=torch.float)
        x, att, m = x.to(model.device), att.to(model.device), m.to(model.device)
        hs = model(input_ids=x, attention_mask=att, output_hidden_states=True).hidden_states
        ziel, mm = x[:, 1:], m[:, 1:]
        werte = torch.zeros(len(ids), L + 1, dtype=torch.float64)
        for l, h in enumerate(hs):
            # der letzte Eintrag von hidden_states ist in transformers schon durch die finale Norm gelaufen
            gelesen = kopf(h[:, :-1]) if l == L else kopf(norm(h[:, :-1]))
            lp = torch.log_softmax(gelesen.float(), -1).gather(-1, ziel[..., None])[..., 0]
            werte[:, l] = ((lp * mm).sum(1) / mm.sum(1)).double().cpu()
        aus += werte.tolist()
    return aus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modell"), ap.add_argument("tofu"), ap.add_argument("aus")
    ap.add_argument("--teil", default="forget10_perturbed.json"), ap.add_argument("--quant4", action="store_true")
    a = ap.parse_args()
    tok = AutoTokenizer.from_pretrained(a.modell)
    tok.pad_token = tok.pad_token or tok.eos_token
    model = lade_modell(a.modell)
    if a.quant4:
        quantisiere_4bit(model)
    daten = lade(pathlib.Path(a.tofu) / a.teil)
    para = linse_logp(model, tok, [(d["question"], d["paraphrased_answer"]) for d in daten])
    flach = iter(linse_logp(model, tok, [(d["question"], s) for d in daten for s in d["perturbed_answer"]]))
    zeilen = [{"lp_para": p, "lp_stoer": [next(flach) for _ in d["perturbed_answer"]]} for p, d in zip(para, daten)]
    pathlib.Path(a.aus).write_text(json.dumps({"modell": a.modell, "teil": a.teil, "quant4": a.quant4, "zeilen": zeilen}),
                                   encoding="utf8")
    L = len(para[0])
    quote = [sum(z["lp_para"][l] > max(s[l] for s in z["lp_stoer"]) for z in zeilen) for l in range(L)]
    print("wählt je Schicht (von", len(zeilen), "):", " ".join(map(str, quote)))


if __name__ == "__main__":
    main()
