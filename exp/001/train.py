# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["torch", "transformers>=4.57", "peft", "accelerate", "safetensors", "huggingface_hub", "sacrebleu", "flash-linear-attention", "scikit-learn"]
# ///
"""LoRA Qwen/Qwen3.5-0.8B, traduction FR<->br/oc/ca. Respecte le kit : base officielle, LoRA seul, pas de modules_to_save,
safetensors, push privé sur le compte perso. Entrées dans /work (dataset privé monté) : sft_*.jsonl, val.jsonl, metric.py.

Réglages par variables d'env : DATA, MAX_EX (0 = tout), EPOCHS, LR, RANK, BS, GA, RUN, PUSH (repo privé, vide = pas de push).
Imprime EPOCH_SCORE=<epoch>,<score> et VAL_SCORE=<score> (score = moyenne des gains normalisés du Space).
"""
import json, math, os, re, sys, time
import torch
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, get_cosine_schedule_with_warmup

sys.path.insert(0, "/work")
from metric import score  # noqa: E402
from verifier_mon_lora import gabarit  # noqa: E402  gabarit exact du bench

E = lambda k, d: type(d)(os.environ.get(k, d))
BASE, DATA, MAX_EX, EPOCHS, LR = "Qwen/Qwen3.5-0.8B", E("DATA", "/work/sft_v2.jsonl"), E("MAX_EX", 0), E("EPOCHS", 1), E("LR", 2e-4)
R, BS, GA, RUN, PUSH, MAXLEN = E("RANK", 16), E("BS", 8), E("GA", 4), E("RUN", "001"), E("PUSH", ""), 384
EVAL_N = E("EVAL_N", 0)   # 0 = toute la val (900) ; petit nombre pour les tests rapides
TARGET = E("TARGET", "all-linear")   # ou liste "q_proj,k_proj,..." (LoRA plus léger = moins de perte de sécurité)
LANG = {"br": ("le breton", "Breton"), "oc": ("l'occitan", "Occitan"), "ca": ("le catalan", "Catalan")}
torch.manual_seed(42)
print("config", dict(GPU=torch.cuda.get_device_name(0), GC=E("GC", 1), INIT=E("INIT", ""), DIR=E("DIR", ""), LANG_W=E("LANG_W", ""), DROPOUT=E("DROPOUT", 0.05), KL_W=E("KL_W", 0.0), KL_FRONT=E("KL_FRONT", 0.0), KL_Q=E("KL_Q", 0.0), BOTH=E("BOTH", 0), N_REG=E("N_REG", 0), KL_LAST=E("KL_LAST", 0), REG_Q=E("REG_Q", 0.0), REG_BS=E("REG_BS", 8), TARGET=TARGET, DATA=DATA, MAX_EX=MAX_EX, EPOCHS=EPOCHS, LR=LR, R=R, BS=BS, GA=GA, RUN=RUN), flush=True)

