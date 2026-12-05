"""Consistency check: reviewer-1 title/abstract decisions vs AI-assisted screening proposals (EMSE_Reviewer2.csv).

NOT an inter-rater reliability estimate: the AI proposals are labelled 'PROPOSAL ONLY - NOT INDEPENDENT HUMAN
REVIEW' and were generated with reviewer-1 decisions visible in the same file (not blinded).
Usage: python 13_screening_consistency_check.py <path to EMSE_Reviewer2.csv>
"""
import csv, json, random, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
C = ["include", "exclude", "unclear"]
a = [r["R1_decision"].strip().lower() for r in rows]
b = [r["AI_R2_decision"].strip().lower() for r in rows]


def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = Counter(a), Counter(b)
    pe = sum(pa[c] * pb[c] for c in C) / n ** 2
    return po, pe, (po - pe) / (1 - pe) if pe < 1 else float("nan")


po, pe, k = kappa(a, b)
rng = random.Random(20261130); ks = []
for _ in range(5000):
    idx = [rng.randrange(len(a)) for _ in a]
    ks.append(kappa([a[i] for i in idx], [b[i] for i in idx])[2])
ks.sort()
mat = {r1: {r2: sum(1 for x, y in zip(a, b) if x == r1 and y == r2) for r2 in C} for r1 in C}
# exclusion-reason agreement among records both excluded
rc = [(r["R1_exclusion_reason"][:3].strip(), r["AI_R2_notes"][:3].strip(":").strip()) for r in rows
      if r["R1_decision"] == "exclude" and r["AI_R2_decision"] == "exclude"]
dis = [{"rid": r["rid"], "title": r["title"], "R1": r["R1_decision"], "AI": r["AI_R2_decision"],
        "AI_notes": r["AI_R2_notes"], "basis": r["Evidence_basis"]} for r in rows if r["R1_decision"] != r["AI_R2_decision"]]
out = {"label": "R1 vs AI-assisted proposals (non-independent, non-blinded); NOT inter-rater reliability",
       "n": len(a), "observed_agreement": round(po, 4), "expected_agreement": round(pe, 4), "kappa": round(k, 4),
       "kappa_bootstrap95": [round(ks[124], 4), round(ks[4874], 4)], "matrix_R1_rows_AI_cols": mat,
       "reason_code_agreement_among_both_excluded": f"{sum(x == y for x, y in rc)}/{len(rc)}",
       "evidence_basis": Counter(r["Evidence_basis"] for r in rows), "disagreements": dis}
json.dump(out, open(HERE / "screening_consistency_check.json", "w", encoding="utf8"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in out.items() if k != "disagreements"}, indent=1, ensure_ascii=False))
for d in dis:
    print(f"{d['rid']} R1={d['R1']} AI={d['AI']} [{d['basis']}] {d['title'][:70]}\n    {d['AI_notes'][:160]}")
