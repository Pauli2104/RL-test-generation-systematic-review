"""BibTeX entries for the LaTeX (sn-jnl, sn-apa) build.

Included studies are generated from the database records (volume/issue/pages looked up in the raw
exports by DOI); background references are written out by hand (metadata checked on 2026-11-29).
"""
import csv, re
from pathlib import Path

DB = Path(__file__).parent.parent / "Databases"
PROPER = {"Verilog", "Python", "JavaScript", "Java", "Android", "RESTful", "REST", "Meta", "Llamas", "Codex", "Qwen", "Gem5",
          "Defects4J", "ChatGPT", "DeepSeekMath", "PRISMA", "SWE-bench", "AI", "RL", "LLM", "LLMs", "GRPO", "DPO", "RLHF", "RLAIF"}
JOURNAL_NAMES = {"ACM Trans. Softw. Eng. Methodol.": "ACM Transactions on Software Engineering and Methodology",
                 "Proc. ACM Softw. Eng.": "Proceedings of the ACM on Software Engineering"}


def _esc(s):
    s = s.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#")
    return re.sub(r"\s+", " ", s).strip()


def _authors(s):
    s = s.strip()
    parts = [p.strip() for p in (s.split(" and ") if " and " in s else s.split(";")) if p.strip()]
    out = []
    for p in parts:
        if "," in p:
            out.append(p)
        elif re.match(r"^[\w'\-]+ ([A-Z]\.)+$", p):  # Scopus "Li Z."
            sur, ini = p.rsplit(" ", 1); out.append(f"{sur}, {ini}")
        elif len(p.split()) == 1:
            out.append("{" + p + "}")
        else:
            bits = p.split(); out.append(f"{bits[-1]}, {' '.join(bits[:-1])}")
    return " and ".join(out)


def _protect_part(part):
    core = re.sub(r"[^\w]", "", part)
    if not core:
        return part
    if core in PROPER or re.search(r"[A-Z]", core[1:]) or (re.search(r"\d", core) and re.search(r"[A-Za-z]", core)):
        return "{" + part + "}"
    return part


def _title(t):
    """Sentence case is applied by the style; protect acronyms, mixed-case names and proper nouns."""
    t = _esc(t.replace("\\", ""))
    words = []
    head, sep, rest = t.partition(":")
    if sep and len(head.split()) <= 2:  # system name before the colon, e.g. "Pen-Strategist:" or "SAGE:Specification-Aware"
        first, _, tail = rest.lstrip().partition(" ") if rest.startswith(" ") else (rest.split(" ")[0], "", " ".join(rest.split(" ")[1:]))
        lead = "{" + head + ":" + ("" if rest.startswith(" ") else first) + "}"
        t = (lead + " " + (first + " " + tail if rest.startswith(" ") else tail)).strip()
    for w in t.split(" "):
        if w.startswith("{") and w.endswith("}"):
            words.append(w)
        else:
            words.append("-".join(_protect_part(p) for p in w.split("-")) if w not in PROPER else "{" + w + "}")
    return _cap_after_colon(" ".join(words))


def _cap_after_colon(t):
    """APA 7 capitalises the first word of a subtitle; brace it so the style does not lowercase it."""
    return re.sub(r"(:\}? )([^{\s}][^\s]*)", r"\1{\2}", t)


def _pages_lookup():
    """DOI -> volume/number/pages from the raw exports."""
    out = {}
    ieee = next(DB.glob("IEEEexport*.csv"), None)
    if ieee:
        for r in csv.DictReader(open(ieee, encoding="utf-8-sig")):
            d = r["DOI"].strip().lower()
            pg = f"{r['Start Page']}--{r['End Page']}" if r["Start Page"] and r["End Page"] else r["Start Page"]
            out[d] = {"volume": r["Volume"], "number": r["Issue"], "pages": pg}
    sc = next(DB.glob("SCOPUSexport*.csv"), None)
    if sc:
        for r in csv.DictReader(open(sc, encoding="utf-8-sig")):
            d = r["DOI"].strip().lower()
            pg = f"{r['Page start']}--{r['Page end']}" if r["Page start"] and r["Page end"] else r["Art. No."]
            out[d] = {"volume": r["Volume"], "number": r["Issue"], "pages": pg}
    acm = DB / "acm.bib"
    if acm.exists():
        for m in re.finditer(r"@\w+\{([^,]+),(.*?)\n\}", acm.read_text(encoding="utf8"), re.S):
            f = dict((k.lower(), v) for k, v in re.findall(r"(\w+)\s*=\s*\{(.*?)\},?\s*\n", m.group(2) + "\n", re.S))
            d = (f.get("doi") or "").lower()
            pg = f.get("pages", "").replace("–", "--") or (f"Article {f['articleno']}" if f.get("articleno") else "")
            out[d] = {"volume": f.get("volume", ""), "number": f.get("number", ""), "pages": pg}
    return out


