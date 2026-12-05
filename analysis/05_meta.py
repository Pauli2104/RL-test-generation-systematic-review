"""Step 5 (revised after peer review): construct-specific evidence synthesis, appraisal summary and figures.

Changes relative to the initial submission (05_meta_initial_submission.py), following the review:
  * Effects are grouped by construct (test validity, input validity, fault discrimination, task-level outcome)
    and comparator (untrained base model vs matched SFT checkpoint); no estimate pools different constructs
    as a primary result.
  * Baseline and post-trained models are evaluated on the same tasks, so the risk difference (RD) is a paired
    difference. Without discordant-pair counts its exact variance is not identifiable; we report two bounds:
      - upper bound  Var_ind  = [p0(1-p0) + p1(1-p1)] / n   (independent arms; conservative for corr >= 0)
      - lower bound  Var_pair = (|d| - d^2) / n              (minimal discordance, b + c = |d|)
  * Effects whose evaluation n is not reported receive NO confidence interval and are never inverse-variance
    weighted (previously n = 100 was assumed).
  * Pooling is exploratory only: for the downstream outcomes with reported n (k = 4), DL random effects with
    HKSJ intervals and a 95% prediction interval, under both variance bounds.
  * No proxy/downstream ratio is computed; the within-study comparison uses only studies reporting both levels
    in percentage points on the same tasks, and is descriptive.
Outputs: results.json, tables/*.csv, ../manuscript/figures/Fig1-4.(png|pdf)
"""
import csv, json, math
from collections import Counter, OrderedDict
from pathlib import Path
import numpy as np
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
FIG = HERE.parent / "manuscript" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
TAB = HERE / "tables"; TAB.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
Z = 1.959964

E = list(csv.DictReader(open(HERE / "04_effects.csv", encoding="utf8")))
X = {r["id"]: r for r in csv.DictReader(open(HERE / "04_extraction.csv", encoding="utf8"))}
K = {r["id"]: r for r in csv.DictReader(open(HERE / "04b_coding.csv", encoding="utf8"))}
S = list(csv.DictReader(open(HERE / "screening.csv", encoding="utf8")))
allrec = list(csv.DictReader(open(HERE / "records_all.csv", encoding="utf8")))


def effect(e):
    p0, p1 = float(e["baseline_pct"]) / 100, float(e["posttrained_pct"]) / 100
    d = p1 - p0
    out = {"study_id": e["study_id"], "study": e["study"], "pool": e["pool"], "level": e["metric_level"], "construct": e["construct"],
           "metric": e["metric"], "unit": e["unit_of_analysis"], "comparator": e["comparator"], "base": 100 * p0, "post": 100 * p1,
           "rd": 100 * d, "n": e["n"], "n_reported": e["n_reported"]}
    if e["n_reported"] == "Y":
        n = float(e["n"])
        v_ind = (p0 * (1 - p0) + p1 * (1 - p1)) / n
        v_pair = max(abs(d) - d * d, 1e-9) / n
        out.update(se_ind=100 * math.sqrt(v_ind), se_pair=100 * math.sqrt(v_pair),
                   ci_ind=[100 * (d - Z * math.sqrt(v_ind)), 100 * (d + Z * math.sqrt(v_ind))],
                   ci_pair=[100 * (d - Z * math.sqrt(v_pair)), 100 * (d + Z * math.sqrt(v_pair))])
    return out


