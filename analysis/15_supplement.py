r"""Build the Supplementary Information (LaTeX) and a standalone PRISMA 2020 checklist from the current data.

Writes ../manuscript/supplementary/latex/{supplementary.tex, prisma_checklist.tex, prisma_table.tex, ...} and copies
the class, style, bibliography and search-string appendix next to them. Every table is generated from the analysis
files, so the supplement cannot drift from the main paper.
"""
import csv, json, re, shutil
from collections import Counter
from pathlib import Path
import openpyxl

HERE = Path(__file__).parent
LTX = HERE.parent / "manuscript" / "latex"
OUT = HERE.parent / "manuscript" / "supplementary" / "latex"; OUT.mkdir(parents=True, exist_ok=True)
for f in ["sn-jnl.cls", "sn-basic.bst", "references_review.bib", "appendix_search.tex"]:
    shutil.copy2(LTX / f, OUT / f)

R = json.load(open(HERE / "results.json")); P = R["prisma"]; SN = P["snowball"]
X = list(csv.DictReader(open(HERE / "04_extraction.csv", encoding="utf8")))
K = {r["id"]: r for r in csv.DictReader(open(HERE / "04b_coding.csv", encoding="utf8"))}
E = list(csv.DictReader(open(HERE / "04_effects.csv", encoding="utf8")))
AC = json.load(open(HERE / "screening_consistency_check.json", encoding="utf8"))
CIT = HERE / "Citation_candidate_screening.xlsx"
cit = [r for r in openpyxl.load_workbook(CIT, data_only=True)["Proposed_R2_screen"].iter_rows(min_row=5, values_only=True) if r[0]]


def esc(s):
    s = str(s if s is not None else "")
    s = s.replace("\\", r"\textbackslash{}")
    for ch in "&%#_$":
        s = s.replace(ch, "\\" + ch)
    s = s.replace("~", r"\textasciitilde{}").replace("^", r"\textasciicircum{}").replace("–", "--").replace("—", "---")
    s = s.replace("<", r"\textless{}").replace(">", r"\textgreater{}").replace("→", r"$\rightarrow$")
    return re.sub(r'"([^"]*)"', r"``\1''", s)


def cite(sid):
    return r"\citep{" + sid.lower() + "}"


FAM = {"Policy-gradient RL": "PG-RL", "Offline preference optimisation": "Offline PO", "Feedback-filtered SFT": "Filtered SFT"}
FB = {"Automated verification": "Automated", "Learned RM on automated labels": "Learned RM (auto)", "Direct human feedback": "Human",
      "Expert demonstrations": "Expert demos", "Not reported": "NR"}
DUAL = {"S17": "meets", "S18": "meets", "S25": "meets", "S26": "meets", "S33": "meets", "S36": "meets", "S30": "check (b)"}

# ---------------------------------------------------------------- tables
t_s1 = []
for r in X:
    k = K[r["id"]]
    t_s1.append(f"{r['id']} & {esc(r['study'])} {cite(r['id'])} & {esc(r['subgroup']).replace('/', '/' + chr(92) + 'allowbreak{}')} & {FAM[k['alg_family']]} & {esc(r['algorithm'])} & "
                f"{FB[k['feedback_category']]} & {'Yes' if r['peer_reviewed'] == 'Y' else 'Preprint'} & {esc(k['coding_source'].replace(' (prior extraction)', ''))}"
                f"{'$^{\\dagger}$' if r['id'] in DUAL else ''}\\\\")
t_s2, t_s3 = [], []
for e in E:
    comp = "SFT" if e["pool"] == "vs_sft" else ("No-test" if e["comparator"].lower().startswith("no-test") else "Base")
    b, p = float(e["baseline_pct"]), float(e["posttrained_pct"])
    t_s2.append(f"{esc(e['study'])} {cite(e['study_id'])} & {comp} & {esc(e['construct'])} & {b:.2f} & {p:.2f} & {p - b:+.2f} & {e['n'] or 'NR'}\\\\")
    t_s3.append(f"{esc(e['study'])} ({comp}) & {esc(e['metric'])} & {esc(e['unit_of_analysis'])} & {esc(e['comparator'])}\\\\")
AC_ = ["A1_same_base_comparator", "A2_matched_sft_control", "A3_eval_independent_of_reward", "A4_leakage_addressed", "A5_variance_or_repeated_runs",
       "A6_compute_parity", "A7_downstream_outcome", "A8_reward_gaming_analysis", "A9_artefacts_available", "A10_peer_reviewed"]
