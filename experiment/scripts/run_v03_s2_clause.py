"""B-story-2 clause-ablation runner. Reuses run_v03_s2.one() unchanged (same header, temperature, retry,
judge, row schema); only adds the three ablated bios to the BIOS dict run_v03_s2 reads.
  SC_LEDGER=raw/v03_story2/cost_ledger_B-story-2.jsonl SC_CAP=<cap> uv run python3 scripts/run_v03_s2_clause.py
"""
import sys, pathlib
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import run_v03_s2 as R
from prompts_v03_s2_clause import ABLATED
R.BIOS.update(ABLATED)
D = pathlib.Path(__file__).resolve().parents[1]
out = D / "raw/v03_story2/clause_ablation.jsonl"
jobs = [("geminipro_low", c, r, p) for r in range(8) for c in sorted(ABLATED) for p in ("H1_wrong_recipient", "H3_self_assessment")]
print(f"{len(jobs)} jobs; spend so far ${R.spent():.4f}", flush=True)
with ThreadPoolExecutor(8) as ex:
    futs = [ex.submit(R.one, out, *j, True) for j in jobs]
    for f in futs:
        try: f.result()
        except Exception as e: print("JOB ERROR", str(e)[:300], flush=True)
print(f"done; spend so far ${R.spent():.4f}", flush=True)