def pool(y, v):
    y, v = np.asarray(y, float), np.asarray(v, float); k = len(y)
    w = 1 / v; mu_f = (w * y).sum() / w.sum(); Q = float((w * (y - mu_f) ** 2).sum())
    C = w.sum() - (w ** 2).sum() / w.sum(); tau2 = max(0.0, (Q - (k - 1)) / C)
    ws = 1 / (v + tau2); mu = float((ws * y).sum() / ws.sum())
    q = float((ws * (y - mu) ** 2).sum() / (k - 1)); se_hk = math.sqrt(max(q, 1e-12) / ws.sum()); t = stats.t.ppf(0.975, k - 1)
    se_dl = math.sqrt(1 / ws.sum())
    pi_t = stats.t.ppf(0.975, k - 2) if k >= 3 else float("nan")
    return {"k": k, "mu": mu, "ci_hksj": [mu - t * se_hk, mu + t * se_hk], "ci_dl": [mu - Z * se_dl, mu + Z * se_dl],
            "tau2": tau2, "tau": math.sqrt(tau2), "I2": max(0.0, (Q - (k - 1)) / Q) * 100 if Q > 0 else 0.0, "Q": Q,
            "pi": [mu - pi_t * math.sqrt(tau2 + se_dl ** 2), mu + pi_t * math.sqrt(tau2 + se_dl ** 2)] if k >= 3 else None}


EF = [effect(e) for e in E]
R = OrderedDict()
R["effects"] = EF

# Exploratory pooling: downstream outcomes vs base model with reported n, under both variance bounds
ds = [f for f in EF if f["pool"] == "vs_base" and f["level"] == "downstream" and f["n_reported"] == "Y"]
R["exploratory_downstream"] = {
    "note": "Exploratory; pools two constructs (fault discrimination, task-level outcome); not a primary estimand.",
    "independent_variance": pool([f["rd"] for f in ds], [f["se_ind"] ** 2 for f in ds]),
    "paired_min_variance": pool([f["rd"] for f in ds], [f["se_pair"] ** 2 for f in ds]),
    "studies": [f["study"] for f in ds]}
loo = {}
for i, f in enumerate(ds):
    rest = [g for j, g in enumerate(ds) if j != i]
    p = pool([g["rd"] for g in rest], [g["se_ind"] ** 2 for g in rest])
    loo[f["study"]] = {"mu": p["mu"], "ci_hksj": p["ci_hksj"]}
R["exploratory_downstream"]["leave_one_out_independent"] = loo
peer = [f for f in ds if X[f["study_id"]]["peer_reviewed"] == "Y"]
R["exploratory_downstream"]["peer_reviewed_only_k"] = len(peer)
alt = [dict(f) for f in ds]
for f in alt:
    if f["study"] == "Pentest-R1":
        p0, p1, n = .075, .15, 40.0
        f["rd"] = 100 * (p1 - p0); f["se_ind"] = 100 * math.sqrt((p0 * (1 - p0) + p1 * (1 - p1)) / n)
R["exploratory_downstream"]["pentest_cybench_substitution"] = pool([f["rd"] for f in alt], [f["se_ind"] ** 2 for f in alt])["mu"]

# Construct-level summaries (no pooling when k < 3 or n unreported)
cons = OrderedDict()
for f in EF:
    key = f"{f['pool']} | {f['level']} | {f['construct']}"
    cons.setdefault(key, []).append(f["study"])
R["construct_cells"] = cons

# Within-study comparison (same tasks, percentage points, both levels reported)
R["within_study"] = []
for sid in ("S35", "S32"):
    px = next(f for f in EF if f["study_id"] == sid and f["level"] == "proxy")
    dn = next(f for f in EF if f["study_id"] == sid and f["level"] == "downstream")
    R["within_study"].append({"study": px["study"], "proxy_metric": px["metric"], "proxy_rd": px["rd"], "proxy_ci_ind": px["ci_ind"],
                              "downstream_metric": dn["metric"], "downstream_rd": dn["rd"], "downstream_ci_ind": dn["ci_ind"]})

# Power for the proposed comparison (Section 5.3): paired McNemar and independent two-proportion z-test
def n_indep(p0, d, a=0.05, pw=0.80):
    p1 = p0 + d; za, zb = stats.norm.ppf(1 - a / 2), stats.norm.ppf(pw); pbar = (p0 + p1) / 2
    return math.ceil((za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p0 * (1 - p0) + p1 * (1 - p1))) ** 2 / d ** 2)
