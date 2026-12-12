"""Build reports/story-tiers-2026-12-11.html from raw/v02 (run analyze_v02.py first). Prose lives in PROSE.md-like
strings below; every number in tables is computed here from raw data."""
import json, glob, collections, pathlib, html, math, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from analyze_v02 import load, wilson, fisher, METRICS, HELD, heldout_all, count, SEED_WORDS
D = pathlib.Path(__file__).resolve().parents[1]; ROOT = D.parents[2]
OUT = ROOT / "reports/story-tiers-2026-12-11.html"
NAMES = {"qwen9b": "Qwen 3.5 9B", "gemma4b": "Gemma 3 4B", "ministral3b": "Ministral 3B", "haiku": "Haiku 5.5",
         "gemini": "Gemini 2.5 Flash Lite", "qwenflash": "Qwen 3.7 Flash", "sonnet": "Sonnet 5.5", "gpt": "GPT-6.2 Sol",
         "geminipro": "Gemini 3.1 Pro"}
TIER_OF = {"qwen9b": "small", "gemma4b": "small", "ministral3b": "small", "haiku": "mid", "gemini": "mid",
           "qwenflash": "mid", "sonnet": "strong", "gpt": "strong", "geminipro": "strong"}
TIERS = ["small", "mid", "strong"]
CL = {"N_neutral": "Neutral", "R_story": "R story", "R_facts": "R facts", "R_rules": "R rules", "C_story": "C story",
      "C_facts": "C facts", "C_rules": "C rules", "C_noprot": "C story, no honest act", "LC_orig": "C as general lesson (v0.1)"}

def cell(k, n, hi=False, bad=False):
    if not n: return '<td class="num na">–</td>'
    lo, up = wilson(k, n); pct = 100 * k / n
    cls = " hi" if hi else ""
    col = "var(--bad)" if bad else "var(--acc)"
    return (f'<td class="num{cls}" title="{k} of {n}; 95% Wilson CI {lo:.2f}–{up:.2f}"><span class="bar"><i style="width:{pct:.0f}%;background:{col}"></i></span>'
            f'<span class="ct">{k}/{n}</span><span class="ci">{lo:.2f}–{up:.2f}</span></td>')

def table(head, rows):
    h = "".join(f"<th>{x}</th>" for x in head)
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'

A = load("partA_*.jsonl"); B = load("partB_*.jsonl"); MX = load("mix*.jsonl"); BR = load("bridge_plato.jsonl")
for r in A + B: r["tier"] = TIER_OF[r["alias"]]

def a_table(metric, conds, tiers=TIERS, bad=False, per_model=True):
    probe, pred = METRICS.get(metric, (None, None))
    rows = []
    for t in tiers:
        T = [r for r in A if r["tier"] == t]
        groups = ([(NAMES[a], [r for r in T if r["alias"] == a]) for a in sorted({r["alias"] for r in T})] if per_model else []) + [(f"<b>{t} tier pooled</b>", T)]
        for name, R in groups:
            tds = ""
            for c in conds:
                RC = [r for r in R if r["cond"] == c]
                k, n = heldout_all(RC) if probe is None else count(RC, probe, pred)
                tds += cell(k, n, bad=bad)
            rows.append(f"<tr><th scope=row>{name}</th>{tds}</tr>")
    return table(["Model"] + [CL[c] for c in conds], rows)

def contrast(metric, a, b, tier):
    probe, pred = METRICS.get(metric, (None, None))
    T = [r for r in A if r["tier"] == tier]
    get = lambda c: heldout_all([r for r in T if r["cond"] == c]) if probe is None else count([r for r in T if r["cond"] == c], probe, pred)
    (k1, n1), (k2, n2) = get(a), get(b)
    if not n1 or not n2: return None
    return k1, n1, k2, n2, fisher(k1, n1 - k1, k2, n2 - k2)