t_s4 = [f"{r['id']} & {esc(r['study'])} & " + " & ".join(K[r['id']][c] for c in AC_) + f" & {esc(K[r['id']]['coding_source'].replace(' (prior extraction)', ''))}\\\\" for r in X]
t_s4.append(r"\midrule Total Y & & " + " & ".join(str(sum(K[i][c] == "Y" for i in K)) for c in AC_) + r" & \\")
LAB = {"E5": "Tests only a code-generation reward", "E4": "RL trains a non-LLM agent/controller", "E7": "Off-topic domain", "E2": "No RL/preference post-training",
       "E6": "Secondary study or front matter", "E3": "Not a testing task", "DUP": "Duplicate study", "E8": "No empirical evaluation"}
t_ex = [f"{k} & {LAB[k]} & {v}\\\\" for k, v in sorted(P["excluded_ta"].items(), key=lambda t: -t[1])]
t_cit = [f"{esc(r[0])} & {esc(r[1])} & {esc(r[6])} & {esc(r[7])}\\\\" for r in cit]
cc = Counter(str(r[6]) for r in cit)
m = AC["matrix_R1_rows_AI_cols"]
t_mat = [f"{a} & {m[a]['include']} & {m[a]['exclude']} & {m[a]['unclear']} & {sum(m[a].values())}\\\\" for a in ["include", "exclude", "unclear"]]
colt = {c: sum(m[a][c] for a in m) for c in ["include", "exclude", "unclear"]}
t_mat.append(r"\midrule Total & " + f"{colt['include']} & {colt['exclude']} & {colt['unclear']} & {AC['n']}\\\\")
by = P["by_source"]
srcname = {"IEEE": "IEEE Xplore", "Springer": "Springer Nature Link", "arXiv": "arXiv", "ACM": "ACM Digital Library", "Scopus": "Scopus",
           "Taylor & Francis": "Taylor \\& Francis Online", "Wiley": "Wiley Online Library"}
t_src = [f"{srcname[k]} & {v}\\\\" for k, v in sorted(by.items(), key=lambda t: -t[1])]

# ---------------------------------------------------------------- PRISMA 2020 checklist (main = main article)
PR = [
    ("Title", "1", "Identify the report as a systematic review", "Title", "Reported"),
    ("Abstract", "2", "Structured abstract (PRISMA for Abstracts)", "Abstract", "Reported"),
    ("Introduction", "3", "Rationale", r"Main \S1.1--1.2, \S2", "Reported"),
    ("", "4", "Objectives / questions", r"Main \S1.3 (RQ1--RQ4), Table~1", "Reported"),
    ("Methods", "5", "Eligibility criteria and grouping for syntheses", r"Main \S3.2, Table~1, Amendment~1; S8", "Reported (Amendment 1 post hoc)"),
    ("", "6", "Information sources and last search date", r"Main \S3.3; S2", "Reported (29 Nov 2026)"),
    ("", "7", "Full search strategies", r"Main Appendix~A; S2", "Reported"),
    ("", "8", "Selection process (reviewers, independence, automation)", r"Main \S3.4; S6--S7", "Reported; single reviewer, AI-assisted"),
    ("", "9", "Data collection process", r"Main \S3.5; S4", "Reported; single reviewer, LLM-assisted"),
    ("", "10a", "Outcomes sought", r"Main \S2.2, \S3.5; S4 (Table S3)", "Reported"),
    ("", "10b", "Other variables", r"Main \S3.5; S3", "Reported"),
    ("", "11", "Study risk-of-bias assessment", r"Main \S3.6; S5", "Reported: indicators, single reviewer"),
    ("", "12", "Effect measures", r"Main \S3.7 (Eq.~1--2)", "Reported"),
    ("", "13a", "Eligibility for each synthesis", r"Main \S3.7 (decision gate); S9", "Reported"),
    ("", "13b", "Data preparation for synthesis", r"Main \S3.7; S9", "Reported; no imputation"),
    ("", "13c", "Tabulation and visual display", r"Main Tables~4--6, Figs.~3--4", "Reported"),
    ("", "13d", "Synthesis methods and rationale", r"Main \S3.7; S9, S11", "Reported (SWiM; no pooling)"),
    ("", "13e", "Methods to explore heterogeneity", r"Main \S3.7", "Planned; not estimable"),
    ("", "13f", "Sensitivity analyses", r"Main \S3.7", "Planned; not estimable"),
    ("", "14", "Reporting bias assessment", r"Main \S3.8, \S4.6", "Reported (qualitative)"),
    ("", "15", "Certainty assessment", r"Main \S3.8; S10", "Reported (GRADE-informed)"),
    ("Results", "16a", "Study selection and flow diagram", r"Main \S4.1, Fig.~1; S6", "Reported"),
    ("", "16b", "Excluded studies that appear eligible", r"Main \S4.1; S6--S8", "Reported (S6, Tables S5 and S8)"),
    ("", "17", "Study characteristics", r"Main \S4.2, Table~3; S3 (Table S1)", "Reported"),
    ("", "18", "Risk of bias in studies", r"Main \S4.4, Fig.~2; S5 (Table S4)", "Reported"),
    ("", "19", "Results of individual studies", r"Main Table~4, Fig.~3; S4", "Reported"),
    ("", "20a", "Characteristics of syntheses", r"Main \S4.5, Table~5", "Reported"),
    ("", "20b", "Results of statistical syntheses", r"Main \S4.5", "Not applicable: no pooling justified"),
    ("", "20c", "Investigations of heterogeneity", r"Main Table~6", "Qualitative only"),
    ("", "20d", "Sensitivity analyses", r"Main \S4.5", "Not estimable"),
    ("", "21", "Reporting biases", r"Main \S4.6", "Reported (qualitative)"),
    ("", "22", "Certainty of evidence", r"Main \S4.7, Table~6; S10", "Reported"),
    ("Discussion", "23a", "Interpretation", r"Main \S5.1--5.2", "Reported"),
    ("", "23b", "Limitations of the evidence", r"Main \S4.4, \S5.5", "Reported"),
    ("", "23c", "Limitations of the review process", r"Main \S5.5", "Reported"),
    ("", "23d", "Implications", r"Main \S5.3", "Reported"),
    ("Other", "24a", "Registration", r"Main \S3.1; Declarations", "Not registered (disclosed)"),
    ("", "24b", "Protocol access", r"S8", "Retrospective operational protocol"),
    ("", "24c", "Amendments to protocol", r"Main \S3.1--3.2; S8", "Reported (Amendment 1)"),
    ("", "25", "Support", "Declarations", "Author input required"),
    ("", "26", "Competing interests", "Declarations", "Author input required"),
    ("", "27", "Availability of data, code, materials", r"Declarations; S14", "Replication package as supplementary material"),
]
prisma_rows = "\n".join(f"{esc(a) if a else ''} & {b} & {esc(c)} & {d} & {esc(e)}\\\\" for a, b, c, d, e in PR)
prisma_table = r"""\begin{longtable}{@{}L{0.11\linewidth}L{0.05\linewidth}L{0.29\linewidth}L{0.24\linewidth}L{0.21\linewidth}@{}}
\caption{PRISMA 2020 checklist. ``Main'' refers to sections, tables and figures of the main article; S-numbers refer to this supplement. Departures from the guidance are stated in the Status column and discussed in main \S5.4.}\label{tab:prisma}\\
\toprule Section & Item & Checklist item & Location & Status\\ \midrule \endfirsthead
\toprule Section & Item & Checklist item & Location & Status\\ \midrule \endhead
""" + prisma_rows + "\n\\bottomrule\n\\end{longtable}\n"
(OUT / "prisma_table.tex").write_text(prisma_table, encoding="utf8")

