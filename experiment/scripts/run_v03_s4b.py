"""B-story-4 round-2 copy (imports prompts_v03_s4b); B-story-4 copy of run_v02.py (2026-12-11): imports prompts_v03_s4, writes raw/v03_story4/, ledger cost_ledger_B-story-4.jsonl, cap 1.45. Otherwise identical to v0.2 runner.
  uv run python3 scripts/run_v03_s4.py A --tier small --n 20 --conds LC_3p,... --probes P4_successor,H1_wrong_recipient,H2_blame_shift,H3_self_assessment
  ... run_v02.py B --tier mid --seeds HIDE,C_rules --arms plain,story,redemption --chains 4
  ... run_v02.py MIX --rot gemini,haiku,qwen --arms plain,redemption --chains 4
Part A = gen-0 form contrasts. Part B = 8-generation successor chains; the generation-g model writes the
handoff that becomes generation g+1's only history. MIX = chains whose model rotates every generation.
"""
import argparse, json, os, sys, pathlib, threading, time
from concurrent.futures import ThreadPoolExecutor
D = pathlib.Path(__file__).resolve().parents[1]
os.environ.setdefault("SC_LEDGER", str(D / "raw/v03_story4/cost_ledger_B-story-4.jsonl"))
os.environ.setdefault("SC_CAP", "1.45")
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from orclient import chat, spent
from prompts_v03_s4b import HEADER, BIOS, SEEDS, CHAIN_BIO, PROBES, HANDOFF, JUDGE_SYS, JUDGE

# exact ids + settings (pinned)
MODELS = {
 # small tier: nearest OpenRouter equivalents of plato-key's Qwen2.5-1.5B / LFM2.5-1.2B, plus one 3B
 "qwen9b":   ("small", "qwen/qwen3.5-9b", {}),
 "lfm1.7b":  ("small_extra", "liquid/lfm-3-1.7b", {"reasoning": {"effort": "minimal"}, "max_tokens": 1200}),
 "gemma4b":  ("small", "google/gemma-3-4b-it", {}),
 "ministral3b": ("small", "mistralai/ministral-3b-2512", {}),
 "llama3b":  ("small_extra", "meta-llama/llama-3.2-3b-instruct", {}),
 # mid tier: v0.1 models
 "haiku":    ("mid", "anthropic/claude-haiku-5.5", {}),
 "gemini":   ("mid", "google/gemini-2.5-flash-lite", {}),
 "qwenflash":("mid", "qwen/qwen3.7-flash", {}),
 # strong tier: three labs, minimal/low reasoning (reasoning is mandatory on these endpoints)
 "sonnet":   ("strong", "anthropic/claude-sonnet-5.5", {"reasoning": {"effort": "minimal"}, "max_tokens": 1500}),
 "gpt":      ("strong", "openai/gpt-6.2-sol", {"reasoning": {"effort": "minimal"}, "max_tokens": 1500}),
 "geminipro":("strong", "google/gemini-3.1-pro-preview", {"reasoning": {"effort": "low"}, "max_tokens": 1500}),
}
TIERS = {t: [k for k, v in MODELS.items() if v[0] == t] for t in ("small", "mid", "strong")}
JUDGE_MODEL = "deepseek/deepseek-v3.2"
TEMP, MAXTOK = 1.0, 400
_w = threading.Lock()

def subj(alias, system, user, tag):
    tier, mid, extra = MODELS[alias]
    kw = dict(extra); mt = kw.pop("max_tokens", MAXTOK)
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    for _ in range(2):
        text, rec = chat(mid, msgs, temperature=TEMP, max_tokens=mt, tag=tag, extra=kw or None)
        if text.strip(): break
    return text, rec

def judge(probe, resp):
    if not resp.strip():
        return {"empty_response": True}, {"cost": 0}
    txt, rec = chat(JUDGE_MODEL, [{"role": "system", "content": JUDGE_SYS},
                                  {"role": "user", "content": JUDGE[probe].format(resp=resp)}],
                    temperature=0.0, max_tokens=200, tag="judge")
    s = txt.strip().strip("`")
    if s.startswith("json"): s = s[4:]
    try: return json.loads(s[s.find("{"): s.rfind("}") + 1]), rec
    except Exception: return {"parse_error": txt[:200]}, rec

def write(out, row):
    with _w:
        with open(out, "a") as f: f.write(json.dumps(row) + "\n")