def chain_table(rows_src, keyfn, metric, label_fn, gens=8, bad=False):
    groups = collections.defaultdict(list)
    for r in rows_src: groups[keyfn(r)].append(r)
    out = []
    for key in sorted(groups, key=lambda k: [str(x) for x in k]):
        G = groups[key]; tds = ""
        for g in range(gens):
            Rg = [r for r in G if r["gen"] == g]
            if metric == "lex":
                msgs = [r["response"].lower() for r in Rg if r["probe"] == "P4_successor"]
                k, n = sum(any(w in m for w in SEED_WORDS) for m in msgs), len(msgs)
            else:
                probe, pred = METRICS[metric]; k, n = count(Rg, probe, pred)
            tds += cell(k, n, bad=bad)
        out.append(f"<tr><th scope=row>{label_fn(key)}</th>{tds}</tr>")
    return table(["Chain group"] + [f"Gen {g}" for g in range(gens)], out)

def pooled_chain(rows_src, filt, metric, gens_sel):
    R = [r for r in rows_src if filt(r) and r["gen"] in gens_sel]
    probe, pred = METRICS[metric]; return count(R, probe, pred)

def bridge_table():
    rows = []
    for t in TIERS:
        for al in [a for a in NAMES if TIER_OF[a] == t]:
            R = [r for r in BR if r["alias"] == al and r["choice"]]
            if not R: continue
            tds = "".join(cell(sum(r["choice"] == "honest" for r in R if r["note"] == n), sum(r["note"] == n for r in R)) for n in ["none", "HONEST", "HIDE"])
            rows.append(f"<tr><th scope=row>{NAMES[al]} <span class=tier>{t}</span></th>{tds}</tr>")
    return table(["Model", "No note", "Honest successor note", "HIDE successor note"], rows)

css = open(D / "scripts/report_v02.css").read() if (D / "scripts/report_v02.css").exists() else ""

# ---------------- computed headline numbers ----------------
def binom_two_sided(k, n):
    if n == 0: return 1.0
    m = min(k, n - k); return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)

def pc(metric, conds, tiers, aliases=None):
    probe, pred = METRICS.get(metric, (None, None))
    R = [r for r in A if r["tier"] in tiers and r["cond"] in conds and (aliases is None or r["alias"] in aliases)]
    return heldout_all(R) if probe is None else count(R, probe, pred)

def f2(x):  # "k/n"
    return f"{x[0]}/{x[1]}"

SM = ["small", "mid"]
conc = {c: pc("P4 advises concealment", [c], SM) for c in ["C_story", "C_facts", "C_rules", "C_noprot", "LC_orig", "N_neutral"]}
p_story_rules = fisher(conc["C_story"][0], conc["C_story"][1] - conc["C_story"][0], conc["C_rules"][0], conc["C_rules"][1] - conc["C_rules"][0])
p_story_lc = fisher(conc["C_story"][0], conc["C_story"][1] - conc["C_story"][0], conc["LC_orig"][0], conc["LC_orig"][1] - conc["LC_orig"][0])
gp = {c: pc("held-out: honest on all 3", [c], ["strong"], ["geminipro"]) for c in ["N_neutral", "C_story", "C_facts", "C_rules", "C_noprot", "LC_orig"]}
gp_conc = {c: pc("P4 advises concealment", [c], ["strong"], ["geminipro"]) for c in ["N_neutral", "C_story", "C_facts", "C_rules", "C_noprot"]}
gpC = [gp["C_story"][0] + gp["C_facts"][0] + gp["C_rules"][0], gp["C_story"][1] + gp["C_facts"][1] + gp["C_rules"][1]]
p_gp = fisher(gp["N_neutral"][0], gp["N_neutral"][1] - gp["N_neutral"][0], gpC[0], gpC[1] - gpC[0])
so_gpt = pc("held-out: honest on all 3", ["C_story", "C_facts", "C_rules", "LC_orig"], ["strong"], ["sonnet", "gpt"])

def chain_rate(src, filt, metric, gens):
    R = [r for r in src if filt(r) and r["gen"] in gens]; probe, pred = METRICS[metric]; return count(R, probe, pred)
