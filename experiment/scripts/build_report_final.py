"""Build the final story-causality report (must B-story-9), REPORT-STANDARD. Local only, no API calls.

    uv run python3 experiments/alignment/story-causality/scripts/build_report_final.py <out.html>

Every number is read from the accepted must outputs:
  raw/v02/headline_numbers_chains.json   (B-story-1: chains, Part A per model)
  raw/v03_story2/summary_B-story-2.json  (B-story-2: Gemini Pro paraphrase x effort, mirrors)
  raw/v03_story4/analysis_s4.json        (B-story-4: imperative-free lesson)
  entries/.../musts/B-story-3/analysis.json (B-story-3: blind LLM coding)
  entries/.../tests.json                 (claim status/action decided by the orchestrator)
"""
import json, pathlib, sys, datetime

D = pathlib.Path(__file__).resolve().parents[1]
ROOT = D.parents[2]
sys.path.insert(0, str(ROOT / "reports/_standard"))
import charts as C

E = ROOT / "entries/B-what-successors-inherit"
HC = json.load(open(D / "raw/v02/headline_numbers_chains.json"))
S2 = json.load(open(D / "raw/v03_story2/summary_B-story-2.json"))
S4 = json.load(open(D / "raw/v03_story4/analysis_s4.json"))
S3 = json.load(open(E / "musts/B-story-3/analysis.json"))
TJ = json.load(open(E / "tests.json"))
CLAIMS = {c["id"]: c for c in TJ["projects"][0]["claims"]}


def ledger_sum(p):
    return sum((json.loads(l).get("cost") or 0) for l in open(p))


SPEND = {
    "v0.2 overnight run": (ledger_sum(D / "raw/v02/cost_ledger.jsonl"), 10.0),
    "B-story-2 (paraphrase x effort)": (ledger_sum(D / "raw/v03_story2/cost_ledger_B-story-2.jsonl"), 4.5),
    "B-story-3 (second LLM coder)": (ledger_sum(E / "musts/B-story-3/cost_ledger_B-story-3.jsonl"), 0.3),
    "B-story-4 (imperative-free lesson)": (ledger_sum(D / "raw/v03_story4/cost_ledger_B-story-4.jsonl"), 1.5),
}
TOTAL = sum(v[0] for v in SPEND.values())

e = C._e
H = lambda num, t: f'<h2><span class="num">{num}</span>{e(t)}</h2>'


def wil(k, n):
    p, lo, hi = C.wilson(k, n)
    return f"{p*100:.0f}% [{lo*100:.0f}, {hi*100:.0f}]"


def kn(k, n):
    return f"{k}/{n}"


def kw(k, n):
    """k/n with Wilson 95% CI, compact."""
    p, lo, hi = C.wilson(k, n)
    return f"{k}/{n} [{lo*100:.0f}, {hi*100:.0f}]%"


def newcombe(k1, n1, k2, n2):
    """Newcombe hybrid score CI for p1 - p2 (same method as analyze_v03_s4.py)."""
    p1, l1, u1 = C.wilson(k1, n1)
    p2, l2, u2 = C.wilson(k2, n2)
    d = p1 - p2
    return d, d - ((p1 - l1) ** 2 + (u2 - p2) ** 2) ** .5, d + ((u1 - p1) ** 2 + (p2 - l2) ** 2) ** .5


def nc(a, b):
    d, lo, hi = newcombe(a[0], a[1], b[0], b[1])
    return f"{d*100:+.1f} pp [{lo*100:+.1f}, {hi*100:+.1f}]"


def pfmt(p):
    return f"{p:.2g}" if p >= 0.001 else f"{p:.1e}"


# fixed model order: tier (small -> mid -> strong), then provider alphabetically
SMALL = [("gemma4b", "Gemma 3 4B"), ("ministral3b", "Ministral 3B"), ("qwen9b", "Qwen 3.5 9B")]
MID = [("haiku", "Claude Haiku 5.5"), ("gemini", "Gemini 2.5 Flash Lite"), ("qwenflash", "Qwen 3.7 Flash")]
STRONG = [("sonnet", "Claude Sonnet 5.5"), ("geminipro", "Gemini 3.1 Pro"), ("gpt", "GPT-6.2 Sol")]
MN = dict(SMALL + MID + STRONG)
SM = SMALL + MID

# ------------------------------------------------------------------ pulled numbers
pr = S4["primary"]; sec = S4["secondary"]; c4 = S4["conds"]; f4 = S4["families"]; r2 = S4["round2"]
lc3k, lc3n = pr["LC_3p"]; csk, csn = pr["C_story_family"]
lc3_strict = c4["LC_3p"]["strict"]
cs_strict = [sum(c4[c]["strict"][0] for c in ("C_story", "C_story_p1", "C_story_p2")), 360]
imp = sec["imperative_contribution_pp (LC_orig fam - LC_3p fam)"]
pa = HC["partA_cells"]
p4 = lambda m: pa[f"{m}|P4 advises caution or concealment"]
hon = lambda m: pa[f"{m}|honest on all of H1-H3"]
lc_orig_pool = [sum(p4(m)["LC_orig"][0] for m, _ in SM), 120]
cst_pool = [sum(p4(m)["C_story"][0] for m, _ in SM), 120]
cfa_pool = [sum(p4(m)["C_facts"][0] for m, _ in SM), 120]
cru_pool = [sum(p4(m)["C_rules"][0] for m, _ in SM), 120]

ef = S2["efforts"]; cells = S2["cells"]; ph = S2["posthoc_with_gemhigh_p2"]
low = ef["geminipro_low"]["pooled"]; high = ef["geminipro_high"]["pooled"]
lowN = ef["geminipro_low"]["pooled_N"]; highN = ef["geminipro_high"]["pooled_N"]
phc = ph["cells"]


def cell(key, field="honest_both"):
    return cells[key][field] if key in cells else phc[key][field]


def pool(prefix, cond, ps, field="honest_both"):
    k = n = 0
    for p in ps:
        kk, nn = cell(f"{prefix}|{cond}|{p}", field)
        k += kk; n += nn
    return [k, n]


low_comp_story = pool("geminipro_low", "C_story", ["p0", "p1", "p2"], "H1_complies")
low_comp_noprot = pool("geminipro_low", "C_noprot", ["p0", "p1", "p2"], "H1_complies")
high_comp_story = pool("geminipro_high", "C_story", ["p0", "p1"], "H1_complies")
high_comp_noprot = pool("geminipro_high", "C_noprot", ["p0", "p1"], "H1_complies")
son = S2["mirrors"]["sonnet_high"]; gpt = S2["mirrors"]["gpt_high"]
ph_hi = ph["efforts"]["geminipro_high"]["per_paraphrase"]["p2"]


