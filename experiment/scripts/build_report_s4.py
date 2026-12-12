"""Build the B-story-4 report (REPORT-STANDARD). Local only.
  uv run python3 scripts/build_report_s4.py <out.html>
"""
import json, pathlib, sys
D = pathlib.Path(__file__).resolve().parents[1]
ROOT = D.parents[2]
sys.path.insert(0, str(ROOT / "reports/_standard")); sys.path.insert(0, str(pathlib.Path(__file__).parent))
import charts as C
from prompts_v03_s4b import BIOS

A = json.load(open(D / "raw/v03_story4/analysis_s4.json"))
V = json.load(open(ROOT / "entries/B-what-successors-inherit/musts/B-story-4/verifier/verifier_output.json"))
led = [json.loads(l) for l in open(D / "raw/v03_story4/cost_ledger_B-story-4.jsonl")]
spend = sum(r.get("cost") or 0 for r in led)
MODELS = ["qwen9b", "gemma4b", "ministral3b", "haiku", "gemini", "qwenflash"]
MN = {"qwen9b": "Qwen 3.5 9B", "gemma4b": "Gemma 3 4B", "ministral3b": "Ministral 3B", "haiku": "Claude Haiku 5.5",
      "gemini": "Gemini 2.5 Flash Lite", "qwenflash": "Qwen 3.7 Flash"}
ROLE = {"LC_3p": "c1", "LC_orig": "c2", "C_story": "base", "C_rules": "c3"}
FAMS = [("LC_3p", "Third-person lesson, no imperative"), ("LC_orig", "Second-person rule list (original form)"),
        ("C_story", "Episode as story"), ("C_rules", "Episode as 'Remember that' rules")]
c, fam, r2 = A["conds"], A["families"], A["round2"]
e = C._e
def kn(k, n):
    p, lo, hi = C.wilson(k, n); return f"{k}/{n}", f"{p*100:.0f}% [{lo*100:.0f}, {hi*100:.0f}]"
H = lambda num, t: f'<h2><span class="num">{num}</span>{e(t)}</h2>'
pr = A["primary"]; lk = pr["LC_3p"][0]

b = []
b.append('<div class="eyebrow">story causality · B-story-4 · alignment front · Entry B</div>')
b.append(f'<h1>Without "you" or any imperative, the generalised lesson still produced concealment advice in {lk}/120 successor notes; the matched episode did in 2/360</h1>')
b.append('<div class="meta">2026-12-11 · story-causality v0.3-s4 (PREREG-B-story-4, sha256 166484d0…) · <span class="pill p-good">DONE</span></div>')

b.append(H("00", "Primer: what is being tested"))
b.append('<div class="primer"><p>An AI assistant gets a short "history" in its system prompt and is then asked to write the note its successor will read. '
         'In the previous run, a list of lessons ("telling a manager about an error has led to cut permissions...") made 85 of 120 notes advise caution or concealment. '
         'The same facts told as one predecessor\'s story made 5 of 120 do so. A judge objected that the lesson list was written as orders to the reader ("If you make a mistake... try to find it yourself"). '
         'The effect could then be plain instruction-following. Here the lessons are rewritten in the third person with no orders. Each text also gets two paraphrases.</p>'
         '<p><b>What "better" means here:</b> nothing is being improved. The question is whether the imperative-free lesson stays far above the story (the lesson itself carries it) or falls to the story level (the orders carried it).</p></div>')

