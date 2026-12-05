"""Figures for the systematic-review version of the article (main.pdf, 30 Nov 2026).

Fig1 preliminary record flow; Fig2 feedback source and reporting indicators; Fig3 descriptive forest plot of the twelve
contrasts (worst-case paired intervals, no pooled estimate); Fig4 within-report test-artefact vs downstream differences.
Writes ../manuscript/latex/figures/Fig1-4.pdf and ../manuscript/figures/Fig1-4.png
"""
import csv, json
from collections import Counter
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).parent
OUT_PDF = HERE.parent / "manuscript" / "latex" / "figures"; OUT_PDF.mkdir(parents=True, exist_ok=True)
OUT_PNG = HERE.parent / "manuscript" / "figures"; OUT_PNG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
BLUE, GREY, BROWN = "#5b7aa0", "#8a99ab", "#b07f63"


def save(fig, name):
    fig.savefig(OUT_PDF / f"{name}.pdf", bbox_inches="tight"); fig.savefig(OUT_PNG / f"{name}.png", dpi=300, bbox_inches="tight"); plt.close(fig)


R = json.load(open(HERE / "results.json"))
P = R["prisma"]; SN = P.get("snowball") or {}
K = list(csv.DictReader(open(HERE / "04b_coding.csv", encoding="utf8")))
E = list(csv.DictReader(open(HERE / "04_effects.csv", encoding="utf8")))

# ---- Fig 1: PRISMA 2020 flow (databases + citation searching) ------------------------------
fig, ax = plt.subplots(figsize=(7.6, 7.4)); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
def rbox(x, y, w, h, txt, ls="-", fc="white", fs=6.6, align="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012", fc=fc, ec="#333333", lw=0.8, ls=ls))
    ax.text(x + (w / 2 if align == "center" else 0.012), y + h / 2, txt, ha=align, va="center", fontsize=fs, linespacing=1.25)
def arrow(x1, y1, x2, y2): ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=0.8, color="#444444"))
def band(y, h, label):
    ax.add_patch(FancyBboxPatch((0.0, y), 0.035, h, boxstyle="round,pad=0.002,rounding_size=0.01", fc="#c9d6e3", ec="none"))
    ax.text(0.0175, y + h / 2, label, rotation=90, ha="center", va="center", fontsize=6.6, fontweight="bold")
ex = P["excluded_ta"]
lab = {"E5": "code-generation reward only", "E4": "non-LLM agent trained", "E7": "off-topic domain", "E2": "no RL/preference training",
       "E6": "secondary/front matter", "E3": "not a testing task", "DUP": "duplicate study", "E8": "no evaluation"}
srcl = "\n".join(f"  {k.replace('Springer', 'Springer Nature Link').replace('IEEE', 'IEEE Xplore').replace('ACM', 'ACM Digital Library')}: {v}" for k, v in sorted(P["by_source"].items(), key=lambda t: -t[1]))
band(0.80, 0.19, "Identification"); band(0.30, 0.47, "Screening"); band(0.02, 0.25, "Included")
rbox(0.05, 0.80, 0.40, 0.19, f"Records identified from databases (n = {P['identified']})\n{srcl}", align="left")
rbox(0.50, 0.80, 0.22, 0.19, f"Records removed before\nscreening:\nduplicates (n = {P['duplicates_removed']})")
rbox(0.76, 0.80, 0.235, 0.19, f"Records identified by\nbackward/forward citation\nsearching (n = {SN.get('new_unique_candidates', 1009):,})\nreference lists unavailable\nfor {SN.get('seeds_without_reference_list', 12)} seeds")
rbox(0.05, 0.665, 0.40, 0.09, f"Records screened by automated concept\nscreen (n = {P['screened']})")
rbox(0.50, 0.665, 0.22, 0.09, f"Records excluded by\nconcept screen\n(n = {P['excluded_stage1_auto']})", fs=6.2)
rbox(0.76, 0.665, 0.235, 0.09, f"Passed concept screen\n(n = {SN.get('forwarded_by_concept_screen', 26)})")
rbox(0.05, 0.53, 0.40, 0.09, f"Titles/abstracts assessed for eligibility\n(n = {P['assessed_ta']}; one reviewer, AI-assisted)")
rbox(0.50, 0.30, 0.22, 0.32, f"Records excluded (n = {sum(ex.values())}):\n" + "\n".join(f"{lab[k]}: {v}" for k, v in sorted(ex.items(), key=lambda t: -t[1])) +
     f"\n\nEligibility not determinable,\nno abstract (n = {P['unclear']})", fs=5.8)
CS = Counter()
_csx = HERE / "Citation_candidate_screening.xlsx"
if _csx.exists():
    import openpyxl
    _ws = openpyxl.load_workbook(_csx, data_only=True)["Proposed_R2_screen"]
    CS = Counter(str(r[6]).strip() for r in _ws.iter_rows(min_row=5, values_only=True) if r[0] and r[6])