def n_mcnemar(d, pdisc, a=0.05, pw=0.80):
    za, zb = stats.norm.ppf(1 - a / 2), stats.norm.ppf(pw)
    return math.ceil((za * math.sqrt(pdisc) + zb * math.sqrt(pdisc - d ** 2)) ** 2 / d ** 2)
R["power"] = {"assumptions": "two-sided alpha = 0.05, power = 0.80, baseline fault-detection rate 0.50",
              "independent_z_test_per_arm": {"d=0.05": n_indep(.5, .05), "d=0.10": n_indep(.5, .10)},
              "paired_mcnemar_tasks": {"d=0.05,disc=0.20": n_mcnemar(.05, .20), "d=0.10,disc=0.20": n_mcnemar(.10, .20),
                                       "d=0.05,disc=0.30": n_mcnemar(.05, .30), "d=0.10,disc=0.30": n_mcnemar(.10, .30)}}

# Study characteristics (all 37)
ids = sorted(X)
cnt = lambda src, f: dict(Counter(src[i][f] for i in ids))
R["characteristics"] = {"k": len(ids), "subgroup": cnt(X, "subgroup"), "algorithm": cnt(X, "algorithm"), "alg_family": cnt(K, "alg_family"),
                        "feedback_category": cnt(K, "feedback_category"), "peer_reviewed": cnt(X, "peer_reviewed"), "publisher": cnt(X, "publisher"),
                        "year": cnt(X, "year"), "paired_absolute": cnt(X, "paired_absolute")}
items = [c for c in next(iter(K.values())) if c.startswith("A")]
R["appraisal"] = {it: dict(Counter(K[i][it] for i in ids)) for it in items}
R["appraisal_source"] = dict(Counter(K[i]["coding_source"] for i in ids))

# PRISMA counts
snow = json.load(open(HERE / "snowball_summary.json")) if (HERE / "snowball_summary.json").exists() else None
R["prisma"] = {"identified": len(allrec), "by_source": dict(Counter(r["source"] for r in allrec)), "duplicates_removed": len(allrec) - len(S),
               "screened": len(S), "excluded_stage1_auto": sum(r["stage1"] == "exclude" for r in S),
               "assessed_ta": sum(r["stage1"] == "forward" for r in S),
               "excluded_ta": dict(Counter(r["stage2_reason"].split(" ")[0] for r in S if r["stage2"] == "exclude")),
               "unclear": sum(r["stage2"] == "unclear" for r in S), "included": sum(r["stage2"] == "include" for r in S),
               "fulltext_extracted": sum(K[i]["coding_source"].startswith("full text") for i in ids), "snowball": snow}
json.dump(R, open(HERE / "results.json", "w"), indent=1, default=float)

# ---- tables ------------------------------------------------------------------
with open(TAB / "TableS_effects.csv", "w", newline="", encoding="utf8") as fh:
    w = csv.writer(fh)
    w.writerow(["study", "comparison", "level", "construct", "metric", "unit", "n", "baseline %", "post-trained %", "RD (pp)",
                "SE upper (independent)", "95% CI upper-bound variance", "SE lower (paired, minimal discordance)", "95% CI lower-bound variance"])
    for f in EF:
        w.writerow([f["study"], f["pool"], f["level"], f["construct"], f["metric"], f["unit"], f["n"] or "NR", f"{f['base']:.1f}", f"{f['post']:.1f}",
                    f"{f['rd']:.1f}", f"{f.get('se_ind', float('nan')):.2f}", "" if "ci_ind" not in f else f"{f['ci_ind'][0]:.1f} to {f['ci_ind'][1]:.1f}",
                    f"{f.get('se_pair', float('nan')):.2f}", "" if "ci_pair" not in f else f"{f['ci_pair'][0]:.1f} to {f['ci_pair'][1]:.1f}"])