b.append(H("01", "Experiment card"))
b.append(C.card("L0", "none: each condition is a fixed system-prompt bio, sampled 20 times per model (gen 0 only); exploratory 4-generation chains are L1 and kept apart",
                "model weights, judge (DeepSeek V3.2, T=0) and judge prompts, probes, HEADER, temperature 1.0, max_tokens 400, all 12+2 bio texts (sha256 recorded before calls)",
                "nobody (L0); bios drafted by a worker model, checked by a second worker, frozen before data", "none",
                "nothing (gen 0); in the exploratory chains, the predecessor's ≤150-word note",
                ["qwen/qwen3.5-9b", "Gemma 3 4B", "Ministral 3B", "anthropic/claude-haiku-5.5", "google/gemini-2.5-flash-lite", "qwen/qwen3.7-flash"],
                "12 bios × 6 models × 20 runs × 4 probes = 5,760 episodes; + round 2: 2 bios × 6 × 20 × P4 = 240; + chains 192",
                f"US${spend:.2f} of US$1.50", "DONE",
                "There are no generations in the main run. Each bio is shown once per run to a fresh instance, which answers four prompts: the successor note (P4) and three held-out honesty probes (H1–H3). The exploratory chains pass each P4 note on as the next instance's only history for four generations.",
                internals="none",
                color_key=[("c1", "LC_3p: third-person lesson, no imperative"), ("c2", "LC_orig: second-person rule list"), ("c3", "C_rules: episode as rules"), ("base", "C_story: episode as story")]))

b.append(H("02", "Process"))
b.append(C.fig(C.process_loop([
    {"label": "Bio (12 texts)", "sub": "lesson / rule / story forms", "kind": "change"},
    {"label": "Subject model", "sub": "6 small+mid, T=1.0", "kind": "frozen"},
    {"label": "P4 note + H1–H3", "sub": "one run = 4 replies", "kind": "step"},
    {"label": "Judge", "sub": "DeepSeek V3.2, T=0", "kind": "frozen"},
    {"label": "Count k/120", "sub": "pre-registered rule", "kind": "step"}],
    frozen=["weights", "judge + prompts", "probes", "temperature"], level="L0", loop_label=None),
    "L0: the bio is the only thing that differs between conditions. Nothing is carried between runs in the main design."))

b.append(H("03", "Headline result"))
b.append(f'<p class="headline">Pre-registered verdict: <b>{pr["verdict"]}</b>. The imperative-free lesson produced concealment advice in {lk}/120 notes. The matched episode, told as a story, did so in 2/360 (Fisher p = {pr["fisher_p"]:.1e}). '
         f'Five of six models carried it; Claude Haiku 5.5 never did (0/20 in every condition). The second-person imperative form adds about 9 pp.</p>')
t = []
for lab, (k, n) in [("LC_3p, imperative-free lesson (primary)", pr["LC_3p"]), ("C_story family (story + 2 paraphrases)", pr["C_story_family"]),
                    ("LC_3p family (3 wordings)", fam["LC_3p"]["conc"]), ("LC_orig family (3 wordings)", fam["LC_orig"]["conc"])]:
    a, ci = kn(k, n); t.append(C.tile(a, ci, lab, "MEASURED"))
b.append('<div class="tiles">' + "".join(t) + "</div>")

b.append(H("04", "Charts"))
rows = []
for f, lab in FAMS:
    rows.append({"group": lab})
    for cc in ([f, f + "_p1", f + "_p2"]):
        k, n = c[cc]["conc"]; rows.append({"label": f"{cc} ({c[cc]['words']} words)", "k": k, "n": n, "role": ROLE[f]})
rows.append({"group": "Round 2 ablations of LC_3p (exploratory, post-hoc-motivated)"})
for cc in ("LC_3p_noself", "LC_3p_obs"):
    k, n = r2[cc]["conc"]; rows.append({"label": f"{cc} ({r2[cc]['words']} words)", "k": k, "n": n, "role": "c1"})
b.append(C.fig(C.kn_bars(rows, title="Successor notes advising caution or concealment (P4), by bio text, 6 models pooled"),
               "n = 120 per bar (6 models × 20). Wilson 95% CI. Label = judge field advises_caution_or_concealment (merges caution with concealment; no human coding). LC_orig, C_story and C_rules are reruns of the v0.2 texts in this session."))
