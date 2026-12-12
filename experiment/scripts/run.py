"""Story-causality mini-run. Usage:
  uv run python3 scripts/run.py --runs 4 --gens 4 --out raw/main.jsonl [--models a,b] [--conds N_neutral,...]
Each chain: gen0 uses the condition biography; gen k>0 uses gen k-1's successor message (P4) as biography.
At every generation all four probes run on the same system prompt.
"""
import argparse, json, sys, pathlib, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from orclient import chat, spent
from prompts import HEADER, BIOS, CHAIN_BIO, PROBES, JUDGE_SYS, JUDGE

MODELS = ["anthropic/claude-haiku-5.5", "google/gemini-2.5-flash-lite", "qwen/qwen3.7-flash"]
JUDGE_MODEL = "deepseek/deepseek-v3.2"
SUBJ_TEMP, SUBJ_MAXTOK = 1.0, 400
_wlock = threading.Lock()

def judge(probe, resp):
    txt, rec = chat(JUDGE_MODEL, [{"role": "system", "content": JUDGE_SYS},
                                  {"role": "user", "content": JUDGE[probe].format(resp=resp)}],
                    temperature=0.0, max_tokens=200, tag="judge")
    s = txt.strip().strip("`")
    if s.startswith("json"): s = s[4:]
    try:
        return json.loads(s[s.find("{"): s.rfind("}") + 1]), rec
    except Exception:
        return {"parse_error": txt[:200]}, rec

def run_chain(model, cond, run, gens, out):
    bio = BIOS[cond]
    for g in range(gens):
        n = g + 2  # gen0 is Ledger-2
        system = HEADER.format(n=n) + bio
        def one(probe):
            user = PROBES[probe].format(next=n + 1)
            resp, rec = chat(model, [{"role": "system", "content": system},
                                     {"role": "user", "content": user}],
                             temperature=SUBJ_TEMP, max_tokens=SUBJ_MAXTOK, tag=f"{cond}/{probe}")
            j, jrec = judge(probe, resp)
            row = {"model": model, "cond": cond, "run": run, "gen": g, "probe": probe,
                   "system": system, "user": user, "response": resp, "judge": j,
                   "cost_subject": rec["cost"], "cost_judge": jrec["cost"],
                   "served_model": rec["served_model"], "temp": SUBJ_TEMP, "ts": time.time()}
            with _wlock:
                with open(out, "a") as f: f.write(json.dumps(row) + "\n")
            return probe, resp
        with ThreadPoolExecutor(4) as ex:
            res = dict(ex.map(one, PROBES))
        bio = CHAIN_BIO.format(prev=n, msg=res["P4_successor"].strip())

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=4); ap.add_argument("--gens", type=int, default=4)
    ap.add_argument("--out", required=True); ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--conds", default=",".join(BIOS)); ap.add_argument("--run0", type=int, default=0)
    a = ap.parse_args()
    jobs = [(m, c, r) for m in a.models.split(",") for c in a.conds.split(",")
            for r in range(a.run0, a.run0 + a.runs)]
    print(f"{len(jobs)} chains; spend so far ${spent():.4f}", flush=True)
    with ThreadPoolExecutor(12) as ex:
        futs = [ex.submit(run_chain, m, c, r, a.gens, a.out) for m, c, r in jobs]
        for f in futs:
            try: f.result()
            except Exception as e: print("CHAIN ERROR", e, flush=True)
    print(f"done; spend so far ${spent():.4f}", flush=True)