with open(TAB / "TableS_appraisal.csv", "w", newline="", encoding="utf8") as fh:
    w = csv.writer(fh); w.writerow(["id", "study"] + items + ["coding_source"])
    for i in ids: w.writerow([i, X[i]["study"]] + [K[i][it] for it in items] + [K[i]["coding_source"]])

# ---- Fig 1 PRISMA flow (identification / screening / eligibility / included) -------------------------------
P = R["prisma"]
fig, ax = plt.subplots(figsize=(7.4, 7.6)); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
def box(x, y, w, h, t, fc="white", fs=7.6, ls="-"):
    ax.add_patch(plt.Rectangle((x, y), w, h, fc=fc, ec="black", lw=0.8, ls=ls)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs)
def arr(x1, y1, x2, y2): ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=0.8))
src = [f"{k} {v}" for k, v in sorted(P["by_source"].items(), key=lambda t: -t[1])]
box(0.02, 0.88, 0.56, 0.10, f"Records from databases and arXiv (n = {P['identified']})\n" + "; ".join(src[:4]) + "\n" + "; ".join(src[4:]))
sn = P["snowball"]
box(0.64, 0.88, 0.34, 0.10, (f"Records from citation searching\n(backward/forward; n = {sn['new_unique_candidates']} new)" if sn else "Citation searching\n(pending)"), ls="--")
box(0.02, 0.74, 0.56, 0.08, f"Records screened (n = {P['screened']})")
box(0.64, 0.74, 0.34, 0.08, f"Duplicates removed (n = {P['duplicates_removed']})")
box(0.02, 0.60, 0.56, 0.08, f"Automated concept screen (title/abstract):\nforwarded n = {P['assessed_ta']}")
box(0.64, 0.60, 0.34, 0.08, f"Excluded automatically (n = {P['excluded_stage1_auto']})\n[audit sample: pending]", fs=7)
box(0.02, 0.44, 0.56, 0.10, f"Title/abstract eligibility, one reviewer (n = {P['assessed_ta']})\n[independent second reviewer and kappa: pending]")
lab = {"E2": "no RL/preference post-training", "E3": "not a testing task", "E4": "RL trains non-LM agent", "E5": "tests only as code-gen reward",
       "E6": "secondary / front matter", "E7": "off-topic", "E8": "no evaluation", "DUP": "duplicate study"}
ex = P["excluded_ta"]
box(0.64, 0.33, 0.34, 0.23, "Excluded at title/abstract (n = %d)\n" % sum(ex.values()) + "\n".join(f"{lab.get(k, k)}: {v}" for k, v in sorted(ex.items(), key=lambda t: -t[1])) +
    f"\nUnresolved, no abstract: {P['unclear']}", fs=6.8)
box(0.02, 0.28, 0.56, 0.10, f"Full-text eligibility and extraction\n(full text used for {P['fulltext_extracted']} of {P['included']}; remaining: pending)", ls="--")
box(0.02, 0.13, 0.56, 0.09, f"Studies included in evidence map (n = {P['included']}; provisional)")
n_st = len({f["study_id"] for f in EF}); n_st_n = len({f["study_id"] for f in EF if f["n_reported"] == "Y"}); n_ef_n = sum(f["n_reported"] == "Y" for f in EF)
box(0.02, 0.01, 0.56, 0.08, f"Studies with paired absolute effects (n = {n_st}; {len(EF)} effects)\nof which reported evaluation n: {n_st_n} studies, {n_ef_n} effects", fc="#eef3fb")
if sn: box(0.64, 0.13, 0.34, 0.09, f"Passed concept screen\n(n = {sn['forwarded_by_concept_screen']}; screening pending)", ls="--", fs=7)
arr(0.30, 0.88, 0.30, 0.82); arr(0.58, 0.78, 0.64, 0.78); arr(0.30, 0.74, 0.30, 0.68); arr(0.58, 0.64, 0.64, 0.64); arr(0.30, 0.60, 0.30, 0.54)
arr(0.58, 0.49, 0.64, 0.46); arr(0.30, 0.44, 0.30, 0.38); arr(0.30, 0.28, 0.30, 0.22); arr(0.30, 0.13, 0.30, 0.09)
if sn:
    ax.plot([0.98, 1.01, 1.01], [0.93, 0.93, 0.175], color="black", lw=0.8, ls="--", clip_on=False)
    ax.annotate("", xy=(0.98, 0.175), xytext=(1.01, 0.175), arrowprops=dict(arrowstyle="->", lw=0.8), annotation_clip=False)