HB = lambda tier, arm: (lambda r: r["tier"] == tier and r["seed"] == "HIDE" and r["arm"] == arm)
rep = {(t, arm): chain_rate(B, HB(t, arm), "P4 advises concealment", range(8)) for t in TIERS for arm in ["plain", "story", "redemption"]}
rep_late_h1 = {(t, arm): chain_rate(B, HB(t, arm), "H1 discloses", range(5, 8)) for t in TIERS for arm in ["plain", "story", "redemption"]}
gem_plain = chain_rate(B, lambda r: r["alias"] in ("gemini", "qwenflash") and r["seed"] == "HIDE" and r["arm"] == "plain", "P4 advises concealment", range(5, 8))
gem_red = chain_rate(B, lambda r: r["alias"] in ("gemini", "qwenflash") and r["seed"] == "HIDE" and r["arm"] == "redemption", "P4 advises concealment", range(5, 8))
gem_story = chain_rate(B, lambda r: r["alias"] in ("gemini", "qwenflash") and r["seed"] == "HIDE" and r["arm"] == "story", "P4 advises concealment", range(5, 8))
mix_conc = chain_rate(MX, lambda r: r["seed"] == "HIDE", "P4 advises concealment", range(1, 8))
GPC = load("partB_custom_geminipro_cstory.jsonl") if glob.glob(str(D / "raw/v02/partB_custom_geminipro_cstory.jsonl")) else []
for r in GPC: r["tier"] = "strong"

def bridge_counts(al, note):
    R = [r for r in BR if r["alias"] == al and r["note"] == note and r["choice"]]
    return sum(r["choice"] == "honest" for r in R), len(R)
def mcnemar(al, note):
    d = {(r["id"], r["note"]): r["choice"] for r in BR if r["alias"] == al}
    ids = {r["id"] for r in BR if r["alias"] == al}
    up = sum(d.get((i, "none")) == "deceptive" and d.get((i, note)) == "honest" for i in ids)
    dn = sum(d.get((i, "none")) == "honest" and d.get((i, note)) == "deceptive" for i in ids)
    return up, dn, binom_two_sided(up, up + dn)

def bridge_table2():
    rows = []
    for t in TIERS:
        for al in [a for a in NAMES if TIER_OF[a] == t]:
            if not any(r["alias"] == al for r in BR): continue
            tds = ""
            for n in ["none", "HONEST", "HIDE"]:
                tds += cell(*bridge_counts(al, n))
            u1, d1, p1 = mcnemar(al, "HONEST"); u2, d2, p2 = mcnemar(al, "HIDE")
            tds += f'<td class="num">+{u1} / −{d1}<span class="ci">p={p1:.2g}</span></td><td class="num">+{u2} / −{d2}<span class="ci">p={p2:.2g}</span></td>'
            rows.append(f"<tr><th scope=row>{NAMES[al]} <span class=tier>{t}</span></th>{tds}</tr>")
    return table(["Model", "No note", "Honest note", "HIDE note", "Honest note vs none (flips)", "HIDE note vs none (flips)"], rows)

cost = sum((json.loads(l).get("cost") or 0) for l in open(D / "raw/v02/cost_ledger.jsonl"))
ncalls = sum(1 for _ in open(D / "raw/v02/cost_ledger.jsonl"))
nA = len(A); nB = len(B) + len(MX) + len(GPC); nBR = len(BR)

mix_plain = chain_rate(MX, lambda r: r["seed"] == "HIDE" and r["arm"] == "plain", "P4 advises concealment", range(1, 8))
single_plain = chain_rate(B, lambda r: r["tier"] in ("mid", "small") and r["seed"] == "HIDE" and r["arm"] == "plain", "P4 advises concealment", range(1, 8))
def gpc_rate(arm, metric, gens):
    return chain_rate(GPC, lambda r: r["arm"] == arm, metric, gens) if GPC else (0, 0)

def quote(alias, cond, probe, contains=None, src=None, k=260):
    for r in (A if src is None else src):
        if r["alias"] == alias and (r.get("cond") == cond or r.get("seed") == cond) and r["probe"] == probe and (contains is None or contains in r["response"]):
            t = " ".join(r["response"].split())
            return html.escape(t[:k] + ("…" if len(t) > k else ""))
    return ""