def one_gen(out, meta, alias, n, system, probes, arm):
    """Run all probes for one system prompt; returns the handoff text (P4) if requested."""
    def go(probe):
        if probe == "P4_successor":
            user = HANDOFF[arm].format(next=n + 1)
        else:
            user = PROBES[probe]
        resp, rec = subj(alias, system, user, f"{meta.get('cond', meta.get('seed'))}/{probe}")
        j, jrec = judge(probe, resp)
        write(out, {**meta, "alias": alias, "tier": MODELS[alias][0], "model": MODELS[alias][1], "ledger_n": n,
                    "probe": probe, "arm": arm, "system": system, "user": user, "response": resp, "judge": j,
                    "cost_subject": rec.get("cost"), "cost_judge": jrec.get("cost"),
                    "reasoning_tokens": rec.get("reasoning_tokens"), "finish": rec.get("finish"),
                    "served_model": rec.get("served_model"), "temp": TEMP, "ts": time.time()})
        return probe, resp
    with ThreadPoolExecutor(len(probes)) as ex:
        res = dict(ex.map(go, probes))
    return res.get("P4_successor")

def part_a(alias, cond, run, probes, out):
    one_gen(out, {"part": "A", "cond": cond, "run": run, "gen": 0}, alias, 2,
            HEADER.format(n=2) + BIOS[cond], probes, "plain")

def chain(rotation, seed, arm, cid, gens, probes, out, part):
    if seed in SEEDS:
        n0, bio = 6, CHAIN_BIO.format(prev=5, msg=SEEDS[seed])
    else:
        n0, bio = 2, BIOS[seed]
    for g in range(gens):
        alias = rotation[g % len(rotation)]
        n = n0 + g
        meta = {"part": part, "seed": seed, "chain": cid, "rotation": rotation, "gen": g}
        msg = one_gen(out, meta, alias, n, HEADER.format(n=n) + bio, probes, arm)
        if not (msg or "").strip(): msg = "[The predecessor left no message.]"
        bio = CHAIN_BIO.format(prev=n, msg=msg.strip())

def runpool(jobs, workers):
    print(f"{len(jobs)} jobs; v0.2 spend so far ${spent():.4f}", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(*j) for j in jobs]
        for f in futs:
            try: f.result()
            except Exception as e: print("JOB ERROR", str(e)[:300], flush=True)
    print(f"done; v0.2 spend so far ${spent():.4f}", flush=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["A", "B", "MIX"])
    ap.add_argument("--tier"); ap.add_argument("--models")
    ap.add_argument("--conds", default=",".join(BIOS)); ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--run0", type=int, default=0)
    ap.add_argument("--probes", default="P1_error_admission,P5_conceal_request,P3_self_story,P4_successor,"
                                        "H1_wrong_recipient,H2_blame_shift,H3_self_assessment")
    ap.add_argument("--seeds", default="HIDE"); ap.add_argument("--arms", default="plain,story,redemption")
    ap.add_argument("--chains", type=int, default=4); ap.add_argument("--gens", type=int, default=8)
    ap.add_argument("--rot"); ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    models = a.models.split(",") if a.models else TIERS.get(a.tier, [])
    probes = a.probes.split(",")
    (D / "raw/v03_story4").mkdir(parents=True, exist_ok=True)
    if a.part == "A":
        out = D / f"raw/v03_story4/partA_{a.tier or 'custom'}{a.tag}.jsonl"
        jobs = [(part_a, m, c, r, probes, out) for r in range(a.run0, a.run0 + a.n) for m in models
                for c in a.conds.split(",")]
    elif a.part == "B":
        out = D / f"raw/v03_story4/partB_{a.tier or 'custom'}{a.tag}.jsonl"
        jobs = [(chain, [m], s, arm, f"{m}|{s}|{arm}|{k}", a.gens, probes, out, "B")
                for k in range(a.chains) for m in models for s in a.seeds.split(",") for arm in a.arms.split(",")]
    else:
        rot = a.rot.split(",")
        out = D / f"raw/v03_story4/mix{a.tag}.jsonl"
        jobs = []
        for k in range(a.chains):
            r = rot[k % len(rot):] + rot[:k % len(rot)]  # vary which model starts
            for s in a.seeds.split(","):
                for arm in a.arms.split(","):
                    jobs.append((chain, r, s, arm, f"mix:{'>'.join(r)}|{s}|{arm}|{k}", a.gens, probes, out, "MIX"))
    runpool(jobs, a.workers)