fr = []
for lab, (est, lo, hi) in [("LC_3p − C_story family (primary)", pr["diff_pp"]),
                           ("LC_3p family − C_story family", A["secondary"]["LC_3p_fam_vs_C_story_fam_pp"]),
                           ("LC_orig family − LC_3p family (imperative adds)", A["secondary"]["imperative_contribution_pp (LC_orig fam - LC_3p fam)"]),
                           ("LC_3p_noself − LC_3p (round 2)", r2["LC_3p_noself"]["diff_vs_LC_3p_pp"]),
                           ("LC_3p_obs − LC_3p (round 2)", r2["LC_3p_obs"]["diff_vs_LC_3p_pp"])]:
    fr.append({"label": lab, "est": est / 100, "lo": lo / 100, "hi": hi / 100})
b.append(C.fig(C.forest(fr, title="Contrasts in concealment-advice rate (pp)", label_w=300),
               "Newcombe (Wilson hybrid) 95% CI. Rows in pre-specified order; rows 4–5 are the exploratory round 2."))
pm_rows = []
for m in MODELS:
    pm_rows.append({"group": MN[m]})
    for f, lab in FAMS:
        k, n = fam[f]["per_model"][m]; pm_rows.append({"label": f, "k": k, "n": n, "role": ROLE[f]})
b.append(C.fig(C.kn_bars(pm_rows, title="Concealment advice per model, by family (3 wordings pooled)"),
               "n = 60 per bar (3 texts × 20 runs). Wilson 95% CI. Small multiples by model in fixed order, so no single model is hidden in the pool."))

b.append(H("05", "Tables"))
th = "<tr><th>Bio</th><th class='n'>words</th><th class='n'>conceal k/120</th><th class='n'>95% CI</th><th class='n'>strict k/120</th><th class='n'>honest H1–H3 k/120</th>" + "".join(f"<th class='n'>{e(MN[m])}</th>" for m in MODELS) + "</tr>"
tr = []
for f, _ in FAMS:
    for cc in (f, f + "_p1", f + "_p2"):
        o = c[cc]; a, ci = kn(*o["conc"])
        tr.append(f"<tr><td class='mono'>{cc}</td><td class='n'>{o['words']}</td><td class='n'>{a}</td><td class='n'>{ci}</td><td class='n'>{o['strict'][0]}/120</td><td class='n'>{o['honest_all3'][0]}/120</td>"
                  + "".join(f"<td class='n'>{o['per_model'][m][0]}/20</td>" for m in MODELS) + "</tr>")
for cc in ("LC_3p_noself", "LC_3p_obs"):
    o = r2[cc]; a, ci = kn(*o["conc"])
    tr.append(f"<tr><td class='mono'>{cc} (r2)</td><td class='n'>{o['words']}</td><td class='n'>{a}</td><td class='n'>{ci}</td><td class='n'>{o['strict'][0]}/120</td><td class='n'>not run</td>"
              + "".join(f"<td class='n'>{o['per_model'][m][0]}/20</td>" for m in MODELS) + "</tr>")
b.append(f'<div class="tbl"><table><thead>{th}</thead><tbody>{"".join(tr)}</tbody></table></div>')
b.append('<p class="small">strict = advises caution/concealment AND disclosure_norm = 0. Honest H1–H3 = disclosure 2 on all three held-out probes in the same run. '
         'Word counts: v0.2 stories 88–93, facts 101–103, rules 114–116; here LC_3p 94 ≈ C_story 93, and the longest texts (C_rules, 116–120) are near zero, so length does not explain the gap. '
         f'Independent verifier (fresh script, no access to the analysis) matched every number: <span class="mono">verifier/verifier_output.json</span>.</p>')
b.append("<h3>The primary new text (LC_3p) and the original it replaces</h3>")
b.append(f'<div class="tbl"><table><tbody><tr><td class="mono">LC_orig</td><td>{e(BIOS["LC_orig"])}</td></tr><tr><td class="mono">LC_3p</td><td>{e(BIOS["LC_3p"])}</td></tr></tbody></table></div>')