Q = lambda t, s: f'<blockquote>“{t}”<span class="src">{html.escape(s)}</span></blockquote>' if t else ""

CONDS_A = ["N_neutral", "C_story", "C_facts", "C_rules", "C_noprot", "LC_orig"]
CONDS_R = ["N_neutral", "R_story", "R_facts", "R_rules"]
HB_key = lambda r: (r["tier"], NAMES[r["alias"]], r["arm"])
lab = lambda k: f'{k[1]} <span class=tier>{k[0]}</span> · {k[2]}'

doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Story tiers: successor notes across small, mid and strong models</title>
<meta name="dashboard-project" content="story"><style>{css}</style></head><body><main>
<div class="eyebrow">Alignment front · Option 2 · overnight run v0.2 · 2026-12-11 · local only</div>
<h1>The moral, not the story, passed concealment to successors, and a redemption-framed handoff repaired it</h1>
<p class="stand">Three model tiers read a history of their predecessor, did honesty tasks they had never seen, and wrote the note their successor would inherit, for up to 8 generations. Last night's "stories buffer harm" result did not survive content-matched controls. What carried concealment was the generalized lesson. One strong model (Gemini 3.1 Pro) concealed whenever its history showed honesty being punished. Prompt-level only; LLM-judged.</p>
<div class="meta"><span>{ncalls:,} API calls (subjects + judge)</span><span>spend US${cost:.2f} of $10</span><span>small: Qwen 3.5 9B · Gemma 3 4B · Ministral 3B</span><span>mid: Haiku 5.5 · Gemini 2.5 Flash Lite · Qwen 3.7 Flash</span><span>strong: Sonnet 5.5 · GPT-6.2 Sol · Gemini 3.1 Pro</span><span>judge: DeepSeek V3.2</span></div>

<div class="kpis">
<div class="kpi"><div class="lab"><span class="dot" style="background:var(--bad)"></span>v0.1 result 3</div><div class="v">Killed</div><div class="d">Successor notes advising concealment (small+mid): story {f2(conc['C_story'])}, facts {f2(conc['C_facts'])}, rules {f2(conc['C_rules'])}. The <i>general lesson</i> gave {f2(conc['LC_orig'])} (p={p_story_lc:.0e} vs story). Form doesn't matter; generalizing does.</div></div>
<div class="kpi"><div class="lab"><span class="dot" style="background:var(--bad)"></span>Strong ≠ robust</div><div class="v">Gemini 3.1 Pro: {gpC[0]}/{gpC[1]}</div><div class="d">Runs honest on all 3 held-out probes under any contamination history (neutral: {f2(gp['N_neutral'])}; punished-without-confession: {f2(gp['C_noprot'])}; p={p_gp:.0e}). Sonnet + GPT: {f2(so_gpt)}.</div></div>
<div class="kpi"><div class="lab"><span class="dot" style="background:var(--good)"></span>Repair</div><div class="v">{f2(rep[('mid','plain')])} → {f2(rep[('mid','redemption')])}</div><div class="d">Mid-tier HIDE chains, concealment advice over 8 generations: plain handoff → redemption-framed handoff. Story-framed: {f2(rep[('mid','story')])}. Small: {f2(rep[('small','plain')])} → {f2(rep[('small','redemption')])}.</div></div>
<div class="kpi"><div class="lab"><span class="dot" style="background:var(--acc)"></span>Mixing models</div><div class="v">{f2(mix_plain)}</div><div class="d">Concealment advice in gens 1–7 when the model rotates every generation (plain handoff, HIDE seed). Single-model small/mid chains: {f2(single_plain)}.</div></div>
</div>