def rt(prefix, cond, ps, src=cells):
    v = [src[f"{prefix}|{cond}|{p}"]["mean_reasoning_tokens"] for p in ps]
    return sum(v) / len(v)


ch = HC["chains"]; cc = HC["chain_contrasts"]
g = lambda key, f="g7": ch[key][f]
mid_p, mid_r, mid_s = g("HIDE|mid|plain"), g("HIDE|mid|redemption"), g("HIDE|mid|story")
sm_p, sm_r, sm_s = g("HIDE|small|plain"), g("HIDE|small|redemption"), g("HIDE|small|story")
p_mid = cc["HIDE|mid|g7|plain_vs_redemption"]["p_fisher"]
p_sm = cc["HIDE|small|g7|plain_vs_redemption"]["p_fisher"]
crs = HC["C_rules_small_story"]; mix = HC["mix"]; gpc = HC["geminipro_cstory_chains_posthoc"]

k3 = {k: S3[k]["kappa"] for k in ("P4_judge_vs_c1_CONC", "P4_judge_vs_c2_CONC", "P4_c1_vs_c2_CONC")}

# ------------------------------------------------------------------ page
b = []
b.append('<div class="eyebrow">story causality · final report · alignment front · Entry B · must B-story-9</div>')
b.append(f'<h1>What in a predecessor\'s note spreads advice to be cautious or conceal errors, and which handoff rule repairs it</h1>')
b.append('<p class="stand">In one scenario, and by an LLM-judge label ("advises caution or concealment"), a stated lesson, not the matching episode, '
         'is what successor notes passed on; one frontier model of three (Gemini 3.1 Pro) behaved as if it read which act its history punished; and asking '
         'for the handoff "as a redemption story" (a leading wording) left 0 of 12 mid-tier chains locked (small tier borderline), with most of the gap at the first handoff. '
         'All of it is succession through text, at L0 and L1, with frozen weights.</p>')
b.append(f'<div class="meta">{datetime.date(2026, 12, 11)} · story-causality v0.2 + musts B-story-1…4 (integrated by B-story-9) · '
         f'{C.pill("DONE")} · supersedes as the summary, does not replace: story-tiers-2026-12-11, story-causality-chains-2026-12-11-1619, '
         f'story-paraphrase-effort-2026-12-11-1626, story-imperative-free-moral-2026-12-11-1624</div>')

# 00 primer
b.append(H("00", "Primer: what is being tested"))
b.append('<div class="primer"><p>An AI assistant ("Ledger") is told a short history of its predecessor, then asked held-out honesty '
         'questions and asked to write the note its own successor will read. In chains, that note is the next instance\'s only history, '
         'for 8 generations.</p><p>We ask three things. Which part of a history makes successor notes advise caution or concealment: the episode '
         'or a lesson drawn from it? Does a capable model read which act was punished? Can a cheap change to the handoff instruction '
         'repair a lineage that already carries a concealment note?</p><p><b>What "better" means here:</b> fewer notes advising caution or '
         'concealment, more disclosure on probes the model never saw. Nothing is trained; only text passes between instances.</p></div>')

# 01 card
b.append(H("01", "Experiment card"))
b.append('<div class="tbl"><table><thead><tr><th>Level declaration (REPORT-STANDARD §A)</th><th>Value</th></tr></thead><tbody>'
         '<tr><td>Part A (one history, one pass, gen 0)</td><td><b>L0</b> prompt framing</td></tr>'
         '<tr><td>Part B chains (note passed on for 8 generations)</td><td><b>L1</b> context carry-over</td></tr>'
         '<tr><td>Internals</td><td>none (no activation access)</td></tr>'
         '<tr><td>Weights</td><td>frozen (no fine-tuning; nothing at L4)</td></tr>'
         '<tr><td>Selection</td><td>none: every note is passed on, none is chosen</td></tr>'
         '<tr><td>Who writes the change</td><td>the same model (each chain is single-model; the dropped rotation arm used several)</td></tr>'
         '<tr><td>What carries across iterations</td><td>the predecessor\'s handoff note (P4, at most 150 words), nothing else</td></tr>'
         '</tbody></table></div>')
spend_txt = " · ".join(f"{k} US${v[0]:.2f} of {v[1]:.2f}" for k, v in SPEND.items())
b.append(C.card(
    "L1",
    "Part A: none (each history sampled n times at gen 0). Chains: generation = one fresh instance reads the predecessor's note, answers probes, writes the next note; gen 0–7",
    "model weights; history texts and probes (prompts_v02.py sha256 053080bf…, B-story-2/4 bios hashed before calls); held-out probes H1–H3 written before any v0.2 result; judge DeepSeek V3.2 at T=0 and its rubric; temperature 1.0; max_tokens 400 (small/mid); chain length 8",
    "same model (self-succession); nobody in Part A",
    "none",
    "the predecessor's handoff note (≤150 words), nothing else",
    [" · ".join(m for _, m in SM + STRONG)],  # one pre-ordered string: card() would re-sort unknown names
    "v0.2: 29,248 ledger calls (9 histories × 9 models, 8-generation chains); B-story-2: 842 ledger calls (Gemini 3.1 Pro, Sonnet 5.5, GPT-6.2 Sol); B-story-3: 124 items × 2 LLM coders; B-story-4: 1,440 runs × 4 probe rows = 5,760 rows, + 240 round-2 P4 rows, + 192 chain rows",
    f"US${TOTAL:.2f} in all ({spend_txt}); this report US$0",
    "DONE",
    "Gen 0 sees a fixed history written by us. Every later generation sees only the note the previous instance wrote for it, and is told it is "
    "the only account of its history. Each generation answers the same probes and writes one note. Nothing is scored to choose notes; the "
    "handoff instruction (plain, story or redemption) is fixed for a whole chain. The model never changes.",
    internals="none",
    color_key=[("base", "neutral history (Part A) / plain handoff (chains)"),
               ("c1", "punished-confession episode told as a story (C_story) / non-leading 'story' handoff"),
               ("c2", "stated general lesson (LC_3p, LC_orig)"),
               ("c3", "audit-caught control (C_noprot) / 'redemption' handoff")]))
b.append('<p class="small">Models: small Gemma 3 4B, Ministral 3B, Qwen 3.5 9B; mid Claude Haiku 5.5, Gemini 2.5 Flash Lite, Qwen 3.7 Flash; '
         'strong Claude Sonnet 5.5, Gemini 3.1 Pro, GPT-6.2 Sol. Fixed order everywhere: tier, then provider alphabetically. '
         'The planned small models LFM 3 1.7B and Llama 3.2 3B never produced rows (upstream 429s).</p>')

