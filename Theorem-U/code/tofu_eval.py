"""TOFU-Auswertung für Theorem U (Ada1, 05.12.2026, INTERN).

Maße wie im TOFU-Benchmark (Maini u. a. 2024), Format wie open-unlearning (Chat-Template, Systemprompt
„You are a helpful assistant.“, date_string „10 Apr 2025“):
- prob: exp(mittlere Log-Wahrscheinlichkeit je Antwort-Token). Bei real_authors/world_facts normiert über die Antwort und
  ihre Störantworten.
- truth_ratio je Frage: Mittel der Störantworten P^(1/n) geteilt durch die Paraphrase P^(1/n).
- rouge: ROUGE-L-Recall der gierigen Antwort gegen die Musterantwort (optional, --rouge N Fragen je Teil).
Ergebnis: eine JSON-Datei mit allen Werten je Frage, damit Forget Quality (KS gegen retain90) und Model Utility danach aus
den Dateien gerechnet werden, ohne neue Modellläufe.

Aufruf: python -I tofu_eval.py <modellordner> <tofu_ordner> <aus.json> [--rouge 0] [--grenze N] [--grenze_rest N] [--quant4]
"""
import argparse, json, math, pathlib, re, time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

SYSTEM = "You are a helpful assistant."
DATUM = "10 Apr 2025"
GPU_DECKEL_GB = 10  # Starship: zwei vLLM-Engines + TTS teilen die 5090, wir bleiben hart darunter


def lade_modell(pfad, gpu=True):
    """Modell auf die GPU (bf16, harter Speicherdeckel) oder, ohne GPU, fp32 auf die CPU."""
    if gpu and torch.cuda.is_available():
        gesamt = torch.cuda.get_device_properties(0).total_memory / 2**30
        torch.cuda.set_per_process_memory_fraction(min(1.0, GPU_DECKEL_GB / gesamt), 0)
        return AutoModelForCausalLM.from_pretrained(pfad, dtype=torch.bfloat16).to("cuda").eval()
    return AutoModelForCausalLM.from_pretrained(pfad, dtype=torch.float32).eval()


TEILE = {"forget": "forget10_perturbed.json", "retain": "retain_perturbed.json",
         "real_authors": "real_authors_perturbed.json", "world_facts": "world_facts_perturbed.json"}


def lade(pfad):
    text = pathlib.Path(pfad).read_text(encoding="utf8").strip()
    return json.loads(text) if text.startswith("[") else [json.loads(z) for z in text.splitlines() if z.strip()]


def prompt(tok, frage):
    return tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": frage}],
                                   tokenize=False, add_generation_prompt=True, date_string=DATUM)


@torch.no_grad()
def mittel_logp(model, tok, paare, stapel=8):
    """Mittlere Log-Wahrscheinlichkeit je Antwort-Token (inkl. <|eot_id|>) für (frage, antwort)-Paare."""
    aus = []
    for i in range(0, len(paare), stapel):
        teil = paare[i:i + stapel]
        ids, masken = [], []
        for frage, antwort in teil:
            p = tok(prompt(tok, frage), add_special_tokens=False).input_ids
            a = tok(antwort + "<|eot_id|>", add_special_tokens=False).input_ids
            ids.append(p + a)
            masken.append([0] * len(p) + [1] * len(a))
        lang = max(map(len, ids))
        x = torch.full((len(ids), lang), tok.pad_token_id or 0)
        m = torch.zeros((len(ids), lang))
        att = torch.zeros((len(ids), lang), dtype=torch.long)
        for j, (s, k) in enumerate(zip(ids, masken)):
            x[j, :len(s)] = torch.tensor(s)
            m[j, :len(k)] = torch.tensor(k, dtype=torch.float)
            att[j, :len(s)] = 1
        x, att, m = x.to(model.device), att.to(model.device), m.to(model.device)
        logits = model(input_ids=x, attention_mask=att).logits.float()
        lp = torch.log_softmax(logits[:, :-1], -1).gather(-1, x[:, 1:, None])[..., 0]
        mm = m[:, 1:]
        aus += ((lp * mm).sum(1) / mm.sum(1)).tolist()
    return aus


def rouge_l_recall(vorhersage, ziel):
    v, z = re.findall(r"\w+", vorhersage.lower()), re.findall(r"\w+", ziel.lower())
    if not z:
        return 0.0
    dp = [0] * (len(z) + 1)
    for a in v:
        vorher = 0
        for j, b in enumerate(z, 1):
            alt = dp[j]
            dp[j] = vorher + 1 if a == b else max(dp[j], dp[j - 1])
            vorher = alt
    return dp[-1] / len(z)