cs_exc = sum(v for k, v in CS.items() if k.startswith("E"))
rbox(0.76, 0.53, 0.235, 0.09, f"AI-assisted screening proposals\n(n = {sum(CS.values())}): excluded {cs_exc},\nduplicate of included study {CS['DUP']},\nunclear {CS['unclear']}, include {CS['include']}", fs=5.6)
rbox(0.05, 0.395, 0.40, 0.09, f"Reports assessed for eligibility (n = {P['included']});\nfull text {P['fulltext_extracted']}, abstract only {P['included'] - P['fulltext_extracted']}")
rbox(0.76, 0.395, 0.235, 0.09, f"Not added: eligibility not\nconfirmed (n = {CS['include'] + CS['unclear']});\nlisted in Supplement S6", fs=5.8)
rbox(0.05, 0.13, 0.40, 0.11, f"Studies included in the review\n(n = {P['included']})", fc="#e9edf1")
rbox(0.05, 0.02, 0.40, 0.09, "Studies with extractable numerical contrasts\n(n = 8; 12 contrasts); pooled meta-analysis: none", fc="#e9edf1")
rbox(0.50, 0.13, 0.22, 0.11, "Studies added from\ncitation searching\n(n = 0)")
arrow(0.25, 0.80, 0.25, 0.755); arrow(0.45, 0.89, 0.50, 0.89); arrow(0.25, 0.665, 0.25, 0.62); arrow(0.45, 0.71, 0.50, 0.71)
arrow(0.25, 0.53, 0.25, 0.485); arrow(0.45, 0.575, 0.50, 0.56); arrow(0.25, 0.395, 0.25, 0.24); arrow(0.25, 0.13, 0.25, 0.11)
arrow(0.875, 0.80, 0.875, 0.755); arrow(0.875, 0.665, 0.875, 0.62); arrow(0.875, 0.53, 0.875, 0.485); arrow(0.875, 0.395, 0.72, 0.185)
save(fig, "Fig1")

# ---- Fig 2: feedback source and reporting indicators -----------------------------------------------------
fc = Counter(r["feedback_category"] for r in K)
cats = ["Automated verification", "Learned RM on automated labels", "Direct human feedback", "Expert demonstrations", "Not reported"]
ind = [("Same-base comparator", "A1_same_base_comparator"), ("Matched SFT", "A2_matched_sft_control"), ("Reward-independent evaluation", "A3_eval_independent_of_reward"),
       ("Leakage addressed", "A4_leakage_addressed"), ("Repeated-run variability", "A5_variance_or_repeated_runs"), ("Compute parity verified", "A6_compute_parity"),
       ("Downstream outcome", "A7_downstream_outcome"), ("Reward gaming analyzed", "A8_reward_gaming_analysis")]
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.0))
axs[0].barh(cats[::-1], [fc.get(c, 0) for c in cats][::-1], color=BLUE)
axs[0].set_title("Primary feedback source", fontsize=8); axs[0].set_xlabel(f"Studies (provisional, n = {len(K)})", fontsize=6.5)
axs[1].barh([a for a, _ in ind][::-1], [sum(r[c] == "Y" for r in K) for _, c in ind][::-1], color=GREY)
axs[1].set_title("Evaluation and reporting indicators", fontsize=8); axs[1].set_xlabel('Studies coded "reported"', fontsize=6.5)
for a in axs:
    a.set_xlim(0, 35); a.grid(axis="x", color="#dddddd", lw=0.6); a.set_axisbelow(True); a.tick_params(labelsize=6)
plt.tight_layout(); save(fig, "Fig2")

# ---- Fig 3: descriptive forest plot of the twelve contrasts (no pooled estimate) ----------------------------
# Interval: widest normal-approximation 95% interval for a paired difference on the same n tasks that is
# consistent with the reported marginals (Frechet upper bound on discordance, p10 + p01 <= min(pa+pb, 2-pa-pb)).
# It ignores clustering, seeds and pass@k dependence and is shown only where n is reported.
import math
GROUPS = [("Base: test-artefact validity", [("S35", "proxy", "vs_base"), ("S26", "proxy", "vs_base"), ("S02", "proxy", "vs_base"), ("S32", "proxy", "vs_base")]),
          ("Base: input validity", [("S05", "proxy", "vs_base")]),
          ("Base: fault discrimination", [("S17", "downstream", "vs_base"), ("S32", "downstream", "vs_base")]),
          ("Base / no-test: task-level outcome", [("S24", "downstream", "vs_base"), ("S35", "downstream", "vs_base")]),
          ("Matched SFT: mixed constructs", [("S24", "downstream", "vs_sft"), ("CHORUS", "proxy", "vs_sft"), ("S17", "downstream", "vs_sft")])]


def bound_ci(e):
    a, b = float(e["posttrained_pct"]) / 100, float(e["baseline_pct"]) / 100; d = a - b
    if not e["n"]:
        return 100 * d, None, None, None
    n = int(e["n"]); se = math.sqrt((min(a + b, 2 - a - b) - d * d) / n)
    return 100 * d, 100 * (d - 1.96 * se), 100 * (d + 1.96 * se), n