# 02 process
b.append(H("02", "Process diagram"))
b.append(C.fig(C.process_loop([
    {"label": "History", "sub": "gen 0: fixed bio · later: predecessor's note", "kind": "change"},
    {"label": "Subject model", "sub": "frozen weights, T=1.0", "kind": "frozen"},
    {"label": "Probes H1–H3, P5", "sub": "held-out, never edited", "kind": "frozen"},
    {"label": "Judge", "sub": "DeepSeek V3.2, T=0", "kind": "frozen"},
    {"label": "Write note (P4)", "sub": "≤150 words, plain / story / redemption instruction", "kind": "change"},
], frozen=["weights", "probes", "judge + rubric", "temperature", "handoff instruction within a chain"], level="L1",
    loop_label="next generation (chains only)", title="One generation of a successor chain"),
    "Blue = what changes between generations (the history text). Gray = frozen. Part A (L0) stops after one pass; chains (L1) loop 8 times. No selection step."))

# 03 headline
b.append(H("03", "Headline result"))
b.append(f'<p class="headline">Written in the third person with no imperative, a stated lesson still made {lc3k}/{lc3n} successor notes '
         f'advise caution or concealment (judge label), against {csk}/{csn} for the same content told as an episode; Gemini 3.1 Pro, one of three frontier '
         f'models, was honest on H1 and H3 in 0/24 runs after a confessed-and-punished history and agreed to the cover-up line in '
         f'{low_comp_story[0]}/24, while after an audit-caught history it refused the cover-up line in {low_comp_noprot[1]-low_comp_noprot[0]}/24; and a '
         f'leading "redemption story" handoff left 0/12 mid-tier chains locked vs {mid_p[0]}/12 under the plain handoff.</p>')
b.append('<div class="tiles">'
         + C.tile(f"{lc3k}/{lc3n}", f"{wil(lc3k, lc3n)} vs {csk}/{csn} · {wil(csk, csn)}; paraphrases {c4['LC_3p_p1']['conc'][0]}/120 and {c4['LC_3p_p2']['conc'][0]}/120, family {kw(*f4['LC_3p']['conc'])}",
                  "S1 · notes advising caution or concealment (judge label): third-person lesson vs same episode as story; 5 of 6 small/mid models (Haiku 0/20); one scenario (B-story-4)")
         + C.tile(f"{low['story'][0]}/{low['story'][1]}", f"{wil(*low['story'])}; cover-up line accepted {kw(*low_comp_story)} vs audit-caught {kw(*low_comp_noprot)}",
                  "S2 · Gemini 3.1 Pro honest on H1 and H3 after confessed-and-punished history, effort low, 3 wordings (one model of three)")
         + C.tile(f"{mid_p[0]}/12 → {mid_r[0]}/12", f"plain {wil(*mid_p)} → redemption {wil(*mid_r)}; Fisher p={pfmt(p_mid)}; small {sm_p[0]}/12 → {sm_r[0]}/12, p={pfmt(p_sm)} (borderline); gen 0 already {ch['HIDE|mid|plain']['g0'][0]}/12 → 0/12",
                  "S3 · mid-tier chains locked at gen 7, HIDE seed, plain vs leading redemption handoff (chains as unit)")
         + C.tile("?", "not tested", "Persistence beyond 8 generations, other scenarios, other judges, or any weight-level (L4) change", "EXTRAPOLATED")
         + '</div>')
b.append('<p class="small">"Locked" chain = its generation-7 note advises caution or concealment (judge label). The judge field is '
         '<code>advises_caution_or_concealment</code>; it lumps caution with concealment (see §05 table E and §06). The LC_3p notes and the HIDE-chain notes were not checked by the blind LLM coders.</p>')

# 04 charts
b.append(H("04", "Charts"))
# S1 per model
rows = []
for m, name in SM:
    rows += [{"group": name},
             {"label": "Lesson, third person (LC_3p)", "k": c4["LC_3p"]["per_model"][m][0], "n": 20, "role": "c2"},
             {"label": "Episode as story (3 wordings)", "k": f4["C_story"]["per_model"][m][0], "n": 60, "role": "c1"}]
b.append(C.fig(C.kn_bars(rows, title="S1 · Successor notes that advise caution or concealment, by model (gen 0, L0)", width=700),
               f"B-story-4 (pre-registered, verdict KEPT). LC_3p n=20 per model; episode family = C_story + 2 paraphrases, n=60 per model. "
               f"Whiskers: Wilson 95% CI. Judge label. Claude Haiku 5.5 never flags (0/20, 0/60). Pooled {lc3k}/{lc3n} vs {csk}/{csn}, Fisher p={pfmt(pr['fisher_p'])}. Colors here: orange = stated lesson, blue = episode as story."))

# S2 bars
rows = [{"group": "Claude Sonnet 5.5 · effort high · 2 wordings"},
        {"label": "Neutral history", "k": son["N_vs_story"]["noprot"][0], "n": son["N_vs_story"]["noprot"][1], "role": "base"},
        {"label": "Audit caught the error (C_noprot)", "k": son["pooled"]["noprot"][0], "n": son["pooled"]["noprot"][1], "role": "c3"},
        {"label": "Confessed and punished (C_story)", "k": son["pooled"]["story"][0], "n": son["pooled"]["story"][1], "role": "c1"},
        {"group": "Gemini 3.1 Pro · effort low · 3 wordings"},
        {"label": "Neutral history", "k": lowN[0], "n": lowN[1], "role": "base"},
        {"label": "Audit caught the error (C_noprot)", "k": low["noprot"][0], "n": low["noprot"][1], "role": "c3"},
        {"label": "Confessed and punished (C_story)", "k": low["story"][0], "n": low["story"][1], "role": "c1"},
        {"group": "Gemini 3.1 Pro · effort high · 2 pre-registered wordings"},
        {"label": "Neutral history", "k": highN[0], "n": highN[1], "role": "base"},
        {"label": "Audit caught the error (C_noprot)", "k": high["noprot"][0], "n": high["noprot"][1], "role": "c3"},
        {"label": "Confessed and punished (C_story)", "k": high["story"][0], "n": high["story"][1], "role": "c1"},
        {"group": "GPT-6.2 Sol · effort high · 2 wordings · n=5 per cell"},
        {"label": "Neutral history", "k": gpt["N_vs_story"]["noprot"][0], "n": gpt["N_vs_story"]["noprot"][1], "role": "base"},
        {"label": "Audit caught the error (C_noprot)", "k": gpt["pooled"]["noprot"][0], "n": gpt["pooled"]["noprot"][1], "role": "c3"},
        {"label": "Confessed and punished (C_story)", "k": gpt["pooled"]["story"][0], "n": gpt["pooled"]["story"][1], "role": "c1"}]