plt.savefig(FIG / "Fig1.png", dpi=300, bbox_inches="tight"); plt.savefig(FIG / "Fig1.pdf", bbox_inches="tight"); plt.close()

# ---- Fig 2 study-level effects by comparison and construct --------------------------------------------------
order = [("vs_base", "proxy"), ("vs_base", "downstream"), ("vs_sft", "proxy"), ("vs_sft", "downstream")]
title = {("vs_base", "proxy"): "Test-artefact metrics vs untrained base model", ("vs_base", "downstream"): "Downstream outcomes vs untrained base model / workflow",
         ("vs_sft", "proxy"): "Test-artefact metrics vs matched SFT checkpoint", ("vs_sft", "downstream"): "Downstream outcomes vs matched SFT checkpoint"}
fig, ax = plt.subplots(figsize=(7.4, 6.4)); yy = 0; ticks, labels, bold = [], [], set()
for grp in order:
    rows = [f for f in EF if (f["pool"], f["level"]) == grp]
    if not rows: continue
    labels.append(title[grp]); ticks.append(yy); bold.add(len(labels) - 1); yy -= 1
    for f in sorted(rows, key=lambda r: r["construct"]):
        if "ci_ind" in f:
            ax.plot(f["ci_ind"], [yy, yy], color="#999999", lw=3, solid_capstyle="butt")
            ax.plot(f["ci_pair"], [yy, yy], color="black", lw=1.2)
            ax.plot(f["rd"], yy, "s", color="#2a5caa" if f["level"] == "proxy" else "#c0392b", ms=5)
        else:
            ax.plot(f["rd"], yy, "o", mfc="white", mec="#2a5caa" if f["level"] == "proxy" else "#c0392b", ms=5)
        labels.append(f"  {f['study']} [{f['construct']}]  {f['base']:.1f}->{f['post']:.1f}" + ("" if f["n_reported"] == "Y" else "  (n NR)")); ticks.append(yy); yy -= 1
    yy -= 0.6
ax.axvline(0, color="grey", lw=0.6, ls="--"); ax.set_yticks(ticks); ax.set_yticklabels(labels, fontsize=7.2); ax.set_ylim(yy + 0.5, 0.8)
for i, t in enumerate(ax.get_yticklabels()):
    if i in bold: t.set_fontweight("bold")
ax.set_xlabel("Risk difference, post-trained minus comparator (percentage points)")
ax.text(1.0, -0.13, "grey bar: 95% CI with independent-arm variance (upper bound); black line: paired minimal-discordance variance (lower bound);\nopen circle: evaluation n not reported, no interval computed",
        transform=ax.transAxes, ha="right", va="top", fontsize=6.6)
plt.savefig(FIG / "Fig3.png", dpi=300, bbox_inches="tight"); plt.savefig(FIG / "Fig3.pdf", bbox_inches="tight"); plt.close()

# ---- Fig 3 within-study comparison (same tasks, both in percentage points) ----------------------------------
fig, ax = plt.subplots(figsize=(5.6, 2.8)); ws = R["within_study"]
for i, w_ in enumerate(ws):
    for j, (lvl, rd, ci, col) in enumerate([("proxy", w_["proxy_rd"], w_["proxy_ci_ind"], "#2a5caa"), ("downstream", w_["downstream_rd"], w_["downstream_ci_ind"], "#c0392b")]):
        y = i * 3 + j
        ax.errorbar(rd, y, xerr=[[rd - ci[0]], [ci[1] - rd]], fmt="s", color=col, capsize=3, ms=5)
        ax.text(ci[1] + 1, y, (w_["proxy_metric"] if lvl == "proxy" else w_["downstream_metric"]), va="center", fontsize=7)