def included_bib(path, keymap):
    look = _pages_lookup()
    out = []
    for r in csv.DictReader(open(path, encoding="utf8")):
        if r["title"] not in keymap:
            continue
        key, venue, doi = keymap[r["title"]], r["venue"].strip(), r["doi"].strip()
        year = "2025" if doi.startswith("10.1016/j.jss") else r["year"]
        f = {"author": _authors(r["authors"]), "title": _title(r["title"]), "year": year}
        extra = look.get(doi.lower(), {})
        if venue in ("", "arXiv") and not doi.startswith("10.1016/j.jss"):
            typ = "misc"; f["howpublished"] = f"arXiv preprint arXiv:{r['arxiv_id']}"; f["doi"] = f"10.48550/arXiv.{r['arxiv_id']}"
        elif doi.startswith("10.1016/j.jss"):  # volume not in the exports: avoid an empty volume slot
            typ = "misc"; f["howpublished"] = r"\textit{Journal of Systems and Software}"; f["doi"] = doi
        elif re.search(r"Transactions|Trans\.|Journal|Neurocomputing|Proc\. ACM Softw\. Eng", venue):
            typ = "article"; f["journal"] = _esc(JOURNAL_NAMES.get(venue, venue.rstrip("."))); f["doi"] = doi
            for k in ("volume", "number", "pages"):
                if extra.get(k): f[k] = extra[k]
        else:
            typ = "inproceedings"; f["booktitle"] = "{" + _esc(venue) + "}"; f["doi"] = doi
            if extra.get("pages"): f["pages"] = extra["pages"]
        # sn-basic prints the doi field as a link; no separate url field (avoids duplicate links)
        body = ",\n".join(f"  {k} = {{{v}}}" for k, v in f.items() if v)
        out.append(f"@{typ}{{{key},\n{body}\n}}\n")
    return "\n".join(out)


