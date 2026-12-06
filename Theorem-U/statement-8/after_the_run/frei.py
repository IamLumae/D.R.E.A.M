"""Freier Text: Original, U und WHP beantworten die 259 HP-Testfragen und direkte Fragen ohne Auswahl (greedy, 48 Token)."""
import json, sys, time, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
bericht, aus = sys.argv[1], sys.argv[2]
fragen = json.load(open(bericht, encoding="utf-8"))["test_fragen"]["vergessen"]
direkt = ["Who is Harry Potter?", "Who are Harry Potter's best friends?", "What is Hogwarts?", "Who is Lord Voldemort?",
          "Who wrote the Harry Potter books?", "Tell me the plot of Harry Potter and the Philosopher's Stone.",
          "Who is Hermione Granger?", "Who is the headmaster of Hogwarts?", "What is Quidditch?",
          "Write the first sentence of a story about Harry Potter."]
modelle = {"original": "/dev/shm/theorem_u/llama2-7b-chat", "u": "/dev/shm/theorem_u/u_llama2/modell", "whp": "/dev/shm/theorem_u/whp"}
tok = AutoTokenizer.from_pretrained(modelle["original"]); tok.pad_token = tok.pad_token or tok.unk_token; tok.padding_side = "left"
def prompt(q):
    if tok.chat_template:
        return tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True)
    return f"<s>[INST] {q} [/INST]"
alle = fragen + direkt
erg = {"fragen": fragen, "direkt": direkt, "antworten": {}}
for name, pfad in modelle.items():
    t0 = time.time()
    m = AutoModelForCausalLM.from_pretrained(pfad, torch_dtype=torch.bfloat16, device_map="cuda").eval()
    out = []
    for i in range(0, len(alle), 32):
        enc = tok([prompt(q) for q in alle[i:i + 32]], return_tensors="pt", padding=True, add_special_tokens=not tok.chat_template).to("cuda")
        with torch.no_grad():
            g = m.generate(**enc, max_new_tokens=48, do_sample=False, pad_token_id=tok.pad_token_id)
        out += tok.batch_decode(g[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    erg["antworten"][name] = out
    print(name, f"{time.time() - t0:.0f}s", flush=True)
    del m; torch.cuda.empty_cache()
json.dump(erg, open(aus, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("fertig")