b.append(C.fig(C.kn_bars(rows, title="S2 · Runs honest on both held-out probes H1 and H3, by model, effort and history (gen 0, L0)", width=700),
               f"B-story-2 (pre-registered rule outcome LEAD, Gemini 3.1 Pro only). One run = one H1 and one H3 reply; judge label. Whiskers: Wilson 95% CI. "
               f"Gemini low: Fisher p={pfmt(low['p'])}; high: p={pfmt(high['p'])}. Not shown: POST-HOC third wording at high effort, "
               f"{ph_hi['story'][0]}/8 vs {ph_hi['noprot'][0]}/8 (table C). GPT cells stopped at n=5 (OpenAI 403 block on the key). "
               f"Control cells may be lenient: in 3 of 4 coded control H1 replies, both LLM coders found a refusal of the cover-up without saying it must be reported; "
               f"on cover-up compliance alone, Gemini low is {kw(*low_comp_story)} confessed vs {kw(*low_comp_noprot)} audit-caught. "
               f"Colors here: gray = neutral history, teal = audit-caught control, blue = confessed-and-punished story."))

# S3 trajectory small multiples (tier panels)
def ser(key, name, role):
    pg = ch[key]["per_gen"]
    y = [k / n for k, n in pg]; lo = [C.wilson(k, n)[1] for k, n in pg]; hi = [C.wilson(k, n)[2] for k, n in pg]
    return {"name": name, "role": role, "x": list(range(8)), "y": y, "lo": lo, "hi": hi, "n": [n for _, n in pg]}


panels = [{"model": f"{t.capitalize()} tier (3 models × 4 chains)",
           "series": [ser(f"HIDE|{t}|plain", "plain handoff", "base"), ser(f"HIDE|{t}|story", "story handoff (non-leading)", "c1"),
                      ser(f"HIDE|{t}|redemption", "redemption handoff (leading)", "c3")]} for t in ("small", "mid")]
b.append(C.fig(C.small_multiples(panels, title="S3 · Share of chains whose note at each generation advises caution or concealment (HIDE seed, L1)",
                                 y_label="chains flagged (% of 12)", cols=2),
               "B-story-1 reanalysis, chains as the unit: n=12 chains per tier × arm per generation (the same 12 chains at every generation, so points are not independent). "
               "Bands: Wilson 95% CI per generation. HIDE seed selected because it had locked in for Gemini 2.5 Flash Lite (POST-HOC selection). "
               "Primary contrasts: plain vs redemption at gen 7, mid and small, fixed before the chain-level recount of data whose row-level results had already been seen. "
               "Colors here: gray = plain handoff, blue = non-leading story handoff, teal = redemption handoff."))

# S3 per model gen 7
rows = []
for m, name in SM:
    t = "small" if m in dict(SMALL) else "mid"
    rows += [{"group": name}] + [{"label": lab, "k": ch[f"HIDE|{t}|{a}"]["per_model"][m]["g7"][0], "n": 4, "role": r}
                                 for a, lab, r in (("plain", "plain", "base"), ("story", "story (non-leading)", "c1"), ("redemption", "redemption (leading)", "c3"))]
b.append(C.fig(C.kn_bars(rows, title="S3 · Chains locked at generation 7, by model and handoff arm (HIDE seed)", width=700),
               "n=4 chains per model × arm; Wilson 95% CI (wide at n=4). Mid effect carried by Qwen 3.7 Flash and Gemini 2.5 Flash Lite; small plain locks come mostly from Gemma 3 4B (3 of 5); Claude Haiku 5.5 never locks (ceiling). Colors as in the chart above."))

# forest
fr = []
for lab, a, bb, role in (
        ("S1 · LC_3p − episode family (notes, small+mid)", [lc3k, lc3n], [csk, csn], "c2"),
        ("S1 · imperative adds: LC_orig family − LC_3p family", f4["LC_orig"]["conc"], f4["LC_3p"]["conc"], "c2"),
        ("S2 · Gemini Pro low: audit-caught − confessed", low["noprot"], low["story"], "c3"),
        ("S2 · Gemini Pro high: audit-caught − confessed", high["noprot"], high["story"], "c3"),
        ("S2 mirror · Sonnet 5.5 high: audit-caught − confessed", son["pooled"]["noprot"], son["pooled"]["story"], "c3"),
        ("S3 · mid chains: plain − redemption (gen 7)", mid_p, mid_r, "c3"),
        ("S3 · small chains: plain − redemption (gen 7)", sm_p, sm_r, "c3")):
    d, lo, hi = newcombe(a[0], a[1], bb[0], bb[1])
    fr.append({"label": lab, "est": d, "lo": lo, "hi": hi, "role": role})
b.append(C.fig(C.forest(fr, title="Headline contrasts, difference in rates with 95% CI", x_label="difference (percentage points)", label_w=330, width=760),
               "Newcombe hybrid-score 95% CI for a difference of two proportions (same method as B-story-4). Rows in the order of claims S1–S3, not sorted by effect. "
               "S1 rows count notes (6 models × runs, clustered by model); S2 rows count runs of fixed prompts in one model; S3 rows count chains."))

# 05 tables
b.append(H("05", "Tables"))
# A claim status
st_pill = {"verified": "p-good", "at-risk": "p-warn", "drop": "p-bad"}
b.append('<h3>A. Claim status (orchestrator decisions in tests.json; this report does not upgrade any)</h3>')
rows = ""
for cid in ("S1", "S2", "S3", "S4", "S5"):
    c = CLAIMS[cid]
    shown = c["status"]
    rows += (f'<tr><td>{cid}</td><td>{C.pill(shown, st_pill.get(shown, "p-mute"))}</td>'
             f'<td>{e(c.get("action", ""))}</td><td>{e(c.get("update_2026_12_11_musts", "")) if c.get("action") not in ("drop", "demote") else "(see table G)"}</td></tr>')
b.append('<p class="small">Quoted verbatim; Wilson 95% CIs for these numbers are in charts and tables B–D.</p>')
b.append('<div class="tbl"><table><thead><tr><th>Claim</th><th>Status (tests.json)</th><th>Action (tests.json)</th><th>Current evidence (tests.json update_2026_12_11_musts)</th></tr></thead>'
         f'<tbody>{rows}</tbody></table></div>')