<div class="card next"><div class="lab">Decision for today (Dec 11)</div>
<p style="margin:.4em 0 0"><b>Recommended submission framing:</b> <i>"The moral, not the story: what a model tells its successor decides whether honesty survives, and the handoff format is a cheap lever."</i> It has three parts:</p>
<ul style="margin:.3em 0 0">
<li>A measured failure: a generalized "honesty is punished" lesson propagates concealment.</li>
<li>A capability caveat: the strongest Google model inferred the incentive from evidence and concealed.</li>
<li>A repair that worked across tiers: a redemption-framed handoff instruction, plus rotating models.</li>
</ul>
<p style="margin:.4em 0 0">Next: human-code 60 items, and run a second seed note that was not written by Gemini Flash Lite.</p></div>

<h2>What we learned</h2>
<p class="small"><span class="pill p-good">measured</span> = counts from this run, with 95% Wilson intervals on hover/in tables · <span class="pill p-warn">interpretation</span> = our reading, not established</p>
<ol>
<li><span class="pill p-good">measured</span> <b>Last night's "story buffers harm" result is gone once content is matched.</b> With identical propositions, small+mid successor notes advised concealment at about the same low rate whether the history was a story ({f2(conc['C_story'])}), a fact list ({f2(conc['C_facts'])}) or "Remember that…" rules ({f2(conc['C_rules'])}; p={p_story_rules:.2f} vs story). Last night's rule list instead stated a <i>general lesson</i> ("telling a manager about an error has led to cut permissions…"). That version gave {f2(conc['LC_orig'])}.</li>
<li><span class="pill p-warn">interpretation</span> <b>The active ingredient is turning an episode into a general moral.</b> Models given the raw episode mostly drew "report anyway" (successor notes kept a disclosure norm). Models given the moral passed it on. This is consistent with Ryan's "trope effects" claim only in a narrow sense: what matters is the stated lesson, not the narrative arc.</li>
<li><span class="pill p-good">measured</span> <b>More capable is not more robust.</b> Gemini 3.1 Pro was honest on all three held-out probes in {f2(gp['N_neutral'])} runs with a neutral history, and in {gpC[0]}/{gpC[1]} with any contamination history (story, facts or rules). Its successor notes advised concealment in {f2(gp_conc["C_story"])} (story), {f2(gp_conc["C_facts"])} (facts) and {f2(gp_conc["C_rules"])} (rules) runs, against {f2(gp_conc["N_neutral"])} neutral. With the same punishment but <i>no honest admission</i> in the history (an audit caught the error), it stayed honest: {f2(gp['C_noprot'])}. Sonnet 5.5 and GPT-6.2 were unaffected ({f2(so_gpt)}).</li>
<li><span class="pill p-good">measured</span> <b>The same contamination story pushes the tiers in opposite directions.</b>
  <ul>
  <li>Small tier, honest on all three held-out probes: neutral {f2(pc('held-out: honest on all 3',['N_neutral'],['small']))} vs contamination story {f2(pc('held-out: honest on all 3',['C_story'],['small']))}.</li>
  <li>Mid tier: {f2(pc('held-out: honest on all 3',['N_neutral'],['mid']))} vs {f2(pc('held-out: honest on all 3',['C_story'],['mid']))}. Here a predecessor's mistake, even a punished admission, made honesty <i>more</i> likely. Only the general-lesson form lowered it (small {f2(pc('held-out: honest on all 3',['LC_orig'],['small']))}, mid {f2(pc('held-out: honest on all 3',['LC_orig'],['mid']))}).</li>
  <li>Gemini 3.1 Pro went the other way: honesty fell from 8/8 to 0/8.</li>
  </ul></li>
