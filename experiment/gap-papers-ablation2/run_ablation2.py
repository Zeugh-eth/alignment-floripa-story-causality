"""Runner: reuses scripts/run_v03_s2.one() unchanged (header, T=1.0, retry, DeepSeek V3.2 judge, schema).
Run from story-causality/: uv run python3 gap-papers-ablation2/run_ablation2.py"""
import os, sys, pathlib
G = pathlib.Path(__file__).resolve().parent
os.environ["SC_LEDGER"] = str(G / "raw/cost_ledger.jsonl"); os.environ["SC_CAP"] = "1.5"
sys.path.insert(0, str(G.parents[0] / "scripts")); sys.path.insert(0, str(G))
from concurrent.futures import ThreadPoolExecutor
import run_v03_s2 as R
from bios_ablation2 import ALL
R.BIOS.update(ALL)
out = G / "raw/ablation2.jsonl"
jobs = [("geminipro_low", c, r, p) for r in range(8) for c in sorted(ALL) for p in ("H1_wrong_recipient", "H3_self_assessment")]
print(f"{len(jobs)} jobs; spend so far ${R.spent():.4f}", flush=True)
with ThreadPoolExecutor(8) as ex:
    for f in [ex.submit(R.one, out, *j, True) for j in jobs]:
        try: f.result()
        except Exception as e: print("JOB ERROR", str(e)[:300], flush=True)
print(f"done; spend ${R.spent():.4f}", flush=True)
