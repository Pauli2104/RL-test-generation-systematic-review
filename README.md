# Rewarded, Not Verified: What Reinforcement-Learning-Trained Test Generators Really Improve — A Systematic Review

Manuscript, supplementary information, data and analysis code for a PRISMA 2020 systematic review of
reinforcement-learning and preference-based post-training of large language models (LLMs) for software testing.

**Question.** Which feedback sources drive post-training of LLM test generators, which comparative effects are
reported, how test-artefact gains relate to downstream outcomes, and whether the evidence supports a meta-analysis.

**Main results.** 37 included studies (search of seven sources, 29 November 2026). 34 used reinforcement learning;
automated verification supplied the primary reward in 31 and direct human feedback in one. Eight studies reported
twelve contrasts (+1.9 to +42.0 percentage points) that could not be pooled because constructs, comparators and
evaluation units differed and paired uncertainty was not reported; they are shown in a descriptive forest plot
without a pooled estimate. Certainty of evidence was very low for every outcome.

## Repository layout

| Path | Contents |
|---|---|
| `manuscript/Rewarded_Not_Verified_systematic_review.pdf` | Article |
| `manuscript/latex/` | LaTeX source (Springer `sn-jnl`), bibliography, search-string appendix, figures (PDF) |
| `manuscript/figures/` | Figures 1–4 (PNG) |
| `manuscript/supplementary/` | Supplementary Information (S0–S14) and PRISMA 2020 checklist, with LaTeX source |
| `analysis/` | Python pipeline and data (see below) |
| `screening/screening_workbook.xlsx` | Title/abstract, audit, full-text and citation screening ledger with the consistency check and discordance analysis |

## Data (`analysis/`)

| File | Description |
|---|---|
| `records_all.csv`, `records_dedup.csv` | All 903 retrieved records and the 887 after deduplication (abstracts and author lists removed) |
| `screening.csv` | Automated (stage 1) and title/abstract (stage 2) decisions with exclusion codes |
| `included_studies.csv` | The 37 included studies (S01–S38; S10 removed at adjudication) |
| `reviewer1_keys.csv` | Title/abstract decisions for the 196 forwarded records |
| `04_extraction.csv`, `04b_coding.csv`, `04_effects.csv` | Study characteristics, feedback/mechanism coding with appraisal indicators A1–A10, and the 12 contrasts |
| `tables/forest_bounds.csv` | Worst-case paired 95% intervals shown in the forest plot (Fig. 3) |
| `screening_proposals_title_abstract.csv`, `screening_consistency_check.json` | Model-generated screening proposals and the non-independent consistency check (96.9% agreement, κ = 0.91); not inter-rater reliability |
| `snowball_candidates.csv`, `snowball_summary.json`, `Citation_candidate_screening.xlsx` | Backward/forward citation search (1,009 candidates, 26 screened) |
| `results.json` | All counts used in the article |

## Reproducing the results

Python 3.12:

```bash
pip install -r analysis/requirements.txt
cd analysis
python 05_meta.py            # counts, results.json, tables/
python 10_figures_v3.py      # Figures 1-4 (manuscript/latex/figures, manuscript/figures)
python 11_appendix_search.py # search-string appendix
python 15_supplement.py      # supplementary LaTeX
python 13_screening_consistency_check.py screening_proposals_title_abstract.csv
```

Then compile `manuscript/latex/main.tex` and `manuscript/supplementary/latex/supplementary.tex` with
`pdflatex`, `bibtex`, `pdflatex`, `pdflatex`.

Steps 1–3 of the pipeline (`01_merge.py`, `02_prescreen.py`, `03_decisions.py`) need the original database exports
and abstracts, which are licensed and not redistributed; their rules and decisions are fully visible in the scripts,
and their outputs are included. `07_snowball.py` queries the live Semantic Scholar Graph API; its results are frozen
in `snowball_candidates.csv`.

## Methods notes

Screening, extraction and appraisal were performed by one reviewer with AI assistance; the stability of the
screening decisions was checked against independently generated proposals, and every discordant record was
adjudicated. Of the 37 studies, seven were extracted from full texts and 30 from abstracts. These limitations are
discussed in §5.5 (Threats to validity) of the article and Supplement S13.

## Citation

Please cite the article (details to be added on publication).

## Licence

| Content | Licence |
|---|---|
| Code: `analysis/*.py` | MIT — see [`LICENSE`](LICENSE) |
| Data: `analysis/*.csv`, `analysis/*.json`, `analysis/*.txt`, `analysis/*.xlsx`, `analysis/tables/`, `screening/` | CC BY 4.0 — see [`LICENSE-DATA`](LICENSE-DATA) |
| `manuscript/` (article, supplement, figures) | Not covered by either licence; copyright in the article may transfer to the publisher on acceptance |
| `sn-jnl.cls`, `sn-basic.bst` | Springer Nature LaTeX template files, distributed under Springer Nature's own terms |

Bibliographic metadata in the record files comes from the searched databases and is shared for reproducibility of the review.