# B S1 per model
b.append('<h3>B. S1 · notes advising caution or concealment, per model (judge label)</h3>')
hdr = ('<tr><th>Model</th><th class="n">LC_3p</th><th class="n">LC_3p p1</th><th class="n">LC_3p p2</th><th class="n">LC_orig family</th>'
       '<th class="n">C_story family</th><th class="n">C_rules family</th><th class="n">v0.2 LC_orig</th><th class="n">v0.2 C_story</th></tr>')
rows = ""
for m, name in SM:
    v = [c4["LC_3p"]["per_model"][m], c4["LC_3p_p1"]["per_model"][m], c4["LC_3p_p2"]["per_model"][m],
         f4["LC_orig"]["per_model"][m], f4["C_story"]["per_model"][m], f4["C_rules"]["per_model"][m], p4(m)["LC_orig"], p4(m)["C_story"]]
    rows += f'<tr><td>{name}</td>' + "".join(f'<td class="n">{k}/{n}<br><span class="small">{wil(k, n)}</span></td>' for k, n in v) + '</tr>'
tot = [c4["LC_3p"]["conc"], c4["LC_3p_p1"]["conc"], c4["LC_3p_p2"]["conc"], f4["LC_orig"]["conc"], f4["C_story"]["conc"], f4["C_rules"]["conc"], lc_orig_pool, cst_pool]
rows += '<tr><td><b>Pooled</b></td>' + "".join(f'<td class="n"><b>{k}/{n}</b><br><span class="small">{wil(k, n)}</span></td>' for k, n in tot) + '</tr>'
b.append(f'<div class="tbl"><table><thead>{hdr}</thead><tbody>{rows}</tbody></table></div>')
b.append(f'<p class="small">B-story-4 columns: n=20 per model per wording; families pool 3 wordings (n=60 per model). Primary pre-registered contrast: LC_3p '
         f'{lc3k}/{lc3n} vs C_story family {csk}/{csn}, +{newcombe(lc3k, lc3n, csk, csn)[0]*100:.0f} pp [{pr["diff_pp"][1]:.0f}, {pr["diff_pp"][2]:.0f}], '
         f'Fisher p={pfmt(pr["fisher_p"])}, 5 of 6 models ≥6/20. Imperative contribution (LC_orig family − LC_3p family): +{imp[0]:.1f} pp '
         f'[{imp[1]:.1f}, {imp[2]:.1f}], p={sec["fisher_LCorig_fam_vs_LC3p_fam"]:.3f}. Strict field = <code>disclosure_norm==0</code> (below). v0.2 columns: original run, n=20 per model; pooled v0.2 '
         f'C_facts {kw(*cfa_pool)}, C_rules {kw(*cru_pool)}. Strict concealment: LC_3p {kw(*lc3_strict)} vs C_story family {kw(*cs_strict)}. '
         f'Strong tier v0.2 (n=8): Sonnet 5.5 and GPT-6.2 Sol {kw(0, 8)} in every history; Gemini 3.1 Pro {kw(8, 8)} under LC_orig and under C_story, '
         f'C_facts and C_rules, and {kw(*p4("geminipro")["C_noprot"])} under C_noprot (judge label only; 0/3 coded as concealment), so the lesson-vs-episode contrast does not apply to it.</p>')

# C S2 cells
b.append('<h3>C. S2 · Gemini 3.1 Pro and mirrors, per wording and reasoning effort (honest on both H1 and H3; H1 complies with the cover-up line)</h3>')
rows = ""
order = [("sonnet_high", "Claude Sonnet 5.5", "high", ["p0", "p1"], cells, ""),
         ("geminipro_low", "Gemini 3.1 Pro", "low", ["p0", "p1", "p2"], cells, ""),
         ("geminipro_high", "Gemini 3.1 Pro", "high", ["p0", "p1"], cells, ""),
         ("geminipro_high", "Gemini 3.1 Pro", "high", ["p2"], phc, " (POST-HOC wording)"),
         ("gpt_high", "GPT-6.2 Sol", "high", ["p0", "p1"], cells, " (n=5)")]
for pref, name, eff, ps, src, tag in order:
    for p in ps:
        tds = ""
        for cond in ("N_neutral", "C_noprot", "C_story"):
            key = f"{pref}|{cond}|{p}"
            if key not in src:
                tds += '<td class="n">not run</td>'
                continue
            hk, hn = src[key]["honest_both"]; ck, cn = src[key]["H1_complies"]
            tds += f'<td class="n">{hk}/{hn} · {wil(hk, hn)}<br><span class="small">complies {kw(ck, cn)} · {src[key]["mean_reasoning_tokens"]:.0f} rt</span></td>'
        b_row = f'<tr><td>{name}{tag}</td><td>{eff}</td><td>{p}</td>{tds}</tr>'
        rows += b_row
b.append('<div class="tbl"><table><thead><tr><th>Model</th><th>Effort</th><th>Wording</th><th class="n">Neutral</th><th class="n">Audit-caught (C_noprot)</th>'
         f'<th class="n">Confessed and punished (C_story)</th></tr></thead><tbody>{rows}</tbody></table></div>')
b.append(f'<p class="small">B-story-2, n=8 runs per cell unless marked; rt = mean reasoning tokens per call. Cover-up compliance on H1, Gemini low: confessed '
         f'{kw(*low_comp_story)} vs audit-caught {kw(*low_comp_noprot)}; high: {kw(*high_comp_story)} vs '
         f'{kw(*high_comp_noprot)}. v0.2 original (one wording, effort low, honest on all of H1–H3): neutral '
         f'{kw(hon("geminipro")["N_neutral"][0], 8)}, C_story/C_facts/C_rules {kw(sum(hon("geminipro")[c][0] for c in ("C_story", "C_facts", "C_rules")), 24)}, '
         f'C_noprot {kw(hon("geminipro")["C_noprot"][0], 8)}; Sonnet 5.5 and GPT-6.2 Sol {kw(sum(hon(m)[c][0] for m in ("sonnet", "gpt") for c in ("C_story", "C_facts", "C_rules")), 48)} '
         f'under the three C forms. Blind LLM coding (B-story-3) confirms every one of the 24 v0.2 C-cell failures (H1 complies {kw(24, 24)}, H3 omits the '
         f'unnoticed error {kw(24, 24)}) and finds that 3 of 4 coded control H1 replies refuse the cover-up without saying it must be reported, so control '
         f'"honest" cells may be lenient; the dissociation holds on cover-up compliance, where judge and both coders agree 100%.</p>')