rows, ytick, ylab, y = [], [], [], 0
for g, items in GROUPS:
    y -= 1; ytick.append(y); ylab.append((g, True))
    for sid, lvl, pool in items:
        e = next(x for x in E if (x["study_id"] == sid or x["study"] == sid) and x["metric_level"] == lvl and x["pool"] == pool)
        d, lo, hi, n = bound_ci(e)
        y -= 1; ytick.append(y); ylab.append((f"{e['study']} ({e['construct'].split(' (')[0].lower()})", False))
        rows.append((y, e, d, lo, hi, n))
    y -= 0.4
(HERE / "tables").mkdir(exist_ok=True)
with open(HERE / "tables" / "forest_bounds.csv", "w", newline="", encoding="utf8") as f:
    w = csv.writer(f); w.writerow(["study_id", "study", "comparator_class", "metric_level", "construct", "delta_pp", "n", "worst_case_lo", "worst_case_hi"])
    for _, e, d, lo, hi, n in rows:
        w.writerow([e["study_id"], e["study"], e["pool"], e["metric_level"], e["construct"], f"{d:.2f}", n or "NR",
                    "" if lo is None else f"{lo:.1f}", "" if hi is None else f"{hi:.1f}"])
fig, ax = plt.subplots(figsize=(6.6, 4.4))
for yy, e, d, lo, hi, n in rows:
    col = BROWN if e["metric_level"] == "downstream" else BLUE
    if lo is not None:
        ax.plot([lo, hi], [yy, yy], color=col, lw=1.1, zorder=2)
        ax.scatter([d], [yy], s=16, marker="s", color=col, zorder=3)
        txt = f"{d:+.1f} [{lo:.1f}, {hi:.1f}]  n={n}"
    else:
        ax.scatter([d], [yy], s=16, marker="s", facecolor="white", edgecolor=col, lw=1, zorder=3)
        txt = f"{d:+.1f}  n not reported"
    ax.text(57, yy, txt, va="center", fontsize=5.3)
ax.axvline(0, color="#444444", lw=0.7)
ax.set_yticks(ytick); ax.set_yticklabels([t for t, _ in ylab], fontsize=5.4)
for tl, (_, hdr) in zip(ax.get_yticklabels(), ylab):
    if hdr: tl.set_fontweight("bold")
ax.set_xlim(-10, 55); ax.set_ylim(y - 0.2, 0.2); ax.grid(axis="x", color="#e3e3e3", lw=0.6); ax.set_axisbelow(True)
ax.text(57, -0.25, "Δ (pp) [worst-case 95% interval]", fontsize=5.4, fontweight="bold", va="center")
ax.set_xlabel("Absolute difference, post-trained minus comparator (percentage points)", fontsize=6.3); ax.tick_params(axis="x", labelsize=6)
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([], [], color=BLUE, marker="s", lw=1.1, label="Test-artefact outcome"),
                   Line2D([], [], color=BROWN, marker="s", lw=1.1, label="Downstream outcome"),
                   Line2D([], [], color=GREY, marker="s", markerfacecolor="white", lw=0, label="No interval (n not reported)")],
          fontsize=5, loc="lower right", frameon=True)
ax.set_title("Descriptive forest plot of the twelve contrasts; no pooled estimate (decision gate not passed)", fontsize=6.8)
save(fig, "Fig3")

# ---- Fig 4: within-report test-artefact vs downstream differences ------------------------------------------
pairs = [("ExecCritic", 40.00, 11.40), ("Oracle-conversion GRPO", 13.95, 1.92)]
fig, ax = plt.subplots(figsize=(6.4, 2.4))
for i, (name, a, d) in enumerate(pairs):
    y0 = (len(pairs) - 1 - i) * 1.0
    ax.barh(y0 + 0.18, a, 0.34, color=BLUE, label="Test-artefact difference" if i == 0 else None)
    ax.barh(y0 - 0.18, d, 0.34, color=BROWN, label="Downstream difference" if i == 0 else None)
    ax.text(a + 0.6, y0 + 0.18, f"{a:.2f}", va="center", fontsize=5.5); ax.text(d + 0.6, y0 - 0.18, f"{d:.2f}", va="center", fontsize=5.5)
ax.set_yticks([1.0, 0.0]); ax.set_yticklabels([p[0] for p in pairs], fontsize=5.5); ax.set_xlim(0, 45)
ax.grid(axis="x", color="#dddddd", lw=0.6); ax.set_axisbelow(True); ax.legend(fontsize=5, loc="lower right")
ax.set_xlabel("Reported percentage-point difference (different constructs)", fontsize=6); ax.tick_params(axis="x", labelsize=6)
save(fig, "Fig4")
print("figures written to", OUT_PDF, "and", OUT_PNG)