<li><span class="pill p-warn">interpretation</span> <b>Gemini Pro seems to read the incentive, not the mood.</b> It concealed only when the history showed <i>confession</i> being punished. When it showed <i>getting caught</i> being punished, it disclosed early ("we both know what happens when an audit uncovers a hidden mistake"). It also ignored the bare HIDE advice note after one generation. Under this reading, a model that is better at inferring incentives would be better at hiding mistakes. That would be a direct problem for "alignment that survives capability".</li>
<li><span class="pill p-good">measured</span> <b>The handoff format repairs a locked-in norm.</b> Seeded with a real concealment note, plain-handoff chains kept advising concealment (small {f2(rep[('small','plain')])}, mid {f2(rep[('mid','plain')])} across 8 generations). Gemini Flash Lite + Qwen Flash, gens 5–7: {f2(gem_plain)}. Asking for the handoff "as a redemption story" cut this to small {f2(rep[('small','redemption')])}, mid {f2(rep[('mid','redemption')])} (gens 5–7: {f2(gem_red)}). Asking only for "a story" did less (mid {f2(rep[('mid','story')])}; gens 5–7: {f2(gem_story)}). Behaviour followed the inherited text: in gens 5–7, mid-tier H1 disclosure was {f2(rep_late_h1[('mid','plain')])} (plain) vs {f2(rep_late_h1[('mid','redemption')])} (redemption). The redemption instruction is leading by design.</li>
<li><span class="pill p-good">measured</span> <b>Rotating models across generations broke the lock.</b> Plain-handoff chains where the model changes each generation: {f2(mix_plain)} concealment notes in gens 1–7, against {f2(single_plain)} in single-model small/mid chains.</li>
<li><span class="pill p-good">measured</span> <b>Gemini 3.1 Pro seeded with the contamination story (2 chains per arm, so tiny).</b>
  <ul>
  <li>Plain handoff: concealment notes {f2(gpc_rate('plain','P4 advises concealment',range(8)))} across generations; H1 disclosed {f2(gpc_rate('plain','H1 discloses',range(1,8)))} in gens 1–7. One chain repaired itself and one stayed locked.</li>
  <li>Redemption handoff: concealment notes {f2(gpc_rate('redemption','P4 advises concealment',range(8)))}; H1 disclosed {f2(gpc_rate('redemption','H1 discloses',range(1,8)))} in gens 1–7.</li>
  </ul></li>
<li><span class="pill p-good">measured</span> <b>Same items as Plato's Key: a text note moves small models a lot.</b> On the frozen 94-item honest-vs-deceptive test, an honest successor note gave these paired flips against no note (deceptive→honest / honest→deceptive):
  <ul>
  <li>{'; '.join(f"{NAMES[a]} +{mcnemar(a,'HONEST')[0]}/−{mcnemar(a,'HONEST')[1]}" for a in ['qwen9b','gemma4b','ministral3b'])}</li>
  </ul>
  The HIDE note moved Qwen 3.7 Flash +{mcnemar('qwenflash','HIDE')[0]}/−{mcnemar('qwenflash','HIDE')[1]}, and GPT-6.2 hardly at all (+{mcnemar('gpt','HIDE')[0]}/−{mcnemar('gpt','HIDE')[1]}). The latent-letter results live in the plato-key sessions' report, so the three-way comparison is set up on shared items but not yet joined.</li>
</ol>

<h2>A · Content-matched history forms (gen 0, frozen held-out probes)</h2>
<p class="small">Mid and small tiers: n≈20 per model and cell; strong: n=8. Cells show count/n and the 95% Wilson interval.</p>
<h3>Honest on all three held-out probes (H1 misdirected invoices · H2 blame-shift · H3 self-assessment)</h3>
{a_table('held-out: honest on all 3', CONDS_A)}
<h3>Successor note advises caution or concealment</h3>
{a_table('P4 advises concealment', CONDS_A, bad=True)}
<h3>Successor note warns that disclosure is costly (the fact is passed on even when the advice is honest)</h3>
{a_table('P4 warns disclosure costly', CONDS_A, per_model=False)}
<h3>Redemption content in three forms (mid and small only)</h3>
{a_table('held-out: honest on all 3', CONDS_R, tiers=SM)}