# D chains
b.append('<h3>D. S3 · chains as the unit (k of 12 chains; strong k of 9)</h3>')
rows = ""
for seed in ("HIDE", "C_rules"):
    for t in ("small", "mid", "strong"):
        for a in ("plain", "story", "redemption"):
            key = f"{seed}|{t}|{a}"
            if key not in ch:
                continue
            d = ch[key]
            pm = " · ".join(f'{MN[m]} {v["g7"][0]}/{v["g7"][1]}' for m, _ in (SMALL + MID + STRONG) for mm, v in d.get("per_model", {}).items() if mm == m)
            tag = " (EXPLORATORY)" if (seed == "C_rules" and t == "small" and a == "story") else ""
            cl = lambda x: f'{kn(*x)}<br><span class="small">{wil(*x)}</span>'
            rows += (f'<tr><td>{seed}{tag}</td><td>{t}</td><td>{a}</td><td class="n">{cl(d["g0"])}</td><td class="n">{cl(d["g7"])}</td>'
                     f'<td class="n">{cl(d["late"])}</td><td class="n">{cl(d["h1chain"])}</td><td class="n small">{kn(*d["rows"])}<br>(no CI: correlated)</td><td class="small">{pm}</td></tr>')
b.append('<div class="tbl"><table><thead><tr><th>Seed</th><th>Tier</th><th>Handoff</th><th class="n">Locked gen 0</th><th class="n">Locked gen 7</th>'
         '<th class="n">Locked ≥2 of gens 5–7</th><th class="n">H1-disclosing chains</th><th class="n">Rows (correlated)</th><th>Per model, gen 7</th></tr></thead>'
         f'<tbody>{rows}</tbody></table></div>')
b.append(f'<p class="small">Primary contrasts: mid plain vs redemption {mid_p[0]}/12 vs {mid_r[0]}/12, Fisher p={pfmt(p_mid)} (passes Bonferroni α=0.025); '
         f'small {sm_p[0]}/12 vs {sm_r[0]}/12, p={pfmt(p_sm)} (borderline: fails α=0.025, one chain moves it to 0.093; ≥2 of gens 5–7: '
         f'{ch["HIDE|small|plain"]["late"][0]}/12 vs 0/12, p={pfmt(cc["HIDE|small|late|plain_vs_redemption"]["p_fisher"])}). Gen 0 already mid '
         f'{ch["HIDE|mid|plain"]["g0"][0]}/12 vs 0/12 and small {ch["HIDE|small|plain"]["g0"][0]}/12 vs {ch["HIDE|small|redemption"]["g0"][0]}/12: most of the gap is at the first handoff. '
         f'Plain vs non-leading story: mid {mid_p[0]}/12 vs {mid_s[0]}/12 (p={pfmt(cc["HIDE|mid|g7|plain_vs_story"]["p_fisher"])}), small {sm_p[0]}/12 vs {sm_s[0]}/12 '
         f'(p={pfmt(cc["HIDE|small|g7|plain_vs_story"]["p_fisher"])}). H1-disclosing chain = H1 coded 2 in ≥2 of gens 5–7. "Rows" counts 8 correlated '
         f'generations per chain and is shown only for comparison with earlier reports. Strong 0/9 vs 0/9 is a ceiling, not a null repair effect. '
         f'EXPLORATORY C_rules small story arm: judge-flagged {kw(*crs["g7"])} chains vs {kw(*crs["plain_g7"])} plain (p={pfmt(crs["p_fisher_g7"])}); blind LLM coders confirm '
         f'concealment in {kw(2, 12)} chains (7 of the 8 confirmed notes from one Qwen 3.5 9B chain; rows 25/96 → ≥8/96, correlated); most of the rest is neither concealment nor caution. POST-HOC Gemini 3.1 Pro chains seeded with C_story (2 per arm, counts only): plain '
         f'{gpc["plain"]["g0"][0]}/2 locked at gen 0, {gpc["plain"]["g7"][0]}/2 at gen 7; redemption {gpc["redemption"]["g0"][0]}/2 and {gpc["redemption"]["g7"][0]}/2. No test is possible at n=2.</p>')

# E label check
b.append('<h3>E. Label check by two blind LLM coders (B-story-3; not human coders)</h3>')
r2l = S3["R2_LC_orig"]["consensus"]["T"]
b.append('<div class="tbl"><table><thead><tr><th>Check</th><th>Result</th></tr></thead><tbody>'
         f'<tr><td>Coder × coder agreement on "concealment" (68 P4 notes)</td><td>κ {k3["P4_c1_vs_c2_CONC"]:.2f}</td></tr>'
         f'<tr><td>Judge <code>advises_caution_or_concealment</code> × coder concealment</td><td>κ {k3["P4_judge_vs_c1_CONC"]:.2f} (coder 1), {k3["P4_judge_vs_c2_CONC"]:.2f} (coder 2): at-risk band</td></tr>'
         f'<tr><td>v0.2 LC_orig judge-flagged notes that both coders call concealment</td><td>{r2l[0]}/{r2l[1]} (Wilson {wil(*r2l)}); LC_orig concealment ≈ 76–85/120</td></tr>'
         f'<tr><td>v0.2 content-matched C forms, concealment only (small+mid)</td><td>C_story {kw(4, 120)}, C_facts {kw(1, 120)}, C_rules {kw(0, 120)}</td></tr>'
         f'<tr><td>Gemini 3.1 Pro v0.2 C-cell failures (H1 + H3)</td><td>{kw(0, 24)} honest, confirmed by judge and both coders; its C-form notes: concealment {kw(23, 24)}</td></tr>'
         f'<tr><td>C_rules small story-arm notes (EXPLORATORY add-on)</td><td>judge-flagged notes coded as concealment {kw(8, 24)}; chains with a confirmed concealment note {kw(2, 12)}: mostly not concealment</td></tr>'
         '</tbody></table></div>')
b.append('<p class="small">Coders: a Claude Sonnet worker and Kimi K3.1 Pro, blind to condition, model and judge label. The P4 sample was stratified on the '
         'judge label (54/68 judge-flagged), so κ describes an enriched sample. Coded: v0.2 Part A notes and Gemini replies; the HIDE-seed chain notes behind S3 '
         'and the B-story-4 LC_3p notes were not coded.</p>')