BG = {
    "alshahwan": """@inproceedings{alshahwan,
  author = {Alshahwan, Nadia and Chheda, Jubin and Finegenova, Anastasia and Gokkaya, Beliz and Harman, Mark and Harper, Inna and Marginean, Alexandru and Sengupta, Shubho and Wang, Eddy},
  title = {Automated unit test improvement using large language models at {Meta}},
  booktitle = {Companion Proceedings of the 32nd ACM International Conference on the Foundations of Software Engineering},
  pages = {185--196}, year = {2024}, doi = {10.1145/3663529.3663839}}""",
    "bai": """@misc{bai,
  author = {Bai, Yuntao and Kadavath, Saurav and Kundu, Sandipan and Askell, Amanda and Kernion, Jackson and Jones, Andy and others},
  title = {Constitutional {AI}: Harmlessness from {AI} feedback}, howpublished = {arXiv preprint arXiv:2212.08073}, year = {2022}, doi = {10.48550/arXiv.2212.08073}}""",
    "casper": """@misc{casper,
  author = {Casper, Stephen and Davies, Xander and Shi, Claudia and Gilbert, Thomas Krendl and Scheurer, J{\\'e}r{\\'e}my and Rando, Javier and others},
  title = {Open problems and fundamental limitations of reinforcement learning from human feedback},
  howpublished = {\\textit{Transactions on Machine Learning Research}}, year = {2023}, doi = {10.48550/arXiv.2307.15217}}""",
    "christiano": """@inproceedings{christiano,
  author = {Christiano, Paul F. and Leike, Jan and Brown, Tom and Martic, Miljan and Legg, Shane and Amodei, Dario},
  title = {Deep reinforcement learning from human preferences}, booktitle = {Advances in Neural Information Processing Systems 30}, year = {2017}, doi = {10.48550/arXiv.1706.03741}}""",
    "dersimonian": """@article{dersimonian,
  author = {DerSimonian, Rebecca and Laird, Nan}, title = {Meta-analysis in clinical trials}, journal = {Controlled Clinical Trials},
  volume = {7}, number = {3}, pages = {177--188}, year = {1986}, doi = {10.1016/0197-2456(86)90046-2}}""",
    "gao": """@inproceedings{gao,
  author = {Gao, Leo and Schulman, John and Hilton, Jacob}, title = {Scaling laws for reward model overoptimization},
  booktitle = {Proceedings of the 40th International Conference on Machine Learning}, series = {PMLR}, volume = {202}, pages = {10835--10866}, year = {2023}, doi = {10.48550/arXiv.2210.10760}}""",
    "hou": """@article{hou,
  author = {Hou, Xinyi and Zhao, Yanjie and Liu, Yue and Yang, Zhou and Wang, Kailong and Li, Li and Luo, Xiapu and Lo, David and Grundy, John and Wang, Haoyu},
  title = {Large language models for software engineering: A systematic literature review}, journal = {ACM Transactions on Software Engineering and Methodology},
  volume = {33}, number = {8}, pages = {220:1--220:79}, year = {2024}, doi = {10.1145/3695988}}""",
    "inozemtseva": """@inproceedings{inozemtseva,
  author = {Inozemtseva, Laura and Holmes, Reid}, title = {Coverage is not strongly correlated with test suite effectiveness},
  booktitle = {Proceedings of the 36th International Conference on Software Engineering}, pages = {435--445}, year = {2014}, doi = {10.1145/2568225.2568271}}""",
    "inthout": """@article{inthout,
  author = {IntHout, Joanna and Ioannidis, John P. A. and Borm, George F.},
  title = {The {Hartung-Knapp-Sidik-Jonkman} method for random effects meta-analysis is straightforward and considerably outperforms the standard {DerSimonian-Laird} method},
  journal = {BMC Medical Research Methodology}, volume = {14}, pages = {25}, year = {2014}, doi = {10.1186/1471-2288-14-25}}""",
    "just": """@inproceedings{just,
  author = {Just, Ren{\\'e} and Jalali, Darioush and Inozemtseva, Laura and Ernst, Michael D. and Holmes, Reid and Fraser, Gordon},
  title = {Are mutants a valid substitute for real faults in software testing?}, booktitle = {Proceedings of the 22nd ACM SIGSOFT International Symposium on Foundations of Software Engineering},
  pages = {654--665}, year = {2014}, doi = {10.1145/2635868.2635929}}""",
    "kitchenham": """@techreport{kitchenham,
  author = {Kitchenham, Barbara and Charters, Stuart}, title = {Guidelines for performing systematic literature reviews in software engineering},
  institution = {Keele University and Durham University}, number = {EBSE-2007-01}, year = {2007}}""",
    "lambert": """@misc{lambert,
  author = {Lambert, Nathan}, title = {Reinforcement learning from human feedback}, howpublished = {arXiv preprint arXiv:2504.12501; online edition at rlhfbook.com},
  year = {2025}, doi = {10.48550/arXiv.2504.12501}}""",
    "lee_rlaif": """@inproceedings{lee_rlaif,
  author = {Lee, Harrison and Phatale, Samrat and Mansoor, Hassan and Mesnard, Thomas and Ferret, Johan and Lu, Kellie and others},
  title = {{RLAIF} vs. {RLHF}: Scaling reinforcement learning from human feedback with {AI} feedback}, booktitle = {Proceedings of the 41st International Conference on Machine Learning},
  series = {PMLR}, volume = {235}, pages = {26874--26901}, year = {2024}, doi = {10.48550/arXiv.2309.00267}}""",
    "liu_evalplus": """@inproceedings{liu_evalplus,
  author = {Liu, Jiawei and Xia, Chunqiu Steven and Wang, Yuyao and Zhang, Lingming},
  title = {Is your code generated by {ChatGPT} really correct? {R}igorous evaluation of large language models for code generation},
  booktitle = {Advances in Neural Information Processing Systems 36}, year = {2023}, doi = {10.48550/arXiv.2305.01210}}""",
    "macdiarmid": """@misc{macdiarmid,
  author = {MacDiarmid, Monte and Wright, Benjamin and Uesato, Jonathan and Benton, Joe and Kutasov, Jon and Price, Sara and others},
  title = {Natural emergent misalignment from reward hacking in production {RL}}, howpublished = {arXiv preprint arXiv:2511.18397}, year = {2025}, doi = {10.48550/arXiv.2511.18397}}""",
    "ouyang": """@inproceedings{ouyang,
  author = {Ouyang, Long and Wu, Jeff and Jiang, Xu and Almeida, Diogo and Wainwright, Carroll L. and Mishkin, Pamela and others},
  title = {Training language models to follow instructions with human feedback}, booktitle = {Advances in Neural Information Processing Systems 35}, year = {2022}, doi = {10.48550/arXiv.2203.02155}}""",
    "page": """@article{page,
  author = {Page, Matthew J. and McKenzie, Joanne E. and Bossuyt, Patrick M. and Boutron, Isabelle and Hoffmann, Tammy C. and Mulrow, Cynthia D. and others},
  title = {The {PRISMA} 2020 statement: An updated guideline for reporting systematic reviews}, journal = {BMJ}, volume = {372}, pages = {n71}, year = {2021}, doi = {10.1136/bmj.n71}}""",
    "ralph": """@misc{ralph,
  author = {Ralph, Paul and {bin Ali}, Nauman and Baltes, Sebastian and Bianculli, Domenico and Diaz, Jessica and Dittrich, Yvonne and others},
  title = {Empirical standards for software engineering research}, howpublished = {arXiv preprint arXiv:2010.03525 (ACM SIGSOFT Empirical Standards)}, year = {2020}, doi = {10.48550/arXiv.2010.03525}}""",
    "rafailov": """@inproceedings{rafailov,
  author = {Rafailov, Rafael and Sharma, Archit and Mitchell, Eric and Ermon, Stefano and Manning, Christopher D. and Finn, Chelsea},
  title = {Direct preference optimization: Your language model is secretly a reward model}, booktitle = {Advances in Neural Information Processing Systems 36}, year = {2023}, doi = {10.48550/arXiv.2305.18290}}""",
    "schulman": """@misc{schulman,
  author = {Schulman, John and Wolski, Filip and Dhariwal, Prafulla and Radford, Alec and Klimov, Oleg}, title = {Proximal policy optimization algorithms},
  howpublished = {arXiv preprint arXiv:1707.06347}, year = {2017}, doi = {10.48550/arXiv.1707.06347}}""",
    "shao": """@misc{shao,
  author = {Shao, Zhihong and Wang, Peiyi and Zhu, Qihao and Xu, Runxin and Song, Junxiao and Bi, Xiao and others},
  title = {{DeepSeekMath}: Pushing the limits of mathematical reasoning in open language models}, howpublished = {arXiv preprint arXiv:2402.03300}, year = {2024}, doi = {10.48550/arXiv.2402.03300}}""",
    "skalse": """@inproceedings{skalse,
  author = {Skalse, Joar and Howe, Nikolaus H. R. and Krasheninnikov, Dmitrii and Krueger, David}, title = {Defining and characterizing reward hacking},
  booktitle = {Advances in Neural Information Processing Systems 35}, year = {2022}, doi = {10.48550/arXiv.2209.13085}}""",
    "wang_tse": """@article{wang_tse,
  author = {Wang, Junjie and Huang, Yuchao and Chen, Chunyang and Liu, Zhe and Wang, Song and Wang, Qing},
  title = {Software testing with large language models: Survey, landscape, and vision}, journal = {IEEE Transactions on Software Engineering},
  volume = {50}, number = {4}, pages = {911--936}, year = {2024}, doi = {10.1109/TSE.2024.3368208}}""",
    "wang_swebench": """@inproceedings{wang_swebench,
  author = {Wang, You and Pradel, Michael and Liu, Zhongxin}, title = {Are ``solved issues'' in {SWE-bench} really solved correctly? {A}n empirical study},
  booktitle = {Proceedings of the 48th IEEE/ACM International Conference on Software Engineering}, year = {2026}, doi = {10.1145/3744916.3764576}}""",
    "wohlin": """@inproceedings{wohlin,
  author = {Wohlin, Claes}, title = {Guidelines for snowballing in systematic literature studies and a replication in software engineering},
  booktitle = {Proceedings of the 18th International Conference on Evaluation and Assessment in Software Engineering}, pages = {38:1--38:10}, year = {2014}, doi = {10.1145/2601248.2601268}}""",
    "yao": """@misc{yao,
  author = {Yao, Shunyu and Shinn, Noah and Razavi, Pedram and Narasimhan, Karthik}, title = {$\\tau$-bench: A benchmark for tool-agent-user interaction in real-world domains},
  howpublished = {arXiv preprint arXiv:2406.12045}, year = {2024}, doi = {10.48550/arXiv.2406.12045}}""",
    "zhong": """@misc{zhong,
  author = {Zhong, Ziqian and Raghunathan, Aditi and Carlini, Nicholas}, title = {{ImpossibleBench}: Measuring {LLMs}' propensity of exploiting test cases},
  howpublished = {arXiv preprint arXiv:2510.20270}, year = {2025}, doi = {10.48550/arXiv.2510.20270}}""",
}


def _post(entry):
    """Protect booktitle capitalisation and add a DOI URL (sn-apacite prints DOIs only for some types)."""
    entry = re.sub(r"booktitle = \{([^{}]*)\}", lambda m: "booktitle = {{" + m.group(1) + "}}", entry)
    entry = re.sub(r"(\n\s+title = \{)(.*?)(\},)", lambda m: m.group(1) + _cap_after_colon(m.group(2)) + m.group(3), entry, count=1, flags=re.S)
    d = re.search(r"doi = \{([^}]*)\}", entry)
    if False and d and "url =" not in entry:  # not needed with sn-basic, which prints the doi field
        entry = entry[:entry.rindex("}")] + ", url = {https://doi.org/" + d.group(1) + "}}"
    return entry


def background_bib(keys):
    return "\n".join(_post(BG[k]) + "\n" for k in sorted(set(keys)))