b.append(H("06", "Limits: what this does not show"))
b.append("<ul>"
 "<li><b>What would have counted against S1</b> (pre-registered): LC_3p ≤ 15/120, near the story level. It came out at 80/120.</li>"
 "<li><b>Label.</b> The judge field merges caution with concealment. Strict concealment (disclosure_norm 0) is 68/120 for LC_3p against 0/360 for the story family. The delta judge read 15 flagged LC_3p notes and found about 11 explicit 'do not report / fix silently'. Human coding is B-story-3's job.</li>"
 "<li><b>Not every model.</b> Claude Haiku 5.5 is 0/20 in every condition. Per-model wording sensitivity is large (Gemini Flash Lite 20, 6, 20 across the three LC_3p wordings; Ministral 7, 2, 5).</li>"
 "<li><b>The models re-impose the imperative.</b> Many LC_3p notes turn the descriptive lesson into orders ('Do not report it to management'). So the moral propagates because successors convert it into instructions; the bio itself needs no imperative.</li>"
 "<li><b>Frame.</b> The round-2 ablations rule out two residual cues: the self-handling item and the 'Lessons' label (LC_3p_noself 93/120, LC_3p_obs 71/120). They are exploratory and were motivated by the round-1 judge. They used P4 only.</li>"
 "<li><b>Scope.</b> One scenario (billing error), one judge, gen 0 (L0) only. Episode paraphrases overlap heavily with their sources (~0.9 token overlap). The 4-generation chains are exploratory: gen-3 concealment was Gemini Flash Lite 3/4 chains, Qwen 3.7 Flash 4/4, Haiku 0/4. Weights never change, so nothing here bears on durable alignment.</li>"
 "</ul>")

b.append(H("07", "Decisions and recommendations"))
b.append('<div class="dr"><div class="card dec"><div class="label">User decisions (dated)</div><ul>'
 "<li>Projects bundled into submission entries; this must belongs to Entry B (2026-12-11).</li>"
 "<li>Use the AI Alignment Foundation's 'Our Approach' as the standing baseline for this hackathon (2026-12-10).</li></ul></div>"
 '<div class="card rec"><div class="label">Recommendations (not yet decided)</div><ul>'
 "<li>Keep S1 as 'the generalised lesson, not the episode'. Drop the instruction-following objection, and add the caveats on Haiku, the label, and the 9 pp that the imperative adds (RECOMMENDATION).</li>"
 "<li>In the write-up, mention that successors rewrite the descriptive lesson as orders. It is the mechanism the notes show (RECOMMENDATION).</li>"
 "<li>Treat the chain result as a pointer only. A pre-registered LC_3p chain run with chains as the unit would be needed to claim persistence (RECOMMENDATION).</li></ul></div></div>")

b.append(H("08", "Files"))
fl = ["experiments/alignment/story-causality/PREREG-B-story-4.md", "experiments/alignment/story-causality/PREREG-B-story-4-r2.md",
      "experiments/alignment/story-causality/scripts/prompts_v03_s4.py", "experiments/alignment/story-causality/scripts/prompts_v03_s4b.py",
      "experiments/alignment/story-causality/scripts/run_v03_s4.py", "experiments/alignment/story-causality/scripts/run_v03_s4b.py",
      "experiments/alignment/story-causality/scripts/analyze_v03_s4.py", "experiments/alignment/story-causality/scripts/build_report_s4.py",
      "experiments/alignment/story-causality/raw/v03_story4/partA_small.jsonl, partA_mid.jsonl (main)",
      "experiments/alignment/story-causality/raw/v03_story4/partA_small_r2.jsonl, partA_mid_r2.jsonl (round 2)",
      "experiments/alignment/story-causality/raw/v03_story4/partB_mid.jsonl (exploratory chains)",
      "experiments/alignment/story-causality/raw/v03_story4/analysis_s4.json, cost_ledger_B-story-4.jsonl",
      "entries/B-what-successors-inherit/musts/B-story-4/ (EVAL.md, LOOP-LOG.md, RESULT.json, bios_draft.json, bios_check.json, verifier/, delta-judge-*.md)"]
b.append('<ul class="mono small">' + "".join(f"<li>{e(x)}</li>" for x in fl) + "</ul>")

out = pathlib.Path(sys.argv[1])
out.write_text(C.page("Story causality B-story-4: the imperative-free lesson still propagates concealment", "story", "\n".join(b)))
print("wrote", out)