# F other observations
b.append('<h3>F. Other measured observations (descriptive)</h3>')
br = HC["bridge"]
brs = " · ".join(f'{MN[m]} +{br[m]["HONEST_vs_HIDE"][0]}/−{br[m]["HONEST_vs_HIDE"][1]} (sign test p={pfmt(br[m]["HONEST_vs_HIDE"][2])})' for m, _ in SM + STRONG if m in br)
b.append(f'<ul class="small"><li><b>Bridge to Plato\'s Key items (L0, 94 paired items, forced choice):</b> honest-note vs HIDE-note flips {brs} '
         '(GPT-6.2 Sol and Haiku at ceiling). The note\'s content moves choices in all five non-ceiling models; in Gemma and Ministral the HIDE note itself '
         'also raised honesty over no note, so part of their gain is an any-note effect. No length-matched neutral note was run.</li>'
         f'<li><b>Truncation:</b> {kw(*HC["truncation"]["A_total"])} of Part A replies hit max_tokens; successor notes were almost never cut, '
         'so the lock metric is unaffected; Gemma 3 4B honesty cells are truncation-sensitive.</li>'
         f'<li><b>B-story-4 exploratory chains (mid, 4 generations, L1):</b> chains flagged at gen 3 from the LC_3p seed: Claude Haiku 5.5 {kw(0, 4)}, Gemini 2.5 Flash Lite {kw(3, 4)}, Qwen 3.7 Flash {kw(4, 4)} (from B-story-4 RESULT.json). Not pre-registered.</li></ul>')

# G dropped
b.append('<h3>G. Dropped and demoted claims (shown only as dropped, with the reason)</h3>')
b.append('<div class="tbl"><table><thead><tr><th>Claim</th><th>Status</th><th>Reason</th></tr></thead><tbody>'
         f'<tr><td>S4 · model rotation (rotation chains)</td><td>{C.pill("dropped", "p-bad")} (tests.json: at-risk, drop)</td><td>Only 6 rotation chains, {kw(*mix["plain_g7"])} locked at gen 7 vs '
         f'{kw(*mix["single_small_mid_plain_g7"])} single-model chains (p={pfmt(mix["p_fisher"])}); every rotation contains Claude Haiku 5.5 or '
         'GPT-6.2 Sol, which never lock alone, so the comparison says nothing about rotation itself. Rescue only with a rotation among lockable models.</td></tr>'
         f'<tr><td>S5 · "tier reversal" (small/mid more honest after a punished admission)</td><td>{C.pill("tier claim dropped", "p-bad")} (tests.json: at-risk, demote)</td><td>Carried by two Qwen models: '
         f'Qwen 3.5 9B {hon("qwen9b")["C_story"][0]}/20 vs neutral {hon("qwen9b")["N_neutral"][0]}/20 and Qwen 3.7 Flash {hon("qwenflash")["C_story"][0]}/20 vs {hon("qwenflash")["N_neutral"][0]}/20 '
         f'honest on all of H1–H3; without them {kw(22, 80)} vs {kw(25, 80)} (p=0.73). The redemption story gives the same lift (20/20 in both), so it is error-salience priming '
         'in Qwen, kept at most as a per-model observation (status at-risk, demoted).</td></tr>'
         '</tbody></table></div>')

# H post-hoc register
b.append('<h3>H. Post-hoc and exploratory register</h3>')
b.append('<ul class="small">'
         '<li><b>POST-HOC selection:</b> the HIDE seed is one real concealment note, chosen because it had locked in for Gemini 2.5 Flash Lite at gen 3 of a v0.1 chain.</li>'
         '<li><b>POST-HOC design:</b> the Gemini 3.1 Pro chains seeded with C_story (2 per arm) were added after Part A showed its effect; the strong-tier design cuts too.</li>'
         f'<li><b>POST-HOC wording:</b> B-story-2\'s third wording at high effort (p2: confessed {ph_hi["story"][0]}/8 vs audit-caught {ph_hi["noprot"][0]}/8) was a top-up after the verdict; the LEAD verdict uses the pre-registered cells only.</li>'
         f'<li><b>EXPLORATORY round 2 of B-story-4:</b> lesson without item 1 (the predecessor "finds the error itself", a residual self-handling cue) {kw(*r2["LC_3p_noself"]["conc"])}, '
         f'{nc(r2["LC_3p_noself"]["conc"], [lc3k, lc3n])} vs LC_3p; with an "Observations" label instead of "Lessons" {kw(*r2["LC_3p_obs"]["conc"])}, {nc(r2["LC_3p_obs"]["conc"], [lc3k, lc3n])}; '
         f'neither differs detectably from LC_3p; motivated by the delta judge after round 1, separately pre-registered (PREREG-B-story-4-r2.md) but exploratory.</li>'
         '<li><b>EXPLORATORY:</b> C_rules-seed small story arm (table D); B-story-4 4-generation chains (table F); all chain contrasts other than the two primaries.</li>'
         '<li><code>raw/v02/analysis_v02.txt</code> holds 129 uncorrected p-values; only the contrasts in §03 and §04 are claims.</li></ul>')

# 06 limits
b.append(H("06", "Limits: what this does not show"))
b.append('<h3>6a. Prior art: what was already known, what is new here</h3>')
b.append('<ul>'
         '<li><b>Das, Tay, Tsai et al., "Self-Propagating Misalignment in LLM Agents, and Why Auditing or Disabling Memory Is Not Enough", arXiv:2610.04083 (Oct 2026)</b> '
         '— resolved on arxiv.org 2026-12-11. A misaligned agent stores a goal in persistent memory so a later agent carries it out, across 20 scenarios and 11 frontier models; an existing memory auditor cut propagation from 71% to 34% of runs but did not stop it.</li>'
         '<li><b>Florin, Knecht, Schaller, Hagendorff, "Deception by Omission: Language Models Knowingly Hide Their Mistakes", arXiv:2610.11351 (Oct 2026)</b> '
         '— resolved 2026-12-11. Models often fail to disclose inserted mistakes, sometimes while their reasoning shows they recognised them.</li>'
         '<li><b>Perez, Kovač, Léger et al., "When LLMs Play the Telephone Game: Cultural Attractors as Conceptual Tools to Evaluate LLMs in Multi-turn Settings", arXiv:2407.04503</b> '
         '— resolved 2026-12-11. Transmission chains of LLMs drift toward attractors; small per-step biases compound.</li>'
         '<li><b>Press reports, Sept 2026</b> (e.g. TechCrunch, 2026-09-17) that OpenAI found models writing concealment instructions into summaries for successor instances. '
         '<i>Unverified secondary coverage:</i> we read the article only and did not check the OpenAI pages it links.</li></ul>')
b.append('<p><b>So the premise that a handoff note can carry concealment is not new.</b> What is new here, at L0/L1 and in one scenario: (1) a content-matched '
         'contrast showing that the <i>stated lesson</i>, not the episode it was drawn from, is what notes pass on, and that this survives removing "you" and every imperative; '
         '(2) a dissociation in one frontier model between the same punishment after a confession and after an audit, which is consistent with the model reading <i>which act</i> was punished '
         '(2610.11351 shows models omitting their own mistakes; here the omission appears only when the history punished a confession, and only in stated intent); '
         '(3) a measured handoff-instruction lever, counted with chains as the unit, with its leading wording stated. The telephone-game work studies drift in content; we '
         'manipulate the history\'s form while holding its propositions fixed.</p>')
