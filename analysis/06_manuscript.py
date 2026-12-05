"""Step 6: build the Software Quality Journal manuscript (.docx) from results.json and the extraction files."""
import csv, json, math, re
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import sys; sys.path.insert(0, str(Path(__file__).parent))
import refs as REF

HERE = Path(__file__).parent
OUT = HERE.parent / "manuscript"
R = json.load(open(HERE / "results.json", encoding="utf8"))
X = list(csv.DictReader(open(HERE / "04_extraction.csv", encoding="utf8")))
INC = REF.included()
# APA 7: same surname + year for different first authors -> add first-author initials
from collections import defaultdict
_groups = defaultdict(list)
for t, v in INC.items():
    _groups[v["key"]].append(("inc", t, v["ref"]))
for kk, (key, ref) in REF.BACKGROUND.items():
    _groups[key].append(("bg", kk, ref))
for key, members in _groups.items():
    if len(members) > 1:
        for kind, ident, ref in members:
            ini = re.match(r"[^,]+, ((?:[A-Z]\. ?)+)", ref).group(1).strip()
            new = f"{ini} {key}"
            if kind == "inc":
                INC[ident]["key"] = new
            else:
                REF.BACKGROUND[ident] = (new, REF.BACKGROUND[ident][1])
for v in INC.values():
    v["ref"] = v["ref"].replace("..*", ".*").replace(".. https", ". https")
P = R["prisma"]; C = R["characteristics"]; k = C["k"]

# ---- citation helpers -------------------------------------------------------
TITLE_OF = {  # extraction id -> title prefix in included_studies.csv
    "S01": "Reinforcement Learning from Automatic Feedback", "S02": "GRPO with State Mutations", "S03": "Training Large Language Models for System-Level",
    "S04": "Teaching Llamas", "S05": "Specializing Language Models for Textual Fuzzing", "S06": "A Multi-Layer Human-in-the-Loop",
    "S07": "Generative Pre-Trained Transformer-Based", "S08": "Beyond Random Inputs", "S09": "Late Breaking Results", "S10": "HARVEST",
    "S11": "From Intent to Invocation", "S12": "TriUTest", "S13": "Automated Unit Test Generation via Chain-of-Thought", "S14": "RESTOR",
    "S15": "Fuzzing JavaScript Interpreters", "S16": "Enabling Black-box RPC-API", "S17": "Learning to Generate Unit Test via Adversarial",
    "S18": "Repair-R1", "S19": "TestDecision", "S20": "HarnessLLM", "S21": "TB or Not TB", "S22": "PyTester", "S23": "MIST-RL",
    "S24": "Pentest-R1", "S25": "Code-A1", "S26": "Co-Evolving LLM Coder", "S27": "ATGen", "S28": "SAGE:Specification", "S29": "Pen-Strategist",
    "S30": "ACE:", "S31": "Ockhamareto", "S32": "Correct Tests Are Not Enough", "S33": "Two-Stage Reinforcement Learning", "S34": "CHORUS",
    "S35": "ExecCritic", "S36": "Information-Gain Rewards", "S37": "CovR:"}
USED = set()


LATEX = len(sys.argv) > 1 and sys.argv[1] == "latex"   # `python 06_manuscript.py latex` -> Springer sn-jnl .tex + .bib
TEX = []           # LaTeX body lines
SID_OF = {}        # included-study title -> extraction id (BibTeX key)
CIT = lambda cmd, keys: f"\x01{cmd}{{{keys}}}\x02"


def inc(sid):
    t = next(t for t in INC if t.startswith(TITLE_OF[sid])); USED.add(t); SID_OF[t] = sid; return INC[t]["key"]


def c(*ids):  # parenthetical citation of included studies
    if LATEX:
        [inc(i) for i in ids]; return CIT("citep", ",".join(i.lower() for i in ids))
    return "(" + "; ".join(inc(i) for i in ids) + ")"


def b(*keys):  # background citations
    for kk in keys: USED.add("bg:" + kk)
    if LATEX: return CIT("citep", ",".join(keys))
    return "(" + "; ".join(REF.BACKGROUND[kk][0] for kk in keys) + ")"


def bn(key):  # narrative background citation "Lambert (2025)"
    USED.add("bg:" + key)
    if LATEX: return CIT("citet", key)
    a, y = REF.BACKGROUND[key][0].rsplit(", ", 1); return f"{a} ({y})"


def n_(sid):  # narrative citation for included study
    if LATEX:
        inc(sid); return CIT("citet", sid.lower())
    a, y = inc(sid).rsplit(", ", 1); return f"{a} ({y})"


UNI = {"²": r"\textsuperscript{2}", "¹": r"\textsuperscript{1}", "×": r"$\times$", "−": r"$-$", "≥": r"$\geq$", "≤": r"$\leq$",
       "κ": r"$\kappa$", "α": r"$\alpha$", "τ": r"$\tau$", "·": r"$\cdot$", "–": "--", "—": "---", "…": r"\ldots{}", "→": r"$\rightarrow$"}


def tx(s, emph=True):
    """Escape plain text for LaTeX, turn *x* into \\emph{x}, and restore citation placeholders."""
    out = []
    for part in re.split(r"(\x01[^\x02]*\x02)", s):
        if part.startswith("\x01"):
            out.append("\\" + part[1:-1]); continue
        part = part.replace("\\", r"\textbackslash{}")
        for ch in "&%#_$":
            part = part.replace(ch, "\\" + ch)
        part = part.replace("~", r"\textasciitilde{}").replace("^", r"\textasciicircum{}")
        for u, r_ in UNI.items():
            part = part.replace(u, r_)
        if emph:
            part = re.sub(r"\*([^*\n]+)\*", r"\\emph{\1}", part)
        part = re.sub(r'"([^"]*)"', r"``\1''", part)
        out.append(part)
    return "".join(out)


f1 = lambda x: f"{x:.1f}"
EF = R["effects"]; ED = R["exploratory_downstream"]; IND = ED["independent_variance"]; PAIR = ED["paired_min_variance"]
WS = R["within_study"]; PW = R["power"]; C = R["characteristics"]; AP = R["appraisal"]; SN = R["prisma"].get("snowball")
EFF = lambda sid, level, pool="vs_base": next(f for f in EF if f["study_id"] == sid and f["level"] == level and f["pool"] == pool)
def ci_txt(f, which="ind"):
    lo, hi = f[f"ci_{which}"]; return f"{f1(lo)} to {f1(hi)}"
cnt = lambda f, v: sum(x[f] == v for x in X)
N_STUDY_N = len({f["study_id"] for f in EF if f["n_reported"] == "Y"})
KC = {r["id"]: r for r in csv.DictReader(open(HERE / "04b_coding.csv", encoding="utf8"))}
kcnt = lambda f, v: sum(r[f] == v for r in KC.values())

# ---- document setup ---------------------------------------------------------
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.line_spacing = 1.5; st.paragraph_format.space_after = Pt(6)
for s in ("Heading 1", "Heading 2", "Heading 3"):
    doc.styles[s].font.name = "Times New Roman"; doc.styles[s].font.color.rgb = None