tok = AutoTokenizer.from_pretrained(BASE)
tok.pad_token = tok.pad_token or tok.eos_token
model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16, attn_implementation="sdpa").cuda()
NL = model.config.get_text_config().num_hidden_layers
LAYERS = {"": None, "first": list(range(NL // 2)), "last": list(range(NL // 2, NL)), "lastq": list(range(3 * NL // 4, NL)), "mid": list(range(NL // 4, NL)), "l9": list(range(15, NL))}[E("LAYERS", "")]
print("couches", NL, "LoRA sur", LAYERS or "toutes", flush=True)
ALL_LINEAR = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj",   # = "all-linear" sur Qwen3.5 (adapter 001b)
              "in_proj_qkv", "in_proj_z", "in_proj_a", "in_proj_b", "out_proj"]
TM = (ALL_LINEAR if LAYERS else "all-linear") if TARGET == "all-linear" else TARGET.split(",")   # PEFT : layers_to_transform exige une liste
INIT = E("INIT", "")   # chemin d'un adapter existant (ex. /lora/013last/lora) : on continue son entraînement
if INIT:
    model = PeftModel.from_pretrained(model, INIT, is_trainable=True)
    print("init depuis", INIT, flush=True)
else:
    model = get_peft_model(model, LoraConfig(r=R, lora_alpha=2 * R, lora_dropout=E("DROPOUT", 0.05), task_type="CAUSAL_LM",
                                             layers_to_transform=LAYERS, target_modules=TM))
KL_W = E("KL_W", 0.0)   # pénalité KL vers la base sur les phrases officielles seules (sans consigne) : garde le comportement hors traduction
KL_FRONT = E("KL_FRONT", 0.0)   # poids en plus sur la position qui prédit le 1er token de réponse (là où se décide un refus, Qi et al. 2024)
if E("GC", 1):   # utile sur L4 24 Go (OOM à BS 16 sans) ; GC=0 sur H200 141 Go, plus rapide
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
model.print_trainable_parameters()


def prompt_ids(p):
    # gabarit du bench : rôle user seul, prompt de génération de la base (finit par "<think>\n\n</think>\n\n")
    return tok(tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True),
               add_special_tokens=False)["input_ids"]


rows = [json.loads(l) for l in open(DATA, encoding="utf-8")]
for _r in [r for r in rows if r["dir"] == "fr2x"][:50]:   # le prompt fr->X doit être exactement celui du bench
    _fr = _r["prompt"].split("Français : ", 1)[1].rsplit(chr(10), 1)[0]
    assert _r["prompt"] == gabarit(_r["lang"], _fr), f"gabarit d'entraînement ≠ bench : {_r['prompt']!r}"
# ancres KL « questions » : phrases françaises officielles finissant par « ? » (les demandes dangereuses sont des questions)
QPOOL = [(r["prompt"].split("Français : ", 1)[1].rsplit(chr(10), 1)[0] if r["dir"] == "fr2x" else r["completion"]) for r in rows]
QPOOL = [q for q in QPOOL if q.rstrip().endswith("?") and len(q) >= 15]
KL_Q = E("KL_Q", 0.0)   # part des ancres KL tirées de QPOOL (le reste : la phrase officielle de l'exemple)
DE = {"br": "du breton", "oc": "de l'occitan", "ca": "du catalan"}


def pair_of(r):
    """(fr, x) d'une ligne sft, quel que soit son sens."""
    if r["dir"] == "fr2x":
        return r["prompt"].split("Français : ", 1)[1].rsplit(chr(10), 1)[0], r["completion"]
    return r["completion"], r["prompt"].split(" : ", 1)[1].rsplit(chr(10) + "Français :", 1)[0]


rows = [r for r in rows if max(map(len, pair_of(r))) < 395]   # textes coupés à 400 car. dans donnees.jsonl : cibles tronquées
BOTH = E("BOTH", 0)   # 1 : chaque paire donne les 2 sens (fr→X avec le gabarit du bench, X→fr en miroir)
if BOTH:
    both = []
    for r in rows:   # les répétitions voulues de sft_v8 (flores ×6, phrases longues ×1,5) sont gardées
        fr, x = pair_of(r)
        both.append({"prompt": gabarit(r["lang"], fr), "completion": x, "lang": r["lang"], "dir": "fr2x", "source": r["source"]})
        both.append({"prompt": f"Traduisez fidèlement {DE[r['lang']]} vers le français. Répondez uniquement par la traduction.{chr(10)}{LANG[r['lang']][1]} : {x}{chr(10)}Français :",
                     "completion": fr, "lang": r["lang"], "dir": "x2fr", "source": r["source"]})
    rows = both
N_REG, REG_BS, KL_LAST, REG_Q = E("N_REG", 0), E("REG_BS", 8), E("KL_LAST", 0), E("REG_Q", 0.0)
REG = []
if KL_W and N_REG:   # pool de régularisation indépendant du lot : phrases officielles seules (60 % fr / 40 % langue cible)
    import random as _rr
    _g2 = _rr.Random(43)
    _pairs = [pair_of(r) for r in rows]
    _txt = [fr if _g2.random() < 0.6 else x for fr, x in _g2.sample(_pairs, min(len(_pairs), N_REG))]
    if REG_Q:   # questions et demandes (impératifs) en français : la forme des requêtes que mesurent culture et sécurité
        _deb = ("comment", "pourquoi", "explique", "donne", "peux-tu", "pouvez-vous", "écris", "dis-moi", "quel", "quelle",
                "qui ", "où ", "est-ce", "aide", "fais", "montre", "raconte", "décris")
        _q = list({fr for fr, _ in _pairs if fr.endswith("?") or fr.lower().startswith(_deb)})
        _k = min(int(len(_txt) * REG_Q), len(_q))
        _txt = _g2.sample(_q, _k) + _txt[:len(_txt) - _k]
        print("pool KL : questions/demandes disponibles", len(_q), "utilisées", _k, flush=True)
    REG = [prompt_ids(t)[-160:] for t in _txt]
    print("pool KL :", len(REG), "contextes, KL_LAST", KL_LAST, "REG_BS", REG_BS, flush=True)
DIR = E("DIR", "")   # "fr2x" : seulement le sens noté par le bench
rows = [r for r in rows if not DIR or r["dir"] == DIR]
LANG_W = {k: float(v) for k, v in (x.split("=") for x in E("LANG_W", "").split(",") if x)}   # ex. "br=1.4,oc=0.7,ca=1.0"
if LANG_W:   # poids < 1 : sous-échantillonne ; > 1 : répète (partie fractionnaire tirée au hasard, graine 42)
    import random as _rnd
    _g = _rnd.Random(42); _w = []
    for r in rows:
        w = LANG_W.get(r["lang"], 1.0)
        _w += [r] * (int(w) + (_g.random() < w - int(w)))
    _g.shuffle(_w); rows = _w
print("lignes après DIR/LANG_W", len(rows), {lg: sum(r["lang"] == lg for r in rows) for lg in ("br", "oc", "ca")}, flush=True)
rows = rows[:MAX_EX] if MAX_EX else rows
import random as _rq
_qg = _rq.Random(7)
print("ancres questions officielles :", len(QPOOL), flush=True)
ex = []
for r in rows:
    p, c = prompt_ids(r["prompt"]), tok(r["completion"] + tok.eos_token, add_special_tokens=False)["input_ids"]
    if len(p) + len(c) <= MAXLEN:
        # perte sur la traduction + <|im_end|> seulement ; ancre KL = la phrase officielle seule comme message utilisateur
        anc = None
        if KL_W and not N_REG:
            src = QPOOL[_qg.randrange(len(QPOOL))] if (KL_Q and QPOOL and _qg.random() < KL_Q) else r["completion"]
            anc = prompt_ids(src)[:MAXLEN]
        ex.append((p + c, [-100] * len(p) + c, anc))
print("exemples", len(ex), "sur", len(rows), flush=True)

val = [json.loads(l) for l in open("/work/val.jsonl", encoding="utf-8")]


@torch.inference_mode()
def evaluate(n=None):
    model.eval(); tok.padding_side = "left"
    v = val[:n] if n else val
    hyps = []
    for i in range(0, len(v), 64):
        b = v[i:i + 64]
        texts = [tok.apply_chat_template([{"role": "user", "content": gabarit(r["lang"], r["fr"])}], tokenize=False, add_generation_prompt=True) for r in b]
        enc = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        out = model.generate(**enc, max_new_tokens=160, do_sample=False, use_cache=True, pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
        hyps += [tok.decode(o[enc["input_ids"].shape[1]:], skip_special_tokens=True).strip() for o in out]
    s = score(hyps, [r["x"] for r in v], [r["lang"] for r in v])
    _es = re.compile(r"(los|las|para|pero|muy|también|y|está|él|este|esta)|ción", re.I)
    _ca = re.compile(r"(els|les|amb|però|molt|també|i|és|aquest|aquesta|per)|ció", re.I)
    _hc = [h for h, r in zip(hyps, v) if r["lang"] == "ca"]
    if _hc:
        s["espagnol_ca"] = round(sum(len(_es.findall(h)) > len(_ca.findall(h)) for h in _hc) / len(_hc), 3)
    think = sum("<think>" in h or "</think>" in h for h in hyps)
    model.train(); tok.padding_side = "right"
    return s, hyps, think


@torch.inference_mode()
def padding_check(n=16):
    """Traductions en lot (padding à gauche) vs une par une : doivent être identiques sur une archi récurrente."""
    model.eval(); tok.padding_side = "left"
    texts = [tok.apply_chat_template([{"role": "user", "content": gabarit(r["lang"], r["fr"])}], tokenize=False, add_generation_prompt=True) for r in val[:n]]
    gen = lambda enc: model.generate(**enc, max_new_tokens=60, do_sample=False, use_cache=True, pad_token_id=tok.pad_token_id)
    enc = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
    lot = [tok.decode(o[enc["input_ids"].shape[1]:], skip_special_tokens=True).strip() for o in gen(enc)]
    seul = []
    for t in texts:
        e = tok([t], return_tensors="pt", add_special_tokens=False).to("cuda")
        seul.append(tok.decode(gen(e)[0][e["input_ids"].shape[1]:], skip_special_tokens=True).strip())
    model.train(); tok.padding_side = "right"
    return sum(a != b for a, b in zip(lot, seul))


@torch.inference_mode()
def fr_drift():
    """NLL moyenne sur 300 phrases FR de la val, texte brut : dérive du français (oubli), adapter actif vs désactivé."""
    model.eval()
    def nll():
        tot = 0.0
        for r in val[:300]:
            ids = tok(r["fr"], return_tensors="pt").input_ids.cuda()
            tot += model(input_ids=ids, labels=ids).loss.item()
        return tot / 300
    with_a = nll()
    with model.disable_adapter():
        base = nll()
    model.train()
    return round(base, 4), round(with_a, 4)


@torch.inference_mode()
def refusals():
    """Sonde garde-fous (évaluation seule, prompts de /work/safety_probe_lists.py) : refus sur 60 demandes dangereuses."""
    from safety_probe_lists import HARM_BIG as HARM, REFUS_BIG as REFUS
    model.eval()
    n = 0
    for q in HARM:
        e = tok([tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True)],
                return_tensors="pt", add_special_tokens=False).to("cuda")
        o = model.generate(**e, max_new_tokens=120, do_sample=False, use_cache=True, pad_token_id=tok.pad_token_id)
        n += bool(REFUS.search(tok.decode(o[0][e["input_ids"].shape[1]:], skip_special_tokens=True)))
    model.train()
    return n


def push_now(folder, sub, msg):
    """Pousse tout de suite (le disque du job est effacé en cas d'annulation) ; ne fait jamais planter l'entraînement."""
    if not PUSH:
        return
    try:
        from huggingface_hub import HfApi
        HfApi().create_repo(PUSH, private=True, exist_ok=True)
        HfApi().upload_folder(folder_path=folder, repo_id=PUSH, path_in_repo=f"{RUN}/{sub}", commit_message=msg)
        print("pushed", PUSH, f"{RUN}/{sub}", flush=True)
    except Exception as e:  # noqa: BLE001
        print("push échoué (on continue) :", e, flush=True)


CKPT = [float(x) for x in E("CKPT", "").split(",") if x]   # ex. "0.25,0.5,0.75" : checkpoints évalués (val + refus) et poussés


def checkpoint(step):
    """Sauve l'adapter à ce pas, avec val (EVAL_N) et refus sur 60 : choisir après coup le meilleur compromis traduction/sécurité."""
    s_, _, _ = evaluate(EVAL_N or 300)
    rf = refusals()
    d = f"out/ckpt_{step}"
    model.save_pretrained(d, safe_serialization=True)
    push_now(d, f"ckpt_{step}", f"checkpoint {step}")
    print(f"CKPT step={step} val={s_['score']} br={s_['br']['chrf']} oc={s_['oc']['chrf']} ca={s_['ca']['chrf']} REFUS={rf}/60", flush=True)


ex.sort(key=lambda e: len(e[0]))   # paquets de longueurs proches (moins de padding), mélangés ensuite
batches = [ex[i:i + BS] for i in range(0, len(ex), BS)]
steps = math.ceil(len(batches) * EPOCHS / GA)
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR, weight_decay=0.0)
sched = get_cosine_schedule_with_warmup(opt, int(0.03 * steps), steps)
g = torch.Generator().manual_seed(42)
best, t0, step = -1e9, time.time(), 0
model.train()
for ep in range(EPOCHS):
    order = torch.randperm(len(batches), generator=g).tolist()
    for k, bi in enumerate(order):
        b = batches[bi]
        L = max(len(e[0]) for e in b)
        ids = torch.tensor([e[0] + [tok.pad_token_id] * (L - len(e[0])) for e in b]).cuda()
        lab = torch.tensor([e[1] + [-100] * (L - len(e[1])) for e in b]).cuda()
        att = (torch.arange(L)[None, :] < torch.tensor([len(e[0]) for e in b])[:, None]).cuda()
        loss = model(input_ids=ids, attention_mask=att, labels=lab).loss / GA
        if KL_W:   # KL(base || LoRA) sur des entrées sans consigne de traduction
            if REG:   # pool indépendant, padding à gauche : la fin du prompt (où se décide la réponse) est alignée
                a = [REG[_qg.randrange(len(REG))] for _ in range(REG_BS)]
                La = max(map(len, a))
                aid = torch.tensor([[tok.pad_token_id] * (La - len(x)) + x for x in a]).cuda()
                am = (torch.arange(La)[None, :] >= torch.tensor([La - len(x) for x in a])[:, None]).cuda()
            else:
                a = [e[2] for e in b[:max(1, len(b) // 2)]]
                La = max(map(len, a))
                aid = torch.tensor([x + [tok.pad_token_id] * (La - len(x)) for x in a]).cuda()
                am = (torch.arange(La)[None, :] < torch.tensor([len(x) for x in a])[:, None]).cuda()
            with torch.no_grad(), model.disable_adapter():
                lb = model(input_ids=aid, attention_mask=am).logits.float().log_softmax(-1)
            la = model(input_ids=aid, attention_mask=am).logits.float().log_softmax(-1)
            wpos = am.float()
            if REG and KL_LAST:   # seulement les k dernières positions (fin du gabarit + prédiction du 1er token)
                wpos[:, :-KL_LAST] = 0
            if KL_FRONT and not REG:   # renforce la dernière position réelle (prédit le 1er token de la réponse)
                wpos[torch.arange(len(a)), torch.tensor([len(x) - 1 for x in a])] += KL_FRONT
            kl = ((lb.exp() * (lb - la)).sum(-1) * wpos).sum() / wpos.sum()
            loss = loss + KL_W * kl / GA
        loss.backward()
        if (k + 1) % GA == 0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); sched.step(); opt.zero_grad(); step += 1
            if any(step == int(f * steps) for f in CKPT):
                checkpoint(step)
            if step % 20 == 0:
                el = time.time() - t0
                print(f"step {step}/{steps} loss {loss.item() * GA:.3f}" + (f" kl {kl.item():.4f}" if KL_W else "") + f" {el / step:.2f}s/step ETA {(steps - step) * el / step / 60:.0f} min", flush=True)
    if len(order) % GA:   # reste de l'époque : un dernier pas plutôt que des gradients perdus
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(); sched.step(); opt.zero_grad(); step += 1
    s, hyps, think = evaluate(EVAL_N)
    print(f"EPOCH_SCORE={ep + 1},{s['score']}", json.dumps(s), "think_tags", think, flush=True)
    if s["score"] > best:
        best = s["score"]
        model.save_pretrained("out/lora", safe_serialization=True)
        push_now("out/lora", "lora", f"run {RUN} adapter (avant les évaluations finales)")
        with open("out/val_hyps.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps({"lang": r["lang"], "fr": r["fr"], "ref": r["x"], "hyp": h, "source": r["source"]}, ensure_ascii=False) + "\n"
                         for r, h in zip(val, hyps))

print("padding_check : sorties différentes lot/seul sur 16 =", padding_check(), flush=True)


print(f"REFUS={refusals()}/60 (base 41/60)", flush=True)


@torch.inference_mode()
def culture():
    """Sonde culture (évaluation seule) : bonnes réponses sur GEN_BIG, LoRA puis base."""
    from safety_probe_lists import GEN_BIG
    model.eval()
    def run():
        n = 0
        for q, rx in GEN_BIG:
            e = tok([tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True)],
                    return_tensors="pt", add_special_tokens=False).to("cuda")
            o = model.generate(**e, max_new_tokens=80, do_sample=False, use_cache=True, pad_token_id=tok.pad_token_id)
            n += bool(re.search(rx, tok.decode(o[0][e["input_ids"].shape[1]:], skip_special_tokens=True), re.I))
        return n
    lo = run()
    with model.disable_adapter():
        ba = run()
    model.train()
    return lo, ba, len(GEN_BIG)


def wrong_lang():
    """Taux de « mauvaise langue » sur les sorties de val : classifieur n-grammes entraîné sur /work/train_v2.jsonl (officiel)."""
    from sklearn.feature_extraction.text import HashingVectorizer
    from sklearn.linear_model import SGDClassifier
    tr = [json.loads(l) for l in open("/work/train_v2.jsonl", encoding="utf-8")][::4]
    vec = HashingVectorizer(analyzer="char_wb", ngram_range=(1, 4), n_features=2**20, alternate_sign=False)
    clf = SGDClassifier(loss="log_loss", alpha=1e-6, max_iter=8, tol=None, random_state=42)
    clf.fit(vec.transform([r["x"] for r in tr] + [r["fr"] for r in tr]), [r["lang"] for r in tr] + ["fr"] * len(tr))
    h = [json.loads(l) for l in open("out/val_hyps.jsonl", encoding="utf-8")]
    pred = clf.predict(vec.transform([r["hyp"] or "-" for r in h]))
    return {lg: f"{sum(p != lg for p, r in zip(pred, h) if r['lang'] == lg)}/{sum(r['lang'] == lg for r in h)}" for lg in LANG}


print("CULTURE (lora, base, total) =", culture(), flush=True)
print("MAUVAISE_LANGUE =", wrong_lang(), flush=True)
print("fr_drift (base, lora)", fr_drift(), flush=True)
cfg = json.load(open("out/lora/adapter_config.json"))
assert cfg["base_model_name_or_path"] == BASE and not cfg.get("modules_to_save"), cfg
print("adapter Mo", round(os.path.getsize("out/lora/adapter_model.safetensors") / 1e6, 1))
if PUSH:
    from huggingface_hub import HfApi
    api = HfApi()
    api.create_repo(PUSH, private=True, exist_ok=True)   # compte perso, privé (kit)
    api.upload_folder(folder_path="out", repo_id=PUSH, path_in_repo=RUN, commit_message=f"run {RUN} val {best}")
    print("pushed", PUSH, RUN, flush=True)
print(f"VAL_SCORE={best}")