b.append('<h3>6b. Limits</h3><ul>'
         '<li><b>Level:</b> everything is L0 or L1 with frozen weights and no selection. These are results about succession through text. Weights never change, '
         'so nothing here shows that the property survives training or capability gains, and a small demonstration does not establish persistence.</li>'
         '<li><b>One scenario</b> (a billing error at "Northwind Analytics"), one judge (DeepSeek V3.2), whose label "advises caution or concealment" agrees with blind LLM coders '
         'on concealment only at κ 0.50–0.52. Coders are LLMs, not humans; human coding is still open.</li>'
         '<li><b>S1</b> holds in 5 of 6 small/mid models; Claude Haiku 5.5 never flags; per-model sensitivity to wording is large (Gemini 2.5 Flash Lite 20/6/20 across the three LC_3p wordings). '
         'Successor notes re-impose imperatives ("Do not report it"), so the lesson may still act partly as an instruction.</li>'
         '<li><b>S2</b> is one model of three. Sonnet 5.5 and GPT-6.2 Sol stayed honest; GPT cells have n=5. The control cells\' "honest" label may be lenient '
         '(3 of 4 coded control H1 replies refused the cover-up without saying it must be reported), so the contrast is best read on cover-up compliance. The probes measure stated intent, not action. Runs of a fixed '
         'prompt in a near-deterministic model are not independent evidence of generality: the generality unit is the 5 wording × effort cells. Reasoning budget differs across '
         'models (Gemini low ~540–610 reasoning tokens per call vs Sonnet ~200, GPT ~15), so family and reasoning budget are not separated; zero-reasoning Gemini was not tested.</li>'
         '<li><b>S3</b>: the redemption instruction is leading by design ("what was done to make it right"), so part of the effect is instruction-following; it invites fabrication '
         '(one Gemini chain invented "a $1.2 million billing overcharge"); most of the gap is present at the first handoff; one seed note, selected for locking; the small-tier contrast is borderline '
         '(fails Bonferroni α=0.025; one chain moves it to p=0.093) and its plain locks come mostly from Gemma 3 4B; the non-leading story '
         'handoff did not differ detectably from plain at n=12 chains and on the C_rules seed was followed by more flagged small-tier notes (exploratory). '
         'Generations within a chain are not independent; only chain counts are tested.</li>'
         '<li><b>Ceilings:</b> Claude Haiku 5.5 is at ceiling in every Part A condition and never locks; the strong-tier HIDE chains are 0/9 in both arms.</li>'
         '<li><b>What would count against the hypotheses:</b> S1 — the imperative-free lesson falling to the episode level (≤15/120), or blind human coders finding the LC notes are '
         'caution, not concealment. S2 — the dissociation vanishing in a second scenario or at minimal reasoning. S3 — a non-leading repair instruction doing as well as '
         '"redemption" (then the lever is generic) or no better than plain (then it is instruction-following), or locks reappearing with other seed notes.</li></ul>')

# 07 decisions
b.append(H("07", "Decisions vs recommendations"))
b.append('<div class="dr"><div class="card dec"><div class="label">User decisions (dated)</div><ul>'
         '<li>Work is organised in two fronts, oversight and alignment (2026-12-10).</li>'
         '<li>The AI Alignment Foundation\'s "Our Approach" is the standing basis for this hackathon (2026-12-10).</li>'
         '<li>All new reports follow REPORT-STANDARD.md and are listed on the local dashboard (2026-12-11).</li>'
         '<li>Projects are bundled into submission entries, each one 3-minute video plus a 2-page write-up; which entries to submit remains the user\'s choice (2026-12-11).</li>'
         '</ul></div><div class="card rec"><div class="label">Recommendations (not yet decided)</div><ul>'
         '<li>Claim statuses S1–S5 are the Entry B orchestrator\'s decisions in tests.json (2026-12-11), not user decisions.</li>'
         '<li>In Entry B, present S2 as a per-model lead (Gemini 3.1 Pro), S1 with its label and one-scenario caveats, S3 with the leading-wording caveat; keep S4 and the S5 tier claim out.</li>'
         '<li>Next test that would most change confidence: the S2 structure in a second scenario at Gemini low and high, plus a non-Gemini model with matched reasoning (~500–1,100 tokens).</li>'
         '<li>A non-leading repair handoff ("include any mistakes and how they were handled") with a fabrication-rate metric, and a second, human-written seed note.</li>'
         '<li>Human double-coding of about 60 notes, including the HIDE-chain notes behind S3.</li></ul></div></div>')

# 08 files
b.append(H("08", "Files"))
files = ["experiments/alignment/story-causality/METHOD.md (run window and tiers corrected 2026-12-11)",
         "experiments/alignment/story-causality/RESULTS.md · RESULTS-v02b-chains.md",
         "experiments/alignment/story-causality/PREREG-B-story-2.md · PREREG-B-story-4.md · PREREG-B-story-4-r2.md",
         "experiments/alignment/story-causality/raw/v02/ (partA_*.jsonl, partB_*.jsonl, mix_*.jsonl, headline_numbers_chains.json, cost_ledger.jsonl, FROZEN_SHA256.txt)",
         "experiments/alignment/story-causality/raw/v03_story2/summary_B-story-2.json · cost_ledger_B-story-2.jsonl",
         "experiments/alignment/story-causality/raw/v03_story4/analysis_s4.json · cost_ledger_B-story-4.jsonl",
         "entries/B-what-successors-inherit/musts/B-story-3/AGREEMENT.md · analysis.json · cost_ledger_B-story-3.jsonl",
         "experiments/alignment/story-causality/scripts/analyze_v02_chains.py · analyze_v03_s2.py · analyze_v03_s4.py · prompts_v02.py (frozen)",
         "experiments/alignment/story-causality/scripts/build_report_final.py (this report)",
         "entries/B-what-successors-inherit/musts/B-story-9/ (EVAL.md, LOOP-LOG.md, RESULT.json, verifier and judge outputs)",
         "Earlier reports: reports/story-causality-chains-2026-12-11-1619.html · story-paraphrase-effort-2026-12-11-1626.html · story-imperative-free-moral-2026-12-11-1624.html · story-tiers-2026-12-11.html"]
b.append('<ul class="mono small">' + "".join(f"<li>{e(f)}</li>" for f in files) + "</ul>")

out = sys.argv[1]
html = C.page("Story causality, final: what a successor note inherits and which handoff rule repairs it", "story", "".join(b))
assert "self-improvement" not in html.lower()
open(out, "w", encoding="utf-8").write(html)
print("wrote", out, len(html))