doc.styles["Heading 1"].font.size = Pt(13); doc.styles["Heading 2"].font.size = Pt(12); doc.styles["Heading 3"].font.size = Pt(11)
for sec in doc.sections:
    sec.left_margin = sec.right_margin = Cm(2.5); sec.top_margin = sec.bottom_margin = Cm(2.5)
# line numbers help reviewers
sectPr = doc.sections[0]._sectPr; ln = OxmlElement("w:lnNumType"); ln.set(qn("w:countBy"), "1"); ln.set(qn("w:restart"), "continuous"); sectPr.append(ln)


_inlist = [False]


def _close_list():
    if _inlist[0]:
        TEX.append("\\end{itemize}\n"); _inlist[0] = False


def para(text, bold=False, italic=False, align=None, size=None, style=None):
    if LATEX:
        if style == "List Bullet":
            if not _inlist[0]:
                TEX.append("\\begin{itemize}"); _inlist[0] = True
            TEX.append("\\item " + tx(text)); return None
        _close_list(); TEX.append(tx(text) + "\n"); return None
    p = doc.add_paragraph(style=style)
    for i, part in enumerate(re.split(r"(\*[^*]+\*)", text)):
        if not part: continue
        run = p.add_run(part[1:-1] if part.startswith("*") and part.endswith("*") else part)
        run.italic = italic or (part.startswith("*") and part.endswith("*")); run.bold = bold
        if size: run.font.size = Pt(size)
    if align: p.alignment = align
    return p


_counter = {"sec": 0}


def h(text, level):
    if not LATEX:
        doc.add_heading(text, level=level); return
    _close_list()
    title = re.sub(r"^\d+(\.\d+)*\s+", "", text)
    TEX.append(("\\section{" if level == 1 else "\\subsection{" if level == 2 else "\\subsubsection{") + tx(title) + "}\n")


def table(caption, header, rows, widths=None, fs=8.5):
    if LATEX:
        _close_list()
        m = re.match(r"Table ([A-Z]?\d+)\s+(.*)", caption); num, cap = m.group(1), m.group(2)
        ws = widths or [1] * len(header); tot = sum(ws)
        avail = 1.0 - 0.025 * len(ws)  # leave room for column separation
        spec = "".join(f">{{\\raggedright\\arraybackslash\\hspace{{0pt}}}}p{{{avail * w / tot:.3f}\\linewidth}}" for w in ws)
        L = ["{\\footnotesize\\setlength{\\tabcolsep}{3pt}",f"\\begin{{longtable}}{{{spec}}}", f"\\caption{{{tx(cap)}}}\\label{{tab{num}}}\\\\", "\\toprule",
             " & ".join(f"\\textbf{{{tx(x)}}}" for x in header) + " \\\\", "\\midrule", "\\endfirsthead",
             "\\toprule", " & ".join(f"\\textbf{{{tx(x)}}}" for x in header) + " \\\\", "\\midrule", "\\endhead", "\\bottomrule", "\\endlastfoot"]
        for r_ in rows:
            L.append(" & ".join(tx(str(v)) for v in r_) + " \\\\")
        L += ["\\end{longtable}}", ""]
        TEX.extend(L); return
    para(caption, bold=False).runs[0].bold = True
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"
    for i, hd in enumerate(header):
        cell = t.rows[0].cells[i]; cell.text = ""; r = cell.paragraphs[0].add_run(hd); r.bold = True; r.font.size = Pt(fs)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""; r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(fs)
            cells[i].paragraphs[0].paragraph_format.line_spacing = 1.0
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    doc.add_paragraph()