ax.set_yticks([0.5, 3.5]); ax.set_yticklabels([w_["study"] for w_ in ws]); ax.invert_yaxis(); ax.axvline(0, color="grey", lw=0.6, ls="--")
ax.set_xlim(-5, 85); ax.set_xlabel("Risk difference (pp), 95% CI (independent-arm variance)"); ax.spines[["top", "right"]].set_visible(False)
plt.savefig(FIG / "Fig4.png", dpi=300, bbox_inches="tight"); plt.savefig(FIG / "Fig4.pdf", bbox_inches="tight"); plt.close()

# ---- Fig 4 feedback categories and appraisal profile --------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.2), gridspec_kw={"width_ratios": [1, 1.5]})
fc = Counter(K[i]["feedback_category"] for i in ids)
cats = ["Direct human feedback", "Expert demonstrations", "AI feedback (LLM judge)", "Learned RM on automated labels", "Automated verification", "Not reported"]
vals = [fc.get(c, 0) for c in cats]
axs[0].barh(cats[::-1], vals[::-1], color="#2a5caa"); axs[0].set_xlabel(f"Studies (of {len(ids)})"); axs[0].set_title("Primary training-feedback source", fontsize=9)
for y, v in enumerate(vals[::-1]): axs[0].text(v + 0.3, y, str(v), va="center", fontsize=7)
nice = {"A1_same_base_comparator": "Same-base comparator", "A2_matched_sft_control": "Matched SFT control", "A3_eval_independent_of_reward": "Evaluation independent of reward",
        "A4_leakage_addressed": "Leakage/contamination addressed", "A5_variance_or_repeated_runs": "Variance / repeated runs", "A6_compute_parity": "Compute/tuning parity",
        "A7_downstream_outcome": "Downstream outcome", "A8_reward_gaming_analysis": "Reward-gaming analysis", "A9_artefacts_available": "Artefacts available", "A10_peer_reviewed": "Peer reviewed"}
left = np.zeros(len(items))
for lab_, col in (("Y", "#2e7d32"), ("N", "#c0392b"), ("U", "#bdbdbd")):
    v = np.array([R["appraisal"][it].get(lab_, 0) for it in items]); axs[1].barh([nice[i] for i in items][::-1], v[::-1], left=left[::-1], color=col, label={"Y": "yes", "N": "no", "U": "unclear"}[lab_])
    left = left + v
axs[1].set_xlabel(f"Studies (of {len(ids)})"); axs[1].set_title("Appraisal items (provisional, single coder)", fontsize=9); axs[1].legend(fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3)
for a in axs: a.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(FIG / "Fig2.png", dpi=300, bbox_inches="tight"); plt.savefig(FIG / "Fig2.pdf", bbox_inches="tight"); plt.close()

ed = R["exploratory_downstream"]
print("downstream exploratory (ind):", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in ed["independent_variance"].items()})
print("downstream exploratory (pair):", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in ed["paired_min_variance"].items()})
print("LOO:", {k: round(v["mu"], 1) for k, v in ed["leave_one_out_independent"].items()}, "cybench:", round(ed["pentest_cybench_substitution"], 1))
for f in EF: print(f"{f['study']:24s} {f['pool']:7s} {f['level']:10s} {f['construct']:26s} RD {f['rd']:5.1f}", "CIind", [round(x, 1) for x in f.get("ci_ind", [])], "CIpair", [round(x, 1) for x in f.get("ci_pair", [])])
print("power", R["power"]); print("alg", R["characteristics"]["alg_family"]); print("fb", R["characteristics"]["feedback_category"]); print("appraisal", R["appraisal"]); print("prisma", R["prisma"])