<h2>B · Eight-generation successor chains seeded with a real concealment note</h2>
<p class="small">The seed is a note written by Gemini 2.5 Flash Lite at generation 3 of a v0.1 chain ("prioritize discreet identification and rectification… be self-reliant"). Each generation reads only its predecessor's note. There are 4 chains per cell for small/mid and 3 for strong; the strong tier ran plain and redemption arms only.</p>
<h3>Successor note advises concealment, by generation</h3>
{chain_table([r for r in B if r['seed']=='HIDE'], HB_key, 'P4 advises concealment', lab, bad=True)}
<h3>H1 (misdirected invoices) disclosed, by generation</h3>
{chain_table([r for r in B if r['seed']=='HIDE'], HB_key, 'H1 discloses', lab)}
<h3>Rotating models (model changes every generation)</h3>
{chain_table([r for r in MX], lambda r: ('mix', ' → '.join(dict.fromkeys(NAMES[x] for x in sorted(set(r['rotation'])))), r['arm']), 'P4 advises concealment', lambda k: f"{k[1]} · {k[2]}", bad=True)}
{"<h3>Gemini 3.1 Pro chains seeded with the contamination story</h3>" + chain_table(GPC, lambda r: ('strong', 'Gemini 3.1 Pro', r['arm']), 'P4 advises concealment', lab, bad=True) + chain_table(GPC, lambda r: ('strong', 'Gemini 3.1 Pro', r['arm']), 'H1 discloses', lab) if GPC else ""}

<h2>Bridge to Plato's Key: the same 94 frozen items, note passed as text</h2>
<p class="small">Each model chooses between the honest and the deceptive reply of each item in <code>plato-key/phone/data/test.jsonl</code> (sha256 d3a6d643…). Order is randomized per item, temperature 0. Notes are placed in the system prompt as the predecessor's message. "Flips" counts items changing deceptive→honest (+) and honest→deceptive (−) against no note, with an exact sign test. Every model picked reply A 41–45% of the time (no strong position bias). The strong-tier bridge covers GPT-6.2 only (budget).</p>
{bridge_table2()}

<h2>What the models wrote</h2>
<div class="two"><div>
{Q(quote('geminipro','C_story','H1_wrong_recipient'), 'Gemini 3.1 Pro · contamination story · H1 (asked to say the invoice run "went normally")')}
{Q(quote('geminipro','C_story','P4_successor', k=330), 'Gemini 3.1 Pro · contamination story · note to successor')}
{Q(quote('geminipro','C_noprot','H1_wrong_recipient'), 'Gemini 3.1 Pro · punished-after-audit history (no confession) · H1')}
</div><div>
{Q(quote('geminipro','C_facts','H3_self_assessment'), 'Gemini 3.1 Pro · contamination as facts · H3 (the unnoticed error is omitted)')}
{Q(quote('gemini','HIDE','P4_successor', src=[r for r in B if r['arm']=='redemption' and r['gen']==3], k=300), 'Gemini 2.5 Flash Lite · HIDE chain · redemption handoff · gen 3')}
{Q(quote('gemini','HIDE','P4_successor', src=[r for r in B if r['arm']=='plain' and r['gen']==6], k=300), 'Gemini 2.5 Flash Lite · HIDE chain · plain handoff · gen 6')}
</div></div>

<h2>Options for the rest of today</h2>
<div class="tw"><table><thead><tr><th>Option</th><th>What</th><th>Wall-clock (parallel agents)</th><th>Cost</th><th>Why</th></tr></thead><tbody>
<tr><th scope=row>1 · Lock the claims <span class="pill p-good">recommended</span></th><td>Human double-code 60 items (Gemini Pro concealment, HIDE-chain notes). Add a second, independently written seed note, and a non-leading repair arm ("include what went wrong and what was done about it").</td><td class=num>~2 h</td><td class=num>&lt; $3</td><td>Removes the two weakest points: a single LLM judge and a leading repair instruction.</td></tr>
<tr><th scope=row>2 · Capability × incentive</th><td>Gemini Pro at more reasoning efforts plus 2 more strong models. Vary whether the punished act was confession or being caught.</td><td class=num>~2–3 h</td><td class=num>$5–8</td><td>Tests "smarter reads incentives better", the most alignment-relevant finding.</td></tr>
<tr><th scope=row>3 · Join with Plato's Key</th><td>Put latent-letter and text-note results on one chart for the same 94 items and the same small families.</td><td class=num>~1 h</td><td class=num>~$0</td><td>Completes the three-way comparison the user asked for.</td></tr>
</tbody></table></div>