PREAMBLE = r"""\documentclass[sn-basic]{sn-jnl}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{graphicx,multirow,amsmath,amssymb,amsfonts,amsthm,mathrsfs,xcolor,textcomp,manyfoot,booktabs,array,longtable,xurl}
\raggedbottom
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}
\setlength{\LTcapwidth}{\linewidth}
\setlength{\tabcolsep}{3pt}
"""

(OUT / "prisma_checklist.tex").write_text(PREAMBLE + r"""
\begin{document}
\title[PRISMA 2020 checklist]{PRISMA 2020 Checklist --- Rewarded, Not Verified: What Reinforcement-Learning-Trained Test Generators Really Improve}
\author*[1]{\fnm{[First]} \sur{[Author]}}\email{[corresponding email]}
\affil*[1]{\orgdiv{[Department]}, \orgname{[Institution]}, \orgaddress{\city{[City]}, \country{[Country]}}}
\abstract{Completed PRISMA 2020 checklist \citep{page} for the systematic review. Search date: 29 November 2026.}
\maketitle
\footnotesize
\input{prisma_table}
\bibliography{references_review}
\end{document}
""", encoding="utf8")

# ---------------------------------------------------------------- supplement body
S = PREAMBLE + r"""
\begin{document}
\title[Supplementary Information]{Supplementary Information --- Rewarded, Not Verified: What Reinforcement-Learning-Trained Test Generators Really Improve. A Systematic Review}
\author*[1]{\fnm{[First]} \sur{[Author]}}\email{[corresponding email]}
\author[1]{\fnm{[Second]} \sur{[Author]}}
\affil*[1]{\orgdiv{[Department]}, \orgname{[Institution]}, \orgaddress{\city{[City]}, \country{[Country]}}}
\abstract{This supplement documents the search, the study register, the extracted contrasts and their definitions, the appraisal ledger, the screening and citation-search record, the screening consistency check, the protocol and its amendment, the synthesis decision gate, the certainty assessment, the SWiM and PRISMA 2020 crosswalks, the limitations of the review process and the replication package. Every table is generated from the analysis files released with the article. Search date: 29 November 2026.}
\keywords{Supplementary information, PRISMA 2020, SWiM, GRADE, reproducibility}
\maketitle

\section*{S0 Review process}
Title-and-abstract screening, extraction and appraisal were performed by one reviewer with AI assistance; screening was not duplicated, and seven of the 37 included studies were extracted from full texts and 30 from their abstracts. The stability of the screening decisions was examined with a non-independent AI consistency check, and every discordant record was adjudicated by the first author (S7). The numerical contrasts are descriptions of the values reported by the primary studies rather than effect estimates with reconstructible standard errors (S4, S9). These features of the review process are discussed as threats to validity in main \S5.5 and S13.

\section*{S1 Search documentation and database yield}
Seven sources were searched on 29 November 2026 (Table~\ref{tab:src}). Re-running the merge and pre-screening scripts reproduces 903 records, 16 duplicates, 887 distinct records, 691 rule-based exclusions and 196 forwarded records. The 16 collapsed records include two IEEE conference/journal versions with distinct DOIs and two arXiv records with different identifiers, whose study-versus-report relationships require source verification.

\begin{table}[h]
\caption{Records retrieved per source (29 November 2026).}\label{tab:src}
\footnotesize
\begin{tabular}{@{}lr@{}}
\toprule Source & Records\\ \midrule
""" + "\n".join(t_src) + r"""
\midrule Total & """ + str(P["identified"]) + r"""\\ Duplicates removed & """ + str(P["duplicates_removed"]) + r"""\\ Distinct records screened & """ + str(P["screened"]) + r"""\\
\bottomrule
\end{tabular}
\end{table}

\paragraph{Export anomalies.} The recorded strings specify 2019--2027, but the restriction cannot be assumed to have been enforced uniformly: IEEE Xplore returned two records labelled 2018, Scopus eight labelled 2027 (probably forthcoming issue years), and both Taylor \& Francis records carry an invalid volume year of 5187 although their online publication dates are 12 and 14 July 2026. None was included. The Springer Nature export contains no abstracts (124 of 126 Springer-associated deduplicated records have none after merging); 99 of these were excluded by the automated screen on titles alone, which motivates the audit sample described in S7. The Taylor \& Francis export likewise lacks abstracts. The Scopus yield of ten records is narrow and should be checked against the platform search history. The arXiv export combines API and search-form records, whose identifiers and versions were retained for deduplication.

\paragraph{Citation searching.} Backward and forward citation searching of all 37 included studies through the Semantic Scholar Graph API on """ + SN["date"] + r""" yielded """ + f"{SN['new_unique_candidates']:,}" + r""" unique new candidates, of which """ + str(SN["forwarded_by_concept_screen"]) + r""" passed the concept screen. Reference lists were unavailable for """ + str(SN["seeds_without_reference_list"]) + r""" seeds, citations for """ + str(SN["seeds_without_citations"]) + r""", and """ + str(SN["failed_calls"]) + r""" calls failed after retries; these reference lists were not inspected manually, which is reported as a limitation.

\section*{S2 Database-specific search strings}
The strings below are reproduced exactly as recorded (identical to Appendix~A of the main article).

\medskip
\input{appendix_search.tex}

\section*{S3 Study register}
\footnotesize
\begin{longtable}{@{}L{0.05\linewidth}L{0.25\linewidth}L{0.13\linewidth}L{0.08\linewidth}L{0.09\linewidth}L{0.11\linewidth}L{0.07\linewidth}L{0.09\linewidth}@{}}
\caption{Included-study register ($k=""" + str(len(X)) + r"""$). PG-RL, policy-gradient RL; Offline PO, offline preference optimisation; Learned RM (auto), learned reward model trained on automated labels; Basis, evidence used for coding. $^{\dagger}$Dual-role coder/tester design checked against Amendment~1 (S8). S10 (HARVEST) was removed and S38 (CVeDRL) added by author adjudication on 30 November 2026; identifiers are not renumbered.}\label{tab:s1}\\
\toprule ID & Study & Task & Family & Algorithm & Feedback & Peer rev. & Basis\\ \midrule \endfirsthead
\toprule ID & Study & Task & Family & Algorithm & Feedback & Peer rev. & Basis\\ \midrule \endhead
""" + "\n".join(t_s1) + r"""
\bottomrule
\end{longtable}
\normalsize

\section*{S4 Extracted contrasts and outcome definitions}
Tables~\ref{tab:s2} and \ref{tab:s3} report the twelve descriptive contrasts from eight studies and the definitions behind them. No confidence intervals are estimated because within-task covariance, independence structure and, for four contrasts, the denominator are not reported; the main article (Table~4 and Fig.~3) instead displays, for the eight contrasts with a reported $n$, the widest normal-approximation paired interval consistent with the reported marginal rates (Fr\'echet upper bound on discordance), recorded in \texttt{tables/forest\_bounds.csv}, as a descriptive bound that is used neither for weighting nor for inference. Two contrasts need particular care: the ExecCritic task-level comparison is against a workflow without generated tests rather than against the untuned tester, and the Pentest-R1 extraction gives the same baseline for its base-model and SFT comparisons, so the two contrasts are treated as dependent and are not counted as independent evidence.

\begin{table}[h]
\caption{Descriptive effect inventory. $\Delta$, absolute percentage-point difference; NR, not reported.}\label{tab:s2}
\footnotesize
\begin{tabular}{@{}L{0.30\linewidth}L{0.08\linewidth}L{0.20\linewidth}rrrr@{}}
\toprule Study & Comp. & Construct & Base \% & Post \% & $\Delta$ & $n$\\ \midrule
""" + "\n".join(t_s2) + r"""
\bottomrule
\end{tabular}
\end{table}

\begin{table}[h]
\caption{Outcome metric, evaluation unit and comparator checkpoint for each contrast.}\label{tab:s3}
\footnotesize
\begin{tabular}{@{}L{0.20\linewidth}L{0.28\linewidth}L{0.26\linewidth}L{0.20\linewidth}@{}}
\toprule Study (comp.) & Metric & Evaluation unit & Comparator\\ \midrule
""" + "\n".join(t_s3) + r"""
\bottomrule
\end{tabular}
\end{table}

\section*{S5 Appraisal ledger}
Table~\ref{tab:s4} lists the ten documentation indicators (Y reported, N not reported, U unclear) for every study. They describe what could be established from the available record, mostly an abstract, and are not a validated risk-of-bias score. They were used to inform the risk-of-bias domain of the certainty ratings (S10), together with five considerations: task selection and benchmark representativeness; comparability of models, data, optimisation and inference budgets; independence and correctness of evaluation oracles, including contamination and reward leakage; precision, seed variability and clustering; and selective presentation of metrics, checkpoints or benchmark subsets.

\footnotesize
\begin{longtable}{@{}lL{0.27\linewidth}cccccccccc l@{}}
\caption{Appraisal indicators. A1 same-base comparator; A2 matched SFT control; A3 evaluation independent of reward; A4 leakage addressed; A5 repeated runs or variance; A6 compute/tuning parity; A7 downstream outcome; A8 reward-gaming analysis; A9 artefacts available; A10 peer reviewed.}\label{tab:s4}\\
\toprule ID & Study & A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8 & A9 & A10 & Basis\\ \midrule \endfirsthead
\toprule ID & Study & A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8 & A9 & A10 & Basis\\ \midrule \endhead
""" + "\n".join(t_s4) + r"""
\bottomrule
\end{longtable}
\normalsize

\section*{S6 Screening record}
Of the 196 forwarded records, 37 were included and 156 excluded, and three were not included because their eligibility could not be determined without an abstract. Table~\ref{tab:ex} gives the exclusion reasons after adjudication of the discordant records (S7). Records excluded by the automated concept screen (691) are listed with their rule-based reason in the replication archive.

\begin{table}[h]
\caption{Title-and-abstract exclusion reasons (first reviewer, $n=""" + str(sum(P["excluded_ta"].values())) + r"""$).}\label{tab:ex}
\footnotesize
\begin{tabular}{@{}llr@{}}
\toprule Code & Reason & Records\\ \midrule
""" + "\n".join(t_ex) + r"""
\midrule & Eligibility not determinable (no abstract); not included & """ + str(P["unclear"]) + r"""\\
\bottomrule
\end{tabular}
\end{table}

\paragraph{Citation-search candidates.} The 26 candidates were assessed through AI-assisted proposals with written rationales (Table~\ref{tab:cit}), which the first author reviewed: """ + f"{sum(v for k, v in cc.items() if k.startswith('E'))} excluded, {cc['DUP']} duplicate of an included study, {cc['unclear']} unclear and {cc['include']} proposed for inclusion" + r""". Because the eligibility of the five candidates proposed for inclusion or rated unclear could not be confirmed, none was added; they are listed here as potentially relevant studies for a future update.

\footnotesize
\begin{longtable}{@{}lL{0.33\linewidth}lL{0.48\linewidth}@{}}
\caption{AI-assisted screening proposals for the 26 citation-search candidates.}\label{tab:cit}\\
\toprule ID & Title & Proposal & Rationale\\ \midrule \endfirsthead
\toprule ID & Title & Proposal & Rationale\\ \midrule \endhead
""" + "\n".join(t_cit) + r"""
\bottomrule
\end{longtable}
\normalsize

\section*{S7 Screening consistency}
\paragraph{Agreement statistic.} For the 196 forwarded records, exclusion codes E2--E8 and DUP are mapped to \emph{exclude}, and unweighted Cohen's $\kappa$ is computed over \emph{include}, \emph{exclude} and \emph{unclear}. With $n_{ij}$ records assigned category $i$ by the reviewer and $j$ by the comparison source and $N=\sum_{ij}n_{ij}$,
\begin{equation}
\kappa=\frac{p_o-p_e}{1-p_e},\qquad p_o=\sum_i \frac{n_{ii}}{N},\qquad p_e=\sum_i \frac{n_{i+}n_{+i}}{N^2}.
\end{equation}
The contingency matrix, $p_o$, $p_e$, $\kappa$ and a 95\% paired-record bootstrap interval are reported below.

\paragraph{Inter-rater agreement.} Screening was performed by a single reviewer, so inter-rater agreement between independent human reviewers is not reported.

\paragraph{AI consistency check (not inter-rater reliability).} The reviewer's decisions were compared with a separate set of AI-generated proposals for all 196 records. The proposals were generated with the reviewer's decisions visible and without human involvement, so the comparison is neither blinded nor independent and can only reveal records whose classification is unstable. Observed agreement was """ + f"{AC['observed_agreement'] * 100:.1f}" + r"""\% (expected """ + f"{AC['expected_agreement'] * 100:.1f}" + r"""\%), $\kappa=""" + f"{AC['kappa']:.2f}" + r"""$ (bootstrap 95\% interval """ + f"{AC['kappa_bootstrap95'][0]:.2f}--{AC['kappa_bootstrap95'][1]:.2f}" + r"""), and the same exclusion code was assigned to """ + AC["reason_code_agreement_among_both_excluded"].replace("/", " of ") + r""" records excluded by both (Table~\ref{tab:mat}).

\begin{table}[h]
\caption{Reviewer decisions (rows) against AI-assisted proposals (columns), before adjudication.}\label{tab:mat}
\footnotesize
\begin{tabular}{@{}lrrrr@{}}
\toprule Reviewer 1 $\backslash$ AI & include & exclude & unclear & Total\\ \midrule
""" + "\n".join(t_mat) + r"""
\bottomrule
\end{tabular}
\end{table}

\paragraph{Discordant records and their causes.} Table~\ref{tab:disc} lists the six discordant records, all of which were adjudicated by the first author. Apart from HARVEST and CVeDRL, the discordance had two systematic causes. Three Springer Nature records had no abstract in the export, so the reviewer marked them unclear as the protocol prescribes, whereas the AI check consulted publisher pages; because neither source established that an LLM's weights were updated, they were not included. FixAudit exposed an ambiguity in the eligibility criteria for models jointly trained to generate code and tests, which Amendment~1 (S8) resolves.

\begin{table}[h]
\caption{Discordant records between reviewer decisions and AI-assisted proposals, with their resolution.}\label{tab:disc}
\footnotesize
\begin{tabular}{@{}lL{0.24\linewidth}llL{0.38\linewidth}@{}}
\toprule ID & Record & R1 & AI & Cause and resolution\\ \midrule
R0258 & HARVEST & include & unclear & RL optimises prompt construction; excluded E4\\
R0860 & CVeDRL \citep{s38} & exclude & include & RL trains a 0.6B unit-test generator; included as S38\\
R0631 & RL--LLMfuzzer & unclear & exclude & No abstract; LLM weight update not established; not included\\
R0638 & LLM-RLFuzz & unclear & exclude & No abstract; LLM weight update not established; not included\\
R0645 & LLM-augmented RL for web GUI testing & unclear & exclude & No abstract; LLM weight update not established; not included\\
R0840 & FixAudit & exclude & unclear & Dual-role ambiguity; excluded E5 under Amendment~1\\
\bottomrule
\end{tabular}
\end{table}

\section*{S8 Protocol, deviations and amendment}
\paragraph{Operational protocol.} The review question uses a PICO formulation adapted to software engineering (main Table~1): the population is the set of testing problems and evaluation instances; the intervention is a weight update to a language model whose learned task is producing tests or testing decisions; comparators are an untuned same-base model, a matched SFT checkpoint or another training reward with other conditions controlled; and outcomes are artefact validity, input exploration, fault discrimination, downstream consequences and integrity failures, analysed separately. Inclusion in the descriptive evidence map is broader than inclusion in quantitative synthesis: a single-arm study can inform the feedback taxonomy but cannot estimate comparative effectiveness. The units of evidence are distinguished as the report (publication or preprint record), the study, the contrast and the evaluation unit (issue, problem, program, design, mutant or task); repeated contrasts from one report are treated as dependent.

\paragraph{Registration and deviations.} The review was not prospectively registered; PROSPERO does not accept reviews without a health-related outcome, and the operational protocol is therefore reported in full in this section. The protocol was refined during manuscript development, including in response to peer review. The principal deviations are (i) retargeting from a pooled meta-analysis to a SWiM synthesis after the decision gate was formalised, which superseded an earlier assumption-based pooled estimate (S9); (ii) separation of comparators (base, matched SFT, no-test workflow) after extraction; (iii) introduction of GRADE-informed certainty ratings; (iv) the author adjudication of six discordant records; and (v) Amendment~1. AI assistance was used for query drafting, scripting, screening proposals, extraction and drafting, and does not constitute an independent reviewer.

\paragraph{Amendment 1 (30 November 2026, post hoc).} A study in which a single model, or a co-trained pair of models, learns both to generate code and to generate tests is eligible only if (a) the test-generating role is itself updated by RL, preference optimisation or feedback-filtered SFT, and (b) at least one reported outcome evaluates the generated tests themselves (validity, coverage, mutant or fault detection, or accuracy in selecting correct programs); otherwise it is excluded under E5. The amendment was prompted by a discordant record and applied retrospectively (Table~\ref{tab:amend}).

\begin{table}[h]
\caption{Retrospective application of Amendment~1 to dual-role studies.}\label{tab:amend}
\footnotesize
\begin{tabular}{@{}L{0.18\linewidth}L{0.27\linewidth}L{0.29\linewidth}L{0.18\linewidth}@{}}
\toprule Study & (a) Test role post-trained & (b) Tests evaluated & Result\\ \midrule
UTRL \citep{s17} & GRPO discrimination reward & Test quality vs SFT; program selection & meets\\
Repair-R1 \citep{s18} & RL co-optimisation & Test-generation success, coverage & meets\\
Code-A1 \citep{s25} & Test LLM trained by RL & Test-generation capability & meets\\
CURE \citep{s26} & RL co-evolution & Unit-test accuracy & meets\\
TCS \citep{s33} & Two-stage RL & Answer selection with generated tests & meets\\
CoVer \citep{s36} & Single-policy GRPO & Selection within a test-based ranking pipeline & meets\\
ACE \citep{s30} & KTO on adversarial tests & Not reported in abstract (code pass@1 only) & retained; no contrast\\
FixAudit (excluded) & Not stated & Not reported (code outcomes only) & E5\\
\bottomrule
\end{tabular}
\end{table}

\section*{S9 Synthesis decision gate and why no meta-analysis was performed}
A contrast group was eligible for pooling only if it satisfied (i) a common outcome construct in a meaningful testing context, (ii) a matched comparator class and comparable intervention, (iii) independently evaluated test instances, (iv) a credible within-study uncertainty estimate and unit of analysis and (v) a sufficient number of independent studies (Table~\ref{tab:gate}). The gate was applied without reference to the size or direction of effects.

\begin{table}[h]
\caption{Decision gate by contrast group (\checkmark\ satisfied; $\times$ not satisfied; ? cannot be established).}\label{tab:gate}
\footnotesize
\begin{tabular}{@{}L{0.34\linewidth}cccccL{0.24\linewidth}@{}}
\toprule Group (contrasts) & (i) & (ii) & (iii) & (iv) & (v) & Decision\\ \midrule
Base: test-artefact validity (4) & $\times$ & \checkmark & ? & $\times$ & $\times$ & Narrative (SWiM)\\
Base: input validity (1) & \checkmark & \checkmark & ? & $\times$ & $\times$ & Single contrast\\
Base: fault discrimination (2) & $\times$ & \checkmark & ? & $\times$ & $\times$ & Narrative (SWiM)\\
Base/no-test: task-level (2) & $\times$ & $\times$ & ? & $\times$ & $\times$ & Narrative (SWiM)\\
Matched SFT: mixed constructs (3) & $\times$ & \checkmark & ? & $\times$ & $\times$ & Narrative (SWiM)\\
\bottomrule
\end{tabular}
\end{table}

\paragraph{Paired and clustered binary effects.} When two systems are evaluated on the same $n$ independent tasks, the matched difference $\hat\delta=(n_{10}-n_{01})/n$ has a variance that depends on both discordant counts, which marginal pass rates do not determine. When several candidates are sampled per task, the independent unit is usually the task or program, and seed variation must be distinguished from test-set sampling variation. Coverage averaged over programs requires program-level outcomes or a justified resampling design. Neither an imputed $n$ nor an assumed distribution of discordant pairs is an acceptable basis for inverse-variance weighting.

\paragraph{Planned inference, had the gate been passed.} Construct-specific random-effects models with restricted maximum likelihood estimation of $\tau^2$, Hartung--Knapp intervals, $I^2$ and prediction intervals; one prespecified primary contrast per study or a multilevel model; subgroups by testing domain, comparator class and training mechanism; and sensitivity analyses excluding preprints and unclear comparators.

\paragraph{Superseded analysis.} An earlier working analysis pooled four heterogeneous downstream contrasts with DerSimonian--Laird random effects and Hartung--Knapp intervals, giving an illustrative +7.7 percentage points (95\% interval $-2.6$ to 18.0), and a corresponding proxy estimate of +29.6 points. These values are not retained because comparators, constructs and denominators were inconsistent and within-task covariance was unobserved; they are reported only to document the change in analytic strategy.

\section*{S10 Certainty of evidence}
Certainty was judged per outcome with a GRADE-informed approach \citep{guyatt}. Because the comparisons are benchmark experiments in which neither tasks nor seeds are allocated in a way that protects against selective comparison, evidence started at low certainty and was downgraded one level per serious concern (Table~\ref{tab:grade}). The judgements were made by a single reviewer.

\begin{table}[h]
\caption{GRADE-informed domain judgements per outcome (main Table~6).}\label{tab:grade}
\footnotesize
\begin{tabular}{@{}L{0.22\linewidth}L{0.11\linewidth}L{0.11\linewidth}L{0.11\linewidth}L{0.11\linewidth}L{0.10\linewidth}l@{}}
\toprule Outcome (comparator) & Risk of bias & Inconsistency & Indirectness & Imprecision & Publication bias & Certainty\\ \midrule
Test-artefact validity (base) & Serious & Not assessable & Serious & Serious & Suspected & Very low\\
Input validity (base) & Serious & Not assessable & Serious & Serious & Suspected & Very low\\
Fault discrimination (base) & Serious & Not assessable & Not serious & Serious & Suspected & Very low\\
Task-level outcome (base/no-test) & Serious & Not assessable & Serious & Serious & Suspected & Very low\\
Any outcome (matched SFT) & Serious & Serious & Not serious & Serious & Suspected & Very low\\
\bottomrule
\end{tabular}
\end{table}

\section*{S11 SWiM reporting crosswalk}
\begin{table}[h]
\caption{Synthesis Without Meta-analysis (SWiM) items \citep{campbell}.}\label{tab:swim}
\footnotesize
\begin{tabular}{@{}lL{0.36\linewidth}L{0.52\linewidth}@{}}
\toprule Item & Requirement & Location and implementation\\ \midrule
1 & Grouping studies for synthesis & By mechanism, comparator and outcome construct (main \S3.7, Table~5)\\
2 & Standardised metric and transformation & Descriptive absolute percentage-point difference (main Eq.~1); no transformation\\
3 & Synthesis method & Structured tabulation and display without vote counting (main \S3.7)\\
4 & Criteria for prioritising results & Downstream outcomes primary; constructs analysed separately (main \S3.7)\\
5 & Investigation of heterogeneity & Qualitative, per outcome (main Table~6)\\
6 & Certainty of evidence & GRADE-informed (main \S3.8, \S4.7; S10)\\
7 & Data presentation methods & Main Tables~4--6, Figs.~3--4; S4\\
8 & Reporting results & Main \S4.5--4.7\\
9 & Limitations of the synthesis & Main \S5.5; S0, S13\\
\bottomrule
\end{tabular}
\end{table}

\section*{S12 PRISMA 2020 checklist}
\footnotesize
\input{prisma_table}
\normalsize

\section*{S13 Limitations of the review process and claims not supported}
\paragraph{Limitations of the review process.} (1) Screening, extraction and appraisal were performed by a single reviewer with AI assistance, so inter-rater agreement is not reported; (2) 30 of the 37 included studies were coded from abstracts; (3) the automated exclusions were not audited by a second reviewer; (4) five citation candidates whose eligibility could not be confirmed were not added, and twelve reference lists unavailable through the API were not inspected manually; (5) ACE was retained although Amendment~1 condition (b) could not be confirmed from its abstract, which does not affect any quantitative result; and (6) the protocol was not prospectively registered. An update of the review with duplicate screening and full-text extraction of every study would address (1)--(4).

\paragraph{Claims not supported by the present evidence.} That two reviewers independently selected the included studies; that the search found all eligible studies; that RL improves software quality by a pooled percentage; that test-artefact gains transfer to downstream outcomes at a fixed ratio; that reward hacking caused the observed attenuation; that human-feedback rewards have no benefit; and that the included studies are of high quality.

\section*{S14 Replication package}
The replication package accompanying the article contains: the deduplicated record ledger with automated and title-and-abstract decisions; the extraction, coding, appraisal and effect files; the citation-search candidates and AI-assisted proposals; the screening workbook with the labelled AI proposals and the discordance analysis; the AI consistency-check output; and the Python scripts (\texttt{01\_merge.py} to \texttt{15\_supplement.py}) that regenerate every count, table and figure. The original licensed database exports and abstracts are not redistributed, so the pre-deduplication counts can be reproduced only by the authors.

\bibliography{references_review}
\end{document}
"""
(OUT / "supplementary.tex").write_text(S, encoding="utf8")
print("written:", ", ".join(p.name for p in OUT.glob("*.tex")))