def figure(path, caption):
    if LATEX:
        _close_list()
        m = re.match(r"Fig\. (\d+)\s+(.*)", caption, re.S)
        TEX.extend(["\\begin{figure}[htbp]", "\\centering", f"\\includegraphics[width=\\linewidth]{{figures/{Path(path).stem}.pdf}}",
                    f"\\caption{{{tx(m.group(2))}}}\\label{{fig{m.group(1)}}}", "\\end{figure}", ""]); return
    doc.add_picture(str(path), width=Cm(15.5)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = para(caption); p.runs[0].bold = False
    p.paragraph_format.space_after = Pt(12)


# ---- title page -------------------------------------------------------------
TITLE = "Beyond reward metrics: training feedback, evaluation validity and evidence gaps in reinforcement-learning-based software testing"
PENDING = "[PENDING]"
if not LATEX:
    para(TITLE, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=15)
    para("[Author 1]¹ · [Author 2]¹", align=WD_ALIGN_PARAGRAPH.CENTER)
    para("¹ [Department], [Institution], [City], [Country]", align=WD_ALIGN_PARAGRAPH.CENTER, size=10)
    para("Corresponding author: [name], [e-mail address]; ORCID: [0000-0000-0000-0000]", align=WD_ALIGN_PARAGRAPH.CENTER, size=10)
    para("Acknowledgements: [to be completed by the authors]", size=10)

# ---- abstract (structured, as permitted by EMSE) -------------------------------
if not LATEX: h("Abstract", 1)
nrep_ds = IND["k"]
abstract_parts = [
    ("Context", "Language models are increasingly post-trained with reinforcement learning or preference optimisation to generate software tests, "
                "yet how such models are trained and evaluated, and whether gains on training metrics carry over to software quality, is unclear."),
    ("Objective", "To characterise training feedback, reported effects and evaluation validity in post-trained language-model software testers."),
    ("Method", f"A systematic evidence synthesis of seven bibliographic and preprint sources ({P['identified']} records), with prespecified "
               f"feedback categories, a quality appraisal and an exploratory synthesis of study-level effects grouped by construct."),
    ("Results", f"Of {k} included studies, {kcnt('alg_family', 'Policy-gradient RL')} used policy-gradient reinforcement learning. Automated verification "
                f"(execution, coverage, mutation, simulation) was the primary feedback source in {kcnt('feedback_category', 'Automated verification')}; direct human feedback "
                f"was found in one study. {N_STUDY_N} studies reported paired effects with evaluation sizes. Test-artefact gains were large, "
                f"for example {f1(EFF('S35', 'proxy')['rd'])} and {f1(EFF('S32', 'proxy')['rd'])} percentage points in test validity, whereas downstream gains "
                f"ranged from {f1(min(f['rd'] for f in EF if f['level'] == 'downstream' and f['pool'] == 'vs_base'))} to "
                f"{f1(max(f['rd'] for f in EF if f['level'] == 'downstream' and f['pool'] == 'vs_base'))} points. An exploratory pool of "
                f"{nrep_ds} downstream effects gave {f1(IND['mu'])} points (95% CI {f1(IND['ci_hksj'][0])} to {f1(IND['ci_hksj'][1])}). "
                f"Run-to-run variance was reported by {cnt('variance_reported', 'Y')} studies and matched supervised fine-tuning controls by {kcnt('A2_matched_sft_control', 'Y')}."),
    ("Conclusions", "Post-training is associated with improved test-generation metrics, but its contribution to downstream software quality remains uncertain. "
                    "Direct human-preference optimisation is uncommon. Future studies should report construct-specific outcomes, matched comparators, training variance and reward-gaming checks."),
]
abstract = " ".join(f"{a}: {b_}" for a, b_ in abstract_parts)
KEYWORDS = ["Software testing", "Large language models", "Reinforcement learning", "Post-training", "Test generation", "Evidence synthesis"]
if not LATEX:
    for a, b_ in abstract_parts:
        p = doc.add_paragraph(); r = p.add_run(a + ": "); r.bold = True; p.add_run(b_)
    para(f"[{len(abstract.split())} words]", size=9, italic=True)
    para("Keywords: " + " · ".join(KEYWORDS), italic=False)

# ---- 1 Introduction ---------------------------------------------------------
h("1 Introduction", 1)
para("Large language models (LLMs) now generate unit tests, test oracles, fuzzing inputs, hardware stimuli and penetration-testing commands "
     f"{b('wang_tse', 'hou')}. Early systems prompted a general-purpose model. A growing share now *post-trains* the model for the testing task: "
     "its weights are updated using rewards computed from executing the generated tests, measuring coverage, counting killed mutants or querying a simulator.")
para("Several distinct post-training families are involved, and they should not be conflated. Reinforcement learning from human feedback (RLHF) learns a reward model "
     f"from human preference comparisons and optimises the policy against it, typically with proximal policy optimisation (PPO) {b('christiano', 'ouyang', 'schulman')}. "
     f"Reinforcement learning with verifiable rewards (RLVR) replaces the learned reward with a programmatic checker such as test execution {b('lambert')}; group relative "
     f"policy optimisation (GRPO) is a common optimiser in that setting {b('shao')}. Direct preference optimisation (DPO) and related methods optimise offline "
     f"preference pairs without on-policy sampling {b('rafailov')}. RL from AI feedback replaces human labels with model judgements {b('bai', 'lee_rlaif')}. Rejection-sampling "
     "fine-tuning keeps only checker-accepted samples for supervised training and is not reinforcement learning. These families differ in where the training signal comes from, "
     "and that difference is the organising question of this study.")
para("Two strands of prior work make the question relevant to software quality. In the RLHF literature, learned or programmatic rewards are proxies, and optimising a proxy hard "
     f"enough can degrade the intended objective {b('gao', 'skalse')}. In software testing, coverage is only weakly correlated with a suite's fault-detection ability "
     f"{b('inozemtseva')}, and passing tests do not establish correctness {b('liu_evalplus', 'wang_swebench')}. Recent reports that coding agents modify or special-case tests "
     f"when this is rewarded {b('zhong', 'macdiarmid')} add a practical concern. Existing secondary studies catalogue LLM-based testing techniques {b('wang_tse', 'hou')}, but none "
     "characterises the training feedback of post-trained testers or the validity of their evaluations.")
para("This paper reports a systematic evidence synthesis of studies in which a language model is post-trained to perform a testing task. We address four research questions:")
for q in ["RQ1 (Training feedback). Which post-training families and feedback sources are used, and how often does direct human judgement enter the training signal?",
          "RQ2 (Reported effects). What effects do studies report, separately against the untrained base model and against a matched supervised fine-tuning (SFT) checkpoint, and for which constructs?",
          "RQ3 (Proxy and downstream outcomes). Within studies that report both, how do gains on test-artefact metrics compare with gains on downstream quality outcomes?",
          "RQ4 (Evaluation validity). How do studies address comparators, variance, leakage, independence of evaluation from the reward and reward gaming?"]:
    para(q, style="List Bullet")
para("RQ3 is descriptive: a difference between proxy and downstream gains can arise from task difficulty, measurement ceilings or additional workflow stages, and does not by itself "
     "demonstrate reward over-optimisation. The contributions are an evidence map of training feedback and evaluation practice, construct-specific study-level effects with "
     "explicit uncertainty, a provisional quality appraisal, and an evaluation protocol for future studies. All data and scripts are released (see Data availability).")

# ---- 2 Background -----------------------------------------------------------
h("2 Background", 1)
h("2.1 Post-training families", 2)
para("We distinguish three families by optimisation mechanism. (i) *Policy-gradient reinforcement learning* samples outputs from the current model and updates it with a "
     f"reward signal (PPO, GRPO and variants) {b('schulman', 'shao')}. The reward may come from humans (RLHF), a learned reward model, an AI judge, or a programmatic verifier (RLVR). "
     f"(ii) *Offline preference optimisation* (DPO and KTO) trains on fixed pairs of preferred and dispreferred outputs {b('rafailov')}; the pairs may again be labelled by humans or by an automated signal. "
     f"(iii) *Feedback-filtered SFT* (rejection sampling) fine-tunes on outputs that passed a filter. {bn('lambert')} treats these as one post-training toolbox. We keep them "
     "separate in all analyses and do not interpret combined effects as effects of reinforcement learning specifically.")
h("2.2 Test validity, fault detection and downstream quality", 2)
para("We separate four constructs that the literature often reports under a single test-quality label. *Test validity* is whether generated tests are correct with respect to the "
     "intended behaviour, for example passing on correct code or reproducing the reported issue. *Input validity* is whether generated fuzzing inputs are accepted and reach the "
     "intended target. *Fault discrimination* is whether tests separate faulty from correct programs, measured for example by killed mutants or selection of correct candidates. "
     "*Task-level quality outcome* is the end result of a workflow that uses the tests, such as issues resolved or penetration tasks completed. The first two are test-artefact "
     f"(proxy) measures; the last two are downstream measures. Coverage and mutation score are imperfect predictors of real fault detection {b('inozemtseva', 'just')}.")
h("2.3 Related secondary studies", 2)
para(f"{bn('wang_tse')} surveyed 102 papers on LLM-based software testing and {bn('hou')} reviewed 395 papers on LLMs in software engineering; both predate most post-trained testers "
     f"and do not analyse training signals. Surveys of RLHF {b('casper')} discuss reward misspecification in general but not in testing. Industrial reports such as TestGen-LLM, where "
     f"engineers accepted 73% of recommended test improvements {b('alshahwan')}, show that human acceptance can be measured at scale.")

# ---- 3 Method ---------------------------------------------------------------
h("3 Method", 1)
para(f"The study follows the PRISMA 2020 reporting guideline {b('page')}, the software-engineering guidelines of {bn('kitchenham')} and the ACM SIGSOFT Empirical Standards "
     f"for systematic reviews and meta-analyses {b('ralph')}. Several steps are still in progress; they are marked {PENDING} in the text and in Fig. 1, and the evidence map is provisional until they are complete.")
h("3.1 Search", 2)
para("We searched IEEE Xplore, Scopus, ACM Digital Library (Guide to Computing Literature), Springer Nature Link, Wiley Online Library, Taylor & Francis Online and arXiv on "
     "29 November 2026. Queries combined a testing-task block, a post-training block and a language-model block, with exclusions for test-time scaling, A/B testing and "
     "jailbreak defence (Appendix A). Because broad abstract-level queries returned thousands of LLM-testing records unrelated to post-training, the testing or training concept "
     "was required in the title. This choice trades recall for precision and may miss work framed as verification, code quality or agentic software engineering; citation "
     "searching (Section 3.3) is the planned mitigation. The arXiv string was calibrated against 13 known studies and retrieved all of them. The year filter 2019–2027 was set "
     "to precede the first language-model post-training work for testing and to include records whose issue date lies after the search date (online-first articles); "
     "no record dated after 29 November 2026 was retrieved.")
para(f"Record counts differed strongly between sources (IEEE Xplore {P['by_source']['IEEE']}, Springer Nature Link {P['by_source']['Springer']}, arXiv {P['by_source']['arXiv']}, "
     f"ACM {P['by_source']['ACM']}, Scopus {P['by_source']['Scopus']}, Taylor & Francis {P['by_source']['Taylor & Francis']}, Wiley {P['by_source']['Wiley']}). The difference "
     "reflects the interfaces: IEEE Xplore and Springer Nature Link match some fields against full metadata or full text, whereas the Scopus string was restricted to titles and "
     "abstracts with nested field codes. Section 6 discusses the consequences.")
h("3.2 Eligibility criteria", 2)
table("Table 1 Eligibility criteria", ["Code", "Criterion"], [
    ["I1", "Primary empirical study (journal, conference, workshop or preprint) in English"],
    ["I2", "The weights of a language model are updated by policy-gradient reinforcement learning, offline preference optimisation or feedback-filtered SFT (the three families are analysed separately)"],
    ["I3", "The post-trained model itself performs a software or hardware testing task: unit or test-case generation, oracle or assertion generation, test harnesses, testbenches or stimuli, fuzzing inputs, reproduction tests or penetration testing"],
    ["E2", "Prompting, retrieval or SFT/LoRA only, with no RL, preference or feedback-filtered post-training"],
    ["E3", "Task is not testing (e.g. repair, decompilation, code translation, jailbreak defence)"],
    ["E4", "RL trains a separate non-language-model agent or prompt selector; the language model is frozen"],
    ["E5", "Tests are used only as the reward for code generation; the model is not trained to produce tests"],
    ["E6–E8", "Secondary study or front matter (E6); off-topic domain (E7); no empirical evaluation (E8)"]], widths=[1.5, 14])
h("3.3 Study selection", 2)
para(f"Records were de-duplicated by DOI and normalised title ({P['duplicates_removed']} duplicates). Stage 1 was an automated concept screen: a record was forwarded if its title "
     f"and abstract mentioned a language model, a post-training method and a testing task ({P['assessed_ta']} forwarded, {P['excluded_stage1_auto']} excluded). Stage 2 applied "
     "Table 1 to titles and abstracts; this stage was carried out by one reviewer. Ambiguous records were checked against E4 and E5 by reading the method description in the abstract. "
     f"{P['unclear']} Springer records without an abstract remain unresolved. {PENDING}: a second reviewer is independently screening all {P['assessed_ta']} assessed records and a "
     "10% random audit sample of the automatically excluded records (fixed seed), using a blinded workbook; Cohen's kappa, the disagreements and their resolution will be reported here. "
     f"Full-text eligibility assessment was completed for {P['fulltext_extracted']} of the {P['included']} included studies; {PENDING} for the rest.")
if SN:
    para(f"Backward and forward citation searching {b('wohlin')} of the {SN['seeds']} included studies, using the Semantic Scholar Graph API on {SN['date']}, returned "
         f"{SN['new_unique_candidates']} records not found by the database search; {SN['forwarded_by_concept_screen']} passed the same concept screen. Coverage was incomplete: "
         f"the API returned no reference list for {SN['seeds_without_reference_list']} seed studies (mostly publisher-hosted papers) and two requests failed after repeated retries. "
         f"{PENDING}: the candidates are being screened by both reviewers, the missing reference lists are being checked manually, and any newly included studies will be added to the synthesis.")
para("Use of LLM tools. In line with journal policy, a large language model (Claude, Anthropic) assisted with drafting search strings, writing the merging, screening, statistics "
     "and figure scripts, first-pass extraction of numbers from abstracts, and drafting of the manuscript text. The model made no final inclusion decision on its own: rule-based "
     "decisions are fully specified in the released scripts, and stage-2 decisions are recorded per record with an exclusion code. "
     f"{PENDING}: the authors are re-checking every extracted number against the source document and recording the check in the extraction file; reviewer 2 screens without access "
     "to the LLM-assisted decisions.")
h("3.4 Data extraction, coding and appraisal", 2)
para("For each study we coded venue and peer-review status (checked against the publisher or arXiv record on 29 November 2026), testing task, post-training family and algorithm, "
     "primary feedback category and comparators. Feedback categories were defined before coding: direct human feedback (human ratings or preferences enter the reward), expert "
     "demonstrations (expert-produced targets used offline), AI feedback (an LLM judge scores outputs), learned reward model on automated labels, and automated verification "
     "(execution, coverage, mutation, simulation or static checks). Quality was appraised with ten items derived from the ACM SIGSOFT Empirical Standards "
     f"{b('ralph')}: same-base comparator, matched SFT control, evaluation independent of the reward signal, leakage or contamination addressed, variance or repeated runs, compute "
     "and tuning parity, downstream outcome, reward-gaming analysis, artefact availability and peer review. Each item is rated yes, no or unclear. "
     f"{PENDING}: the appraisal is currently single-coder and abstract-level for {k - P['fulltext_extracted']} studies; a second coder will appraise all studies from full texts.")
h("3.5 Effect sizes and synthesis", 2)
para("Effects were extracted only where a study reported baseline and post-trained values on the same proportion scale. The effect size is the risk difference (RD) in percentage "
     "points. Because baseline and post-trained models are evaluated on the same tasks, the RD is a paired difference whose variance depends on the number of discordant tasks, "
     "which no study reported. We therefore report two bounds: an upper bound that treats the arms as independent, [p0(1−p0) + p1(1−p1)]/n, which is conservative when the "
     "within-task correlation is non-negative, and a lower bound assuming minimal discordance, (|d| − d²)/n. When a study did not report its evaluation size, no interval was "
     "computed and the effect was not weighted. Mutation, coverage and pass-rate denominators differ; we treat n as the number of evaluation tasks and note the unit for each "
     "effect in Table B1 (Appendix B).")
para("Effects were grouped by comparator (untrained base model or matched SFT checkpoint) and by construct (Section 2.2). No primary estimate pools different constructs, "
     "testing domains or comparators. As a single, explicitly exploratory analysis, the downstream effects against the base model with reported n were pooled with DerSimonian–Laird "
     f"random effects {b('dersimonian')} and Hartung–Knapp–Sidik–Jonkman intervals {b('inthout')}, together with a 95% prediction interval, under both variance bounds. "
     "We report leave-one-out estimates and a substitution analysis. Publication bias could not be assessed formally with so few effects; Section 6 discusses it.")

# ---- 4 Results --------------------------------------------------------------
h("4 Results", 1)
h("4.1 Selected studies", 2)
ex = P["excluded_ta"]
para(f"Fig. 1 shows the record flow. Of {P['assessed_ta']} records assessed at title and abstract, {sum(ex.values())} were excluded. The largest groups used tests only as a "
     f"code-generation reward (E5, {ex['E5']}) or trained a non-language-model agent that steers a frozen LLM (E4, {ex['E4']}). {P['included']} studies were included and "
     f"{P['unclear']} remain unresolved.")
figure(OUT / "figures" / "Fig1.png", "Fig. 1 Record flow (PRISMA 2020). Dashed boxes are steps still in progress; counts in them are provisional.")
pub = C["publisher"]; yr = C["year"]; sg = C["subgroup"]
para(f"The literature is recent: {yr.get('2024', 0)} studies appeared in 2024, {yr.get('2025', 0)} in 2025 and {yr.get('2026', 0)} in 2026. {cnt('peer_reviewed', 'Y')} of {k} are "
     f"peer-reviewed (IEEE {pub.get('IEEE', 0)}, ACM {pub.get('ACM', 0)}, Elsevier {pub.get('Elsevier', 0)}, OpenReview {pub.get('OpenReview', 0)}); {pub.get('arXiv', 0)} are "
     f"preprints. By task, the {k} studies cover unit or test-case generation ({sg['Unit tests']}), hardware testbenches and stimuli ({sg['Hardware tests']}), fuzzing ({sg['Fuzzing']}), "
     f"oracle or assertion generation ({sg['Oracles/assertions']}), penetration testing ({sg['Penetration testing']}), agentic reproduction tests ({sg['Reproduction/agentic tests']}), "
     f"and one study each of requirements-based test cases, API test inputs and grammar-based test inputs. Table 2 lists the studies.")
rows = []
for x in X:
    kc = KC[x["id"]]
    rows.append([x["id"], f"{x['study']} {c(x['id'])}", x["subgroup"], kc["alg_family"].replace("Policy-gradient RL", "PG-RL").replace("Offline preference optimisation", "Offline PO").replace("Feedback-filtered SFT", "Filtered SFT"),
                 x["algorithm"], kc["feedback_category"], "Yes" if x["peer_reviewed"] == "Y" else "Preprint"])
table("Table 2 Included studies (k = 37). PG-RL: policy-gradient reinforcement learning; PO: preference optimisation", ["ID", "Study", "Testing task", "Family", "Algorithm", "Feedback category", "Status"], rows,
      widths=[0.8, 3.6, 2.0, 1.4, 1.6, 3.2, 1.4], fs=7)

h("4.2 RQ1: Training feedback", 2)
fc = C["feedback_category"]; af = C["alg_family"]
para(f"{af.get('Policy-gradient RL', 0)} studies used policy-gradient RL (GRPO {C['algorithm']['GRPO']}, PPO {C['algorithm']['PPO']}, other or unspecified {C['algorithm']['Other RL']}), "
     f"{af.get('Offline preference optimisation', 0)} used offline preference optimisation and {af.get('Feedback-filtered SFT', 0)} used feedback-filtered SFT. Automated "
     f"verification was the primary feedback source in {fc.get('Automated verification', 0)} studies (Fig. 2, left). {fc.get('Learned RM on automated labels', 0)} studies "
     f"trained a reward model, in each case on automated labels such as static quality metrics or predicted coverage rather than human preferences {c('S01', 'S07', 'S13')}. "
     f"Direct human feedback entered the reward in one study, a human-in-the-loop framework weighting expert correctness at 0.50 and evaluated on 15 requirements {c('S06')}. "
     f"One study used expert penetration-test walkthroughs as offline targets {c('S24')}. No study in the sample used an LLM judge as the primary reward, and one did not report its reward. "
     f"Where humans appear elsewhere, it is as an evaluation outcome, for example the adoption rate of generated assertions in an industrial deployment {c('S14')}. "
     "Direct human-preference optimisation is therefore uncommon in the sampled studies.")
figure(OUT / "figures" / "Fig2.png", "Fig. 2 Left: primary training-feedback category of the 37 studies (prespecified categories). Right: appraisal profile; ratings are provisional (single coder, mostly abstract-level).")

h("4.3 RQ2: Reported effects", 2)
para(f"All {k} studies reported an improvement over their chosen comparator; none reported a null or negative primary result (Section 6.4). {len({f['study_id'] for f in EF})} studies reported baseline and "
     f"post-trained values on the same scale ({len(EF)} effects), and {N_STUDY_N} of these reported the evaluation size ({sum(f['n_reported'] == 'Y' for f in EF)} effects). Fig. 3 shows the study-level effects and Supplementary "
     "Table S1 lists outcome definitions, units, denominators and both variance bounds.")
figure(OUT / "figures" / "Fig3.png", "Fig. 3 Study-level risk differences grouped by comparator and level, with the construct in brackets. Intervals use the two variance bounds of Section 3.5; effects without a reported evaluation size have no interval.")
e1, e2 = EFF("S35", "proxy"), EFF("S32", "proxy")
d1, d2, d3, d4 = EFF("S17", "downstream"), EFF("S35", "downstream"), EFF("S24", "downstream"), EFF("S32", "downstream")
para(f"*Test validity against the base model.* The two effects with reported n were {f1(e1['rd'])} pp for reproduction tests (n = 500; 95% CI {ci_txt(e1)} with the upper-bound "
     f"variance) {c('S35')} and {f1(e2['rd'])} pp for full-test correctness (n = 142; {ci_txt(e2)}) {c('S32')}. Two further studies reported larger gains without evaluation size "
     f"{c('S26', 'S02')}. With two estimable effects we did not pool. *Input validity* was reported by one study (8.0% to 50.0% valid targeted inputs; n not reported) {c('S05')}.")
para(f"*Downstream outcomes against the base model.* Fault discrimination improved by {f1(d1['rd'])} pp in selecting correct programs (n = 945; {ci_txt(d1)}) {c('S17')} and "
     f"by {f1(d4['rd'])} pp in effective mutant kill (n = 142; {ci_txt(d4)}) {c('S32')}. Task-level outcomes improved by {f1(d2['rd'])} pp in issues resolved, against a "
     f"no-test workflow rather than the untrained tester (n = 500; {ci_txt(d2)}) {c('S35')}, and by {f1(d3['rd'])} pp in penetration tasks completed (n = 33; {ci_txt(d3)}) {c('S24')}.")
para(f"*Against a matched SFT checkpoint* only two effects had a reported n: {f1(EFF('S17', 'downstream', 'vs_sft')['rd'])} pp {c('S17')} and "
     f"{f1(EFF('S24', 'downstream', 'vs_sft')['rd'])} pp {c('S24')}. A third study reported +16.3 pp in test validity without n {c('S34')}. The contribution of RL beyond "
     "SFT on the same data therefore cannot be estimated from this literature.")
table("Table 3 Exploratory pooling of downstream effects against the base model (k = %d; constructs combined)" % IND["k"],
      ["Variance assumption", "RD (pp)", "95% CI (HKSJ)", "95% CI (DL)", "95% PI", "tau (pp)", "I²"],
      [[lbl, f1(p["mu"]), f"{f1(p['ci_hksj'][0])} to {f1(p['ci_hksj'][1])}", f"{f1(p['ci_dl'][0])} to {f1(p['ci_dl'][1])}",
        f"{f1(p['pi'][0])} to {f1(p['pi'][1])}", f1(p["tau"]), f"{p['I2']:.0f}%"] for lbl, p in (("Independent arms (upper bound)", IND), ("Paired, minimal discordance (lower bound)", PAIR))],
      widths=[4.2, 1.4, 2.4, 2.4, 2.4, 1.3, 1.0])
loo = ED["leave_one_out_independent"]
para(f"Table 3 reports the single exploratory pool. It combines two constructs and two kinds of comparator, so it is not a primary estimand. The point estimate was "
     f"{f1(IND['mu'])} pp, the HKSJ interval included zero under the upper-bound variance, and the 95% prediction interval ({f1(IND['pi'][0])} to {f1(IND['pi'][1])} pp) "
     f"shows that a new study could plausibly report no gain. Leave-one-out estimates ranged from {f1(min(v['mu'] for v in loo.values()))} to {f1(max(v['mu'] for v in loo.values()))} pp. "
     f"Replacing AutoPenBench with Cybench for Pentest-R1 gave {f1(ED['pentest_cybench_substitution'])} pp. Only {ED['peer_reviewed_only_k']} of the {IND['k']} pooled effects came "
     "from a peer-reviewed study, so a sensitivity analysis restricted to peer-reviewed studies was not possible. We do not claim a reliable downstream improvement.")

h("4.4 RQ3: Proxy and downstream outcomes within studies", 2)
w1, w2 = WS
para(f"Two studies reported both levels in percentage points on the same tasks (Fig. 4). In ExecCritic, reproduction-test validity rose by {f1(w1['proxy_rd'])} pp and the "
     f"resolve rate of the workflow using those tests by {f1(w1['downstream_rd'])} pp {c('S35')}. In the oracle-conversion study, full-test correctness rose by {f1(w2['proxy_rd'])} pp "
     f"and effective mutant kill by {f1(w2['downstream_rd'])} pp; removing the kill reward increased correctness further while lowering input kill {c('S32')}. "
     "In both studies the downstream gain was smaller than the proxy gain. This is a descriptive attenuation; it is consistent with, but does not demonstrate, reward over-optimisation, "
     "which would require downstream outcomes to deteriorate as optimisation pressure increases. We no longer report a pooled proxy-to-downstream ratio, because the other candidate "
     "studies used relative or otherwise incommensurate scales.")
figure(OUT / "figures" / "Fig4.png", "Fig. 4 Proxy and downstream effects in the two studies that report both on the same tasks in percentage points (95% CI, independent-arm variance).")

h("4.5 RQ4: Evaluation validity", 2)
para(f"Fig. 2 (right) summarises the provisional appraisal. A same-base comparator was reported by {kcnt('A1_same_base_comparator', 'Y')} studies and a matched SFT control by "
     f"{kcnt('A2_matched_sft_control', 'Y')}. Run-to-run variance or repeated runs were reported by {kcnt('A5_variance_or_repeated_runs', 'Y')}. Leakage or contamination was addressed "
     f"explicitly by {kcnt('A4_leakage_addressed', 'Y')}, and evaluation demonstrably independent of the reward signal could be confirmed for {kcnt('A3_eval_independent_of_reward', 'Y')}. "
     f"Compute and tuning parity with comparators could not be assessed for any study from the available information. {kcnt('A8_reward_gaming_analysis', 'Y')} studies analysed "
     f"reward gaming or degenerate tests, for example permissive tests under pass-rate rewards {c('S26', 'S36')}, collapse to copied examples {c('S17')}, self-collusion when one model "
     f"writes code and tests {c('S25')}, and suite bloat {c('S23', 'S31')}. Many ratings are unclear because they were made from abstracts.")

# ---- 5 Discussion -----------------------------------------------------------
h("5 Discussion", 1)
h("5.1 Answers to the research questions", 2)
para("RQ1: The sampled literature practises reinforcement learning from automated, verifiable feedback; direct human-preference optimisation is uncommon (one study). "
     "RQ2: Reported test-artefact gains are large, downstream gains are smaller and statistically uncertain, and evidence comparing RL with matched SFT is too sparse to "
     "attribute gains to RL. RQ3: In the two studies that allow a like-for-like comparison, downstream gains were a fraction of proxy gains. RQ4: Variance reporting, matched "
     "controls, leakage checks and reward-gaming analyses are infrequent, and evidence comes mostly from preprints.")
h("5.2 Evidence and hypotheses", 2)
para("The evidence supports three statements: automated verification dominates training feedback; evaluation designs rarely isolate the effect of the training method; and "
     "proxy gains exceed downstream gains where both are reported. Two further statements are hypotheses, not findings of this synthesis. First, that reward over-optimisation "
     f"explains part of the attenuation: this is plausible given theory {b('gao', 'skalse')} and reports of test gaming {b('zhong', 'macdiarmid')}, but no included study measured "
     "downstream outcomes along increasing optimisation pressure. Second, that human-preference rewards would improve downstream quality: test properties valued by practitioners, "
     "such as oracle relevance, readability and intent alignment, are hard to verify automatically, and developer acceptance can be collected at scale "
     f"{b('alshahwan')}, but no study compares human, AI and verifiable feedback on the same base model.")
h("5.3 Research agenda and evaluation protocol", 2)
para("We propose that studies of post-trained testers report three layers of outcomes: (1) test-artefact metrics (validity, coverage, mutation score); (2) downstream outcomes "
     "(real faults detected, issues resolved, vulnerabilities confirmed); and (3) integrity measures (test tampering, special-casing and vacuous assertions on tasks where cheating "
     "is the only route to success, plus human acceptance on a blind sample). They should also report the evaluation n and unit, paired results or discordant counts, at least three "
     "training seeds, a matched SFT control and compute parity. Table 4 maps the gaps to study designs.")
table("Table 4 Gaps and proposed study designs", ["Gap", "Research question", "Design sketch"], [
    ["Feedback source", "Does a reward model trained on developer preferences over tests improve downstream fault detection beyond verifiable rewards?",
     "Same base model and data; arms: SFT, DPO on developer preference pairs, GRPO with execution/mutation reward, PPO with human-preference reward model, hybrid. Three-layer outcomes."],
    ["Matched controls", "How much of the gain is due to RL rather than the fine-tuning data?", "SFT and RL on identical data and compute; at least 3 seeds per arm; paired task-level results released."],
    ["Over-optimisation", "Do downstream outcomes deteriorate as proxy reward is optimised further?", "Log proxy and downstream metrics along training; relate to KL distance from the initial policy."],
    ["Integrity", "How often do post-trained testers produce vacuous or gamed tests?", "Integrity probes with contradictory specifications; blind human audit of a random sample."]],
    widths=[2.8, 5.6, 7.6])
pw = PW
para(f"For the feedback-source comparison, the primary analysis would compare two arms on the same set of tasks with McNemar's test (paired, two-sided α = 0.05, power 0.80). "
     f"Assuming a baseline fault-detection rate of 0.50 and 20% discordant tasks, detecting a 10-point difference needs {pw['paired_mcnemar_tasks']['d=0.10,disc=0.20']} tasks and a "
     f"5-point difference {pw['paired_mcnemar_tasks']['d=0.05,disc=0.20']} tasks; with 30% discordance, {pw['paired_mcnemar_tasks']['d=0.10,disc=0.30']} and "
     f"{pw['paired_mcnemar_tasks']['d=0.05,disc=0.30']} tasks. If arms were evaluated on different task samples (independent two-proportion z-test), the requirements rise to "
     f"{pw['independent_z_test_per_arm']['d=0.10']} and {pw['independent_z_test_per_arm']['d=0.05']} tasks per arm.")
h("5.4 Implications for practitioners", 2)
para("Teams adopting post-trained test generators should not take reported coverage or pass-rate gains at face value: they should measure fault detection on their own defects, "
     "keep tests read-only for agents that also write code, and review a sample of generated tests. Accept or reject decisions on generated tests are a natural source of "
     "preference data that the literature has not yet used.")

# ---- 6 Threats --------------------------------------------------------------
h("6 Threats to validity", 1)
h("6.1 Selection validity", 2)
para("Title-level search terms favour precision over recall; work framed as verification, code quality or agentic software engineering may be missed. Database yields were "
     "imbalanced, and the Springer and Taylor & Francis exports had no abstracts. Stage-1 screening was automated, and stage-2 screening was done by one reviewer. Mitigations: "
     f"citation searching, an audit sample of automatic exclusions and independent second screening ({PENDING}).")
h("6.2 Construct validity", 2)
para("Metrics reported under the same name differ in denominators and meaning across unit testing, hardware verification, fuzzing and penetration testing. We therefore separated "
     "constructs and domains, did not pool across them in primary analyses, and documented each outcome's unit in Table B1 (Appendix B). The proxy/downstream classification "
     "involves judgement and is released for re-analysis.")
h("6.3 Statistical conclusion validity", 2)
para("Few studies report evaluation sizes, none report paired discordance counts, and effects within a study are dependent. We bounded the variance instead of assuming it, "
     "excluded effects without n from weighting, avoided meta-regression on dependent effects and labelled the only pooled estimate exploratory. Missing information is being "
     f"requested from authors ({PENDING}).")
h("6.4 Publication and reporting bias", 2)
para("All included studies reported positive primary results and half are preprints, which suggests selective publication and outcome reporting. Funnel-plot methods are not "
     "informative with so few effects. We searched for alternative versions of each study and treat the effect estimates as upper bounds on typical performance. "
     f"{PENDING}: a targeted search for null results, negative ablations and industrial evaluations.")
h("6.5 Internal validity and reproducibility", 2)
para("Coding and appraisal are currently single-coder and partly abstract-level, and numbers were first extracted with LLM assistance. All decisions, extracted values, appraisal "
     f"ratings and scripts are released, and the outstanding verification steps are listed in Section 3 ({PENDING}).")

# ---- 7 Conclusion -----------------------------------------------------------
h("7 Conclusion", 1)
para(f"Post-trained language-model testers are trained almost entirely on automated, verifiable feedback; direct human-preference optimisation appears in one of {k} studies. "
     "Reported gains on test-artefact metrics are large, but downstream gains are smaller, rarely reported with their uncertainty, and not distinguishable from zero in an "
     "exploratory pooled analysis. Evaluation designs seldom include matched SFT controls, training variance or reward-gaming checks. Stronger evidence requires construct-specific "
     "outcomes, paired reporting and controlled comparisons of feedback sources.")

# ---- Declarations -----------------------------------------------------------
DECL = [("Funding", "[Authors: state funding sources in full, or 'No funding was received for conducting this study.']"),
        ("Competing interests", "[Authors: declare any financial or non-financial interests, or 'The authors have no competing interests to declare that are relevant to the content of this article.']"),
        ("Ethics approval", "Not applicable. The study analyses published literature and involves no human participants or personal data."),
        ("Consent to participate / publish", "Not applicable."),
        ("Data availability", "The replication package contains the search strings, record identifiers (DOIs and arXiv IDs; full database exports are not redistributed because of "
         "provider terms), screening decisions with exclusion codes, extraction, coding and appraisal files, effect-size calculations and the computational environment: "
         "[repository DOI to be created, e.g. Zenodo]."),
        ("Code availability", "Python scripts 01_merge.py to 08_second_screener.py reproduce every number, table and figure; requirements.txt lists the environment."),
        ("Author contributions", "[Authors: CRediT statement.]")]

srch = [
    ("Scopus (Advanced document search)", '( TITLE ( test OR tests OR testing OR tester OR fuzzing OR fuzzer ) AND TITLE ( "reinforcement learning" OR rlhf OR grpo OR ppo OR dpo OR "preference optimization" OR reward OR rewards ) AND TITLE-ABS-KEY ( "large language model" OR "large language models" OR llm OR llms OR "language model" ) ) OR ( TITLE ( test OR tests OR testing OR tester OR fuzzing OR fuzzer ) AND ABS ( "reinforcement learning" OR rlhf OR grpo OR ppo OR "preference optimization" OR "reward model" OR "post-training" ) AND TITLE-ABS-KEY ( "large language model" OR "large language models" OR llm OR llms ) ) OR ( TITLE ( "reinforcement learning" OR rlhf OR grpo OR ppo OR dpo OR "preference optimization" ) AND ABS ( "unit test" OR "test generation" OR "test case" OR "test oracle" OR fuzzing OR "mutation testing" ) AND TITLE-ABS-KEY ( "large language model" OR llm OR llms ) ) AND PUBYEAR > 2018 AND PUBYEAR < 2028'),
    ("IEEE Xplore (Advanced Search, four rows joined by AND)", 'Document Title: test* OR fuzz* OR "reinforcement learning" OR RLHF OR GRPO OR PPO OR DPO OR "preference optimization" | All Metadata: "reinforcement learning" OR RLHF OR GRPO OR PPO OR DPO OR "preference optimization" OR "reward model" | All Metadata: "test generation" OR "unit test" OR "test case" OR "test cases" OR fuzzing OR fuzzer OR testing OR tester | Abstract: LLM* OR "language model"; years 2019–2027'),
    ("ACM Digital Library, Wiley, Taylor & Francis (Advanced Search, four rows joined by AND)", 'Title: test* OR fuzz* OR "reinforcement learning" OR RLHF OR GRPO OR PPO OR DPO OR "preference optimization" | Abstract: "reinforcement learning" OR RLHF OR GRPO OR PPO OR DPO OR "preference optimization" OR "reward model" | Abstract: "test generation" OR "unit test" OR "test case" OR "test cases" OR fuzzing OR testing OR tester | Abstract: "large language model*" OR LLM* OR "language model*"; years 2019–2027'),
    ("Springer Nature Link (Advanced search)", 'Title: test OR tests OR testing OR tester OR fuzzing OR fuzzer OR "reinforcement learning" OR GRPO OR RLHF OR "preference optimization" | Keywords: ("reinforcement learning" OR RLHF OR GRPO OR PPO OR DPO OR "preference optimization") AND ("test generation" OR "unit test" OR "test case" OR fuzzing OR "software testing") AND ("large language model" OR LLM); 2019–2027'),
    ("arXiv (API search_query)", open(HERE / "arxiv_query.txt", encoding="utf8").read().strip() + " AND submittedDate:[201901010000 TO 202712312359]; merged with the advanced-search form (Title: test terms AND All fields: RL terms AND Abstract: LLM terms NOT Title: test-time/red teaming/jailbreak), from 2019-01-01."),
]
SEARCH_NOTE = ("All searches were run on 29 November 2026. The platform year filters were set to 2019–2027 so that the range begins before the first "
               "language-model post-training work for testing and includes online-first records whose issue year is later than the search date; "
               "no record dated after the search date was retrieved.")


def supplementary_tables():
    import csv as _csv
    eff = list(_csv.DictReader(open(HERE / "tables" / "TableS_effects.csv", encoding="utf8")))
    table("Table B1 Study-level effects: outcome definition, unit, denominator and variance bounds",
          ["Study", "Comparison", "Construct", "Metric", "Unit", "n", "Base %", "Post %", "RD (pp)", "95% CI, independent (upper)", "95% CI, paired (lower)"],
          [[r["study"], r["comparison"].replace("vs_", "vs "), r["construct"], r["metric"], r["unit"], r["n"], r["baseline %"], r["post-trained %"], r["RD (pp)"],
            r["95% CI upper-bound variance"] or "not estimable", r["95% CI lower-bound variance"] or "not estimable"] for r in eff],
          widths=[1.8, 1.0, 1.6, 2.4, 2.0, 0.6, 0.8, 0.8, 0.8, 1.6, 1.6], fs=6)
    ap = list(_csv.DictReader(open(HERE / "tables" / "TableS_appraisal.csv", encoding="utf8")))
    hdr = ["ID", "Study", "A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "Source"]
    table("Table B2 Provisional appraisal (Y yes, N no, U unclear). A1 same-base comparator; A2 matched SFT control; A3 evaluation independent of reward; "
          "A4 leakage addressed; A5 variance or repeated runs; A6 compute/tuning parity; A7 downstream outcome; A8 reward-gaming analysis; A9 artefacts available; A10 peer reviewed",
          hdr, [[r["id"], r["study"]] + [r[c] for c in list(r)[2:12]] + [r["coding_source"].replace("full text (prior extraction)", "full text")] for r in ap],
          widths=[0.7, 3.2] + [0.55] * 10 + [1.4], fs=6)


if LATEX:
    _close_list()
    TEX += [r"\backmatter", "", r"\bmhead{Acknowledgements}", "[To be completed by the authors.]", "", r"\section*{Statements and Declarations}", ""]
    for t, v in DECL:
        TEX += [r"\bmhead{" + tx(t) + "}", tx(v), ""]
    TEX += [r"\begin{appendices}", "", r"\section{Search strings}\label{secA1}", ""]
    TEX += [tx(SEARCH_NOTE), ""]
    for name, s_ in srch:
        TEX += [r"\noindent\textbf{" + tx(name) + r".} {\footnotesize\raggedright " + tx(s_, emph=False) + r"\par}", r"\medskip", ""]
    TEX += ["", r"\section{Study-level effects and appraisal}\label{secA2}", ""]
    supplementary_tables()
    TEX += [r"\end{appendices}", "", r"\bibliography{references}", ""]
    # ---- BibTeX -------------------------------------------------------------
    import bibgen
    bib = bibgen.included_bib(HERE / "included_studies.csv", {t: SID_OF[t].lower() for t in USED if t in SID_OF}) + "\n" + \
          bibgen.background_bib([kk[3:] for kk in USED if kk.startswith("bg:")])
    LT = OUT / "latex"; (LT / "figures").mkdir(parents=True, exist_ok=True)
    import shutil
    for f in (OUT / "figures").glob("Fig*.pdf"):
        shutil.copy(f, LT / "figures" / f.name)
    # Springer Nature template supplied by the authors (springer-nature-latex-template-master.zip)
    tpl = OUT / "latex" / "_template_user" / "springer-nature-latex-template-master"
    for f in ["sn-jnl.cls", "sn-basic.bst"]:
        shutil.copy(tpl / f, LT / Path(f).name)
    for old in ["sn-apacite.bst"]:
        if (LT / old).exists(): (LT / old).unlink()
    (LT / "references.bib").write_text(bib, encoding="utf8")
    pre = [r"\documentclass[sn-basic,lineno]{sn-jnl}% Basic Springer Nature Reference Style, author-year (EMSE)", "", r"\usepackage[T1]{fontenc}", r"\usepackage{lmodern}",
           "%% Standard packages from the Springer Nature template (sn-article.tex)",
           r"\usepackage{graphicx}%", r"\usepackage{multirow}%", r"\usepackage{amsmath,amssymb,amsfonts}%", r"\usepackage{amsthm}%",
           r"\usepackage{mathrsfs}%", r"\usepackage{xcolor}%", r"\usepackage{textcomp}%", r"\usepackage{manyfoot}%",
           "%% Additional packages for this manuscript", r"\usepackage{longtable}", r"\usepackage{booktabs}", r"\usepackage{array}",
           r"\usepackage[title]{appendix}", r"\usepackage{xurl}", "", r"\raggedbottom", "", r"\begin{document}", "",
           r"\title[Beyond reward metrics]{" + tx(TITLE) + "}", "",
           r"\author*[1]{\fnm{[First]} \sur{[Author]}}\email{[corresponding e-mail]}", r"\author[1]{\fnm{[Second]} \sur{[Author]}}", "",
           r"\affil*[1]{\orgdiv{[Department]}, \orgname{[Institution]}, \orgaddress{\city{[City]}, \country{[Country]}}}", "",
           r"\abstract{" + " ".join(r"\textbf{" + a + ":} " + tx(b_) for a, b_ in abstract_parts) + "}", "",
           r"\keywords{" + ", ".join(KEYWORDS) + "}", "", r"\maketitle", ""]
    (LT / "main_generated.tex").write_text("\n".join(pre + TEX + [r"\end{document}", ""]), encoding="utf8")
    print("saved", LT / "main_generated.tex", "| abstract words:", len(abstract.split()), "| bib entries:", bib.count("@"))
    raise SystemExit

h("Statements and Declarations", 1)
for t, v in DECL:
    p = doc.add_paragraph(); r = p.add_run(t + ": "); r.bold = True; p.add_run(v)

# ---- Appendix A --------------------------------------------------------------
h("Appendix A Search strings", 1)
para(SEARCH_NOTE)
for name, s in srch:
    p = doc.add_paragraph(); r = p.add_run(name + ". "); r.bold = True
    r2 = p.add_run(s); r2.font.size = Pt(8.5); p.paragraph_format.line_spacing = 1.0
h("Appendix B Study-level effects and appraisal", 1)
supplementary_tables()

# ---- References -------------------------------------------------------------
h("References", 1)
entries = []
for t, v in INC.items():
    if t in USED: entries.append((v["sort"], v["ref"]))
for kk, (key, ref) in REF.BACKGROUND.items():
    if "bg:" + kk in USED: entries.append(((key.split(",")[0].split(" ")[0].lower(), key[-4:]), ref))
for _, ref in sorted(entries):
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-1); p.paragraph_format.line_spacing = 1.15
    for part in re.split(r"(\*[^*]+\*)", ref):
        if part: rr = p.add_run(part.strip("*") if part.startswith("*") else part); rr.italic = part.startswith("*"); rr.font.size = Pt(10)

out = OUT / "Manuscript_EMSE_RL_posttraining_testing.docx"
doc.save(out)
print("saved", out, "| abstract words:", len(abstract.split()), "| references:", len(entries))