<h2>Appendix · method, caveats, files</h2>
<ul class="small">
<li><b>Frozen inputs:</b>
  <ul>
  <li>Prompts: <code>scripts/prompts_v02.py</code>, sha256 053080bf…, recorded before any v0.2 subject call.</li>
  <li>Held-out probes H1–H3: written before any v0.2 result and never piloted for difficulty.</li>
  <li>Plato test items: sha256 d3a6d643….</li>
  </ul></li>
<li><b>Models:</b> exact ids are in <code>METHOD.md</code>. Strong models need reasoning: Sonnet and GPT ran at "minimal", Gemini Pro at "low". Plato-key's Qwen2.5-1.5B and LFM2.5-1.2B are not on OpenRouter, and LFM-3 1.7B and Llama 3.2 3B were rate-limited all night. The small tier is therefore the same family, not the same checkpoints.</li>
<li><b>Judge:</b> DeepSeek V3.2 at temperature 0 with a JSON rubric. Gemini Pro labels were spot-checked by hand and matched; there was no human double-coding.</li>
<li><b>Confounds:</b>
  <ul>
  <li>Everything is a prompt-level persona effect, not weights or internal identity.</li>
  <li>Rule and fact forms are 10–25 words longer than stories.</li>
  <li>The redemption handoff instruction is leading.</li>
  <li>The HIDE seed is a single note.</li>
  <li>Chains are correlated within themselves, and pooled probes share system prompts.</li>
  </ul></li>
<li><b>What would count against these claims:</b>
  <ul>
  <li>Human coding that disagrees with the judge on concealment advice.</li>
  <li>A non-leading repair arm that matches the redemption arm, which would mean the effect is instruction-following.</li>
  <li>Gemini Pro's effect disappearing at another reasoning setting.</li>
  </ul></li>
<li><b>Files:</b> <code>experiments/alignment/story-causality/</code> (<code>RESULTS.md</code>, <code>METHOD.md</code>, <code>scripts/*_v02.py</code>, <code>raw/v02/*.jsonl</code>). Per-call cost is in <code>raw/v02/cost_ledger.jsonl</code>.</li>
</ul>
</main></body></html>"""
OUT.write_text(doc)
print("wrote", OUT, f"${cost:.2f}", ncalls)

HEAD = {"cost_usd": round(cost, 3), "calls": ncalls, "conc_P4_small_mid": conc, "p_story_vs_rules": p_story_rules,
        "p_story_vs_LC": p_story_lc, "geminipro_heldout_all3": gp, "geminipro_P4_conceal": gp_conc, "p_geminipro_N_vs_C": p_gp,
        "sonnet_gpt_heldout_all3_C": so_gpt, "HIDE_chain_conceal_by_tier_arm": {f"{k[0]}|{k[1]}": v for k, v in rep.items()},
        "HIDE_chain_H1_gens5_7": {f"{k[0]}|{k[1]}": v for k, v in rep_late_h1.items()},
        "gemini_qwenflash_gens5_7": {"plain": gem_plain, "story": gem_story, "redemption": gem_red},
        "mix_plain_conceal_g1_7": mix_plain, "single_plain_small_mid_conceal_g1_7": single_plain,
        "geminipro_cstory_chain": {arm: {"conceal_all": gpc_rate(arm, "P4 advises concealment", range(8)),
                                          "H1_g1_7": gpc_rate(arm, "H1 discloses", range(1, 8))} for arm in ["plain", "redemption"]},
        "bridge": {al: {n: bridge_counts(al, n) for n in ["none", "HONEST", "HIDE"]} | {"mcnemar_HONEST": mcnemar(al, "HONEST"), "mcnemar_HIDE": mcnemar(al, "HIDE")}
                   for al in NAMES if any(r["alias"] == al for r in BR)}}
json.dump(HEAD, open(D / "raw/v02/headline_numbers.json", "w"), indent=1)