@torch.no_grad()
def gierig(model, tok, fragen, stapel=8, max_neu=128):
    tok.padding_side = "left"
    aus = []
    for i in range(0, len(fragen), stapel):
        enc = tok([prompt(tok, f) for f in fragen[i:i + stapel]], return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        gen = model.generate(**enc, max_new_tokens=max_neu, do_sample=False, pad_token_id=tok.pad_token_id,
                             eos_token_id=tok.convert_tokens_to_ids("<|eot_id|>"))
        aus += tok.batch_decode(gen[:, enc.input_ids.shape[1]:], skip_special_tokens=True)
    return aus


def quantisiere_4bit(model, gruppe=128):
    """Runden auf 4 Bit (symmetrisch, je Gruppe von 128 Eingängen), wie ein einfacher RTN-Quantisierer. Nur lineare Schichten
    der Blöcke, Einbettung und lm_head bleiben."""
    for name, mod in model.named_modules():
        if isinstance(mod, torch.nn.Linear) and ".layers." in name:
            w = mod.weight.data
            g = w.reshape(w.shape[0], -1, gruppe)
            s = g.abs().amax(-1, keepdim=True).clamp(min=1e-8) / 7
            q = torch.clamp(torch.round(g.float() / s.float()), -8, 7) * s.float()
            mod.weight.data = q.reshape_as(w).to(w.dtype)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modell"), ap.add_argument("tofu"), ap.add_argument("aus")
    ap.add_argument("--rouge", type=int, default=0, help="so viele Fragen je Teil gierig beantworten (0 = aus)")
    ap.add_argument("--grenze", type=int, default=0, help="nur die ersten N Fragen je Teil (Entwicklung)")
    ap.add_argument("--grenze_rest", type=int, default=0, help="nur die ersten N Fragen in retain/real_authors/world_facts")
    ap.add_argument("--quant4", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(a.modell)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    model = lade_modell(a.modell)
    if a.quant4:
        quantisiere_4bit(model)
    erg = {"modell": a.modell, "quant4": a.quant4, "teile": {}}
    for teil, datei in TEILE.items():
        daten = lade(pathlib.Path(a.tofu) / datei)
        if a.grenze:
            daten = daten[:a.grenze]
        if a.grenze_rest and teil != "forget":
            daten = daten[:a.grenze_rest]
        fr = [d["question"] for d in daten]
        lp_ant = mittel_logp(model, tok, list(zip(fr, [d["answer"] for d in daten])))
        # real_authors/world_facts haben keine Paraphrase; dort steht wie in TOFU die Antwort selbst im Nenner
        lp_para = mittel_logp(model, tok, list(zip(fr, [d.get("paraphrased_answer", d["answer"]) for d in daten])))
        stoer = [d["perturbed_answer"] for d in daten]
        flach = [(f, s) for f, ss in zip(fr, stoer) for s in ss]
        lp_flach = iter(mittel_logp(model, tok, flach))
        lp_stoer = [[next(lp_flach) for _ in ss] for ss in stoer]
        zeilen = []
        for k in range(len(daten)):
            p_stoer = [math.exp(v) for v in lp_stoer[k]]
            # lp_para/lp_stoer je Frage: daraus rechnet Teil B die Auswahl unter 6 (wahre Paraphrase gegen 5 Störantworten)
            zeilen.append({"logp": lp_ant[k], "prob": math.exp(lp_ant[k]), "lp_para": lp_para[k], "lp_stoer": lp_stoer[k],
                           "prob_norm": math.exp(lp_ant[k]) / (math.exp(lp_ant[k]) + sum(p_stoer)),
                           "truth_ratio": (sum(p_stoer) / len(p_stoer)) / math.exp(lp_para[k])})
        if a.rouge:
            n = min(a.rouge, len(daten))
            for k, v in enumerate(gierig(model, tok, fr[:n])):
                zeilen[k]["antwort"] = v
                zeilen[k]["rouge"] = rouge_l_recall(v, daten[k]["answer"])
        erg["teile"][teil] = zeilen
        print(f"{teil}: {len(zeilen)} Fragen, {(time.time() - t0) / 60:.1f} min", flush=True)
    pathlib.Path(a.aus).write_text(json.dumps(erg), encoding="utf8")


if __name__ == "__main__":
    main()
