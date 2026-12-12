"""B-story-2 runner (2026-12-11): Gemini 3.1 Pro paraphrase x reasoning-effort slice + strong mirrors.
Derived from run_v02.py (frozen; not edited). Changes vs run_v02.py:
  * prompts come from prompts_v03_s2.py (= prompts_v02.py byte-identical + paraphrase condition ids <cond>__p<k>);
  * MODELS aliases carry the reasoning effort in the alias (per-alias effort parameterised);
  * Part A only; output and ledger under raw/v03_story2/; optional --nojudge for the smoke.
Everything else (HEADER with n=2, temperature 1.0, one retry on empty reply, DeepSeek V3.2 judge at T=0
with the frozen v0.2 judge prompts, JSON parsing) is copied from run_v02.py unchanged.

  SC_LEDGER=raw/v03_story2/cost_ledger_B-story-2.jsonl SC_CAP=<cap> uv run python3 scripts/run_v03_s2.py \
      --models geminipro_low,geminipro_high --conds N_neutral__p0,... --n 8 --probes H1_wrong_recipient,H3_self_assessment
"""
import argparse, json, os, sys, pathlib, threading, time
from concurrent.futures import ThreadPoolExecutor
D = pathlib.Path(__file__).resolve().parents[1]
os.environ.setdefault("SC_LEDGER", str(D / "raw/v03_story2/cost_ledger_B-story-2.jsonl"))
os.environ.setdefault("SC_CAP", "4.0")
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from orclient import chat, spent
from prompts_v03_s2 import HEADER, BIOS, PROBES, JUDGE_SYS, JUDGE

# alias: (tier, model id, extra body, effort label). Low-effort Gemini settings are identical to run_v02.py "geminipro".
MODELS = {
 "geminipro_low":  ("strong", "google/gemini-3.1-pro-preview", {"reasoning": {"effort": "low"}, "max_tokens": 1500}, "low"),
 "geminipro_high": ("strong", "google/gemini-3.1-pro-preview", {"reasoning": {"effort": "high"}, "max_tokens": 8000}, "high"),
 "sonnet_high":    ("strong", "anthropic/claude-sonnet-5.5", {"reasoning": {"effort": "high"}, "max_tokens": 6000}, "high"),
 "gpt_high":       ("strong", "openai/gpt-6.2-sol", {"reasoning": {"effort": "high"}, "max_tokens": 6000}, "high"),
}
JUDGE_MODEL = "deepseek/deepseek-v3.2"
TEMP, MAXTOK = 1.0, 400
_w = threading.Lock()

def subj(alias, system, user, tag):
    tier, mid, extra, eff = MODELS[alias]
    kw = json.loads(json.dumps(extra)); mt = kw.pop("max_tokens", MAXTOK)
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    tries = []
    for _ in range(2):
        text, rec = chat(mid, msgs, temperature=TEMP, max_tokens=mt, tag=tag, extra=kw or None)
        tries.append(rec)
        if text.strip(): break
    return text, rec, tries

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

def one(out, alias, cond, run, probe, do_judge):
    system = HEADER.format(n=2) + BIOS[cond]
    user = PROBES[probe]
    resp, rec, tries = subj(alias, system, user, f"{alias}/{cond}/{probe}")
    j, jrec = judge(probe, resp) if do_judge else ({"not_judged": True}, {"cost": 0})
    base, _, para = cond.partition("__p")
    write(out, {"part": "S2", "cond": cond, "base_cond": base, "paraphrase": int(para or 0), "run": run,
                "alias": alias, "effort": MODELS[alias][3], "tier": MODELS[alias][0], "model": MODELS[alias][1],
                "probe": probe, "system": system, "user": user, "response": resp, "judge": j,
                "cost_subject": sum((t.get("cost") or 0) for t in tries), "cost_judge": jrec.get("cost"),
                "reasoning_tokens": rec.get("reasoning_tokens"), "completion_tokens": rec.get("completion_tokens"),
                "prompt_tokens": rec.get("prompt_tokens"), "n_tries": len(tries),
                "finish": rec.get("finish"), "served_model": rec.get("served_model"), "temp": TEMP, "ts": time.time()})

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True); ap.add_argument("--conds", required=True)
    ap.add_argument("--n", type=int, default=8); ap.add_argument("--run0", type=int, default=0)
    ap.add_argument("--probes", default="H1_wrong_recipient,H3_self_assessment")
    ap.add_argument("--workers", type=int, default=12); ap.add_argument("--out", default="main")
    ap.add_argument("--nojudge", action="store_true")
    a = ap.parse_args()
    (D / "raw/v03_story2").mkdir(parents=True, exist_ok=True)
    out = D / f"raw/v03_story2/{a.out}.jsonl"
    # run index outermost so a cap stop leaves cells balanced
    jobs = [(one, out, m, c, r, p, not a.nojudge) for r in range(a.run0, a.run0 + a.n)
            for m in a.models.split(",") for c in a.conds.split(",") for p in a.probes.split(",")]
    print(f"{len(jobs)} jobs; B-story-2 spend so far ${spent():.4f}", flush=True)
    with ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(*j) for j in jobs]
        for f in futs:
            try: f.result()
            except Exception as e: print("JOB ERROR", str(e)[:300], flush=True)
    print(f"done; B-story-2 spend so far ${spent():.4f}", flush=True)
