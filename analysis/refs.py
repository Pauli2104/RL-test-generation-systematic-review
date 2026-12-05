"""Reference list (APA 7, author-year) for the manuscript.

Included primary studies are formatted from the exported database records (included_studies.csv);
background references were checked against arXiv/DOI metadata on 2026-11-29.
"""
import csv, re
from pathlib import Path

HERE = Path(__file__).parent


def _split_authors(s):
    s = s.strip()
    if " and " in s:
        parts = [p.strip() for p in s.split(" and ")]
    else:
        parts = [p.strip() for p in s.split(";")]
    out = []
    for p in parts:
        if not p:
            continue
        if "," in p:  # "Surname, Given"
            sur, giv = [x.strip() for x in p.split(",", 1)]
        elif re.match(r"^[A-Z][\w'\-]+ [A-Z]\.?$", p) or re.match(r"^[\w'\-]+ [A-Z]\.([A-Z]\.)*$", p):  # Scopus "Li Z."
            sur, giv = p.rsplit(" ", 1)
        else:  # "Given Surname" or "B. Steenhoek"
            bits = p.split()
            sur, giv = bits[-1], " ".join(bits[:-1])
        ini = " ".join(f"{g[0]}." for g in re.split(r"[\s\-]+", giv.replace(".", " ")) if g and g[0].isalpha())
        out.append((sur, ini))
    return out


def apa_authors(lst):
    f = [f"{s}, {i}".strip().rstrip(",") for s, i in lst]
    if len(f) == 1:
        return f[0]
    if len(f) <= 20:
        return ", ".join(f[:-1]) + ", & " + f[-1]
    return ", ".join(f[:19]) + ", ... " + f[-1]


def cite_key(lst, year):
    if len(lst) == 1:
        return f"{lst[0][0]}, {year}"
    if len(lst) == 2:
        return f"{lst[0][0]} & {lst[1][0]}, {year}"
    return f"{lst[0][0]} et al., {year}"


def included():
    out = {}
    for r in csv.DictReader(open(HERE / "included_studies.csv", encoding="utf8")):
        a = _split_authors(r["authors"])
        venue = r["venue"].strip()
        if r["doi"]:
            link = f"https://doi.org/{r['doi']}"
        else:
            link = f"https://doi.org/10.48550/arXiv.{r['arxiv_id']}"
        if venue == "arXiv" or not venue:
            venue_txt = f"arXiv preprint arXiv:{r['arxiv_id']}" if r["arxiv_id"] else "Preprint"
            if r["doi"].startswith("10.1016/j.jss"):
                venue_txt = "Journal of Systems and Software"
        else:
            venue_txt = venue
        title = re.sub(r"\s+", " ", r["title"]).replace("\\", "").strip()
        year = "2025" if r["doi"].startswith("10.1016/j.jss") else r["year"]
        venue_txt = venue_txt.rstrip(".")
        out[r["title"]] = {"key": cite_key(a, year), "ref": f"{apa_authors(a)} ({year}). {title}. *{venue_txt}*. {link}",
                           "sort": (a[0][0].lower() if a else title.lower(), year)}
    return out


BACKGROUND = {
    "alshahwan": ("Alshahwan et al., 2024", "Alshahwan, N., Chheda, J., Finegenova, A., Gokkaya, B., Harman, M., Harper, I., Marginean, A., Sengupta, S., & Wang, E. (2024). Automated unit test improvement using large language models at Meta. In *Companion Proceedings of the 32nd ACM International Conference on the Foundations of Software Engineering* (pp. 185–196). https://doi.org/10.1145/3663529.3663839"),
    "bai": ("Bai et al., 2022", "Bai, Y., Kadavath, S., Kundu, S., Askell, A., Kernion, J., Jones, A., ... Kaplan, J. (2022). Constitutional AI: Harmlessness from AI feedback. *arXiv preprint arXiv:2212.08073*. https://doi.org/10.48550/arXiv.2212.08073"),
    "casper": ("Casper et al., 2023", "Casper, S., Davies, X., Shi, C., Gilbert, T. K., Scheurer, J., Rando, J., ... Hadfield-Menell, D. (2023). Open problems and fundamental limitations of reinforcement learning from human feedback. *Transactions on Machine Learning Research*. https://doi.org/10.48550/arXiv.2307.15217"),
    "christiano": ("Christiano et al., 2017", "Christiano, P. F., Leike, J., Brown, T., Martic, M., Legg, S., & Amodei, D. (2017). Deep reinforcement learning from human preferences. In *Advances in Neural Information Processing Systems 30*. https://doi.org/10.48550/arXiv.1706.03741"),
    "dersimonian": ("DerSimonian & Laird, 1986", "DerSimonian, R., & Laird, N. (1986). Meta-analysis in clinical trials. *Controlled Clinical Trials, 7*(3), 177–188. https://doi.org/10.1016/0197-2456(86)90046-2"),
    "gao": ("Gao et al., 2023", "Gao, L., Schulman, J., & Hilton, J. (2023). Scaling laws for reward model overoptimization. In *Proceedings of the 40th International Conference on Machine Learning* (PMLR 202, pp. 10835–10866). https://doi.org/10.48550/arXiv.2210.10760"),
    "hou": ("Hou et al., 2024", "Hou, X., Zhao, Y., Liu, Y., Yang, Z., Wang, K., Li, L., Luo, X., Lo, D., Grundy, J., & Wang, H. (2024). Large language models for software engineering: A systematic literature review. *ACM Transactions on Software Engineering and Methodology, 33*(8), Article 220. https://doi.org/10.1145/3695988"),
    "inozemtseva": ("Inozemtseva & Holmes, 2014", "Inozemtseva, L., & Holmes, R. (2014). Coverage is not strongly correlated with test suite effectiveness. In *Proceedings of the 36th International Conference on Software Engineering* (pp. 435–445). https://doi.org/10.1145/2568225.2568271"),
    "inthout": ("IntHout et al., 2014", "IntHout, J., Ioannidis, J. P. A., & Borm, G. F. (2014). The Hartung-Knapp-Sidik-Jonkman method for random effects meta-analysis is straightforward and considerably outperforms the standard DerSimonian-Laird method. *BMC Medical Research Methodology, 14*, 25. https://doi.org/10.1186/1471-2288-14-25"),
    "just": ("Just et al., 2014", "Just, R., Jalali, D., Inozemtseva, L., Ernst, M. D., Holmes, R., & Fraser, G. (2014). Are mutants a valid substitute for real faults in software testing? In *Proceedings of the 22nd ACM SIGSOFT International Symposium on Foundations of Software Engineering* (pp. 654–665). https://doi.org/10.1145/2635868.2635929"),
    "kitchenham": ("Kitchenham & Charters, 2007", "Kitchenham, B., & Charters, S. (2007). *Guidelines for performing systematic literature reviews in software engineering* (Technical Report EBSE-2007-01). Keele University and Durham University."),
    "lambert": ("Lambert, 2025", "Lambert, N. (2025). *Reinforcement learning from human feedback*. arXiv preprint arXiv:2504.12501; online edition https://rlhfbook.com. https://doi.org/10.48550/arXiv.2504.12501"),
    "lee_rlaif": ("Lee et al., 2024", "Lee, H., Phatale, S., Mansoor, H., Mesnard, T., Ferret, J., Lu, K., ... Prakash, S. (2024). RLAIF vs. RLHF: Scaling reinforcement learning from human feedback with AI feedback. In *Proceedings of the 41st International Conference on Machine Learning* (PMLR 235, pp. 26874–26901). https://doi.org/10.48550/arXiv.2309.00267"),
    "liu_evalplus": ("Liu et al., 2023", "Liu, J., Xia, C. S., Wang, Y., & Zhang, L. (2023). Is your code generated by ChatGPT really correct? Rigorous evaluation of large language models for code generation. In *Advances in Neural Information Processing Systems 36*. https://doi.org/10.48550/arXiv.2305.01210"),
    "macdiarmid": ("MacDiarmid et al., 2025", "MacDiarmid, M., Wright, B., Uesato, J., Benton, J., Kutasov, J., Price, S., ... Hubinger, E. (2025). Natural emergent misalignment from reward hacking in production RL. *arXiv preprint arXiv:2511.18397*. https://doi.org/10.48550/arXiv.2511.18397"),
    "ouyang": ("Ouyang et al., 2022", "Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright, C. L., Mishkin, P., ... Lowe, R. (2022). Training language models to follow instructions with human feedback. In *Advances in Neural Information Processing Systems 35*. https://doi.org/10.48550/arXiv.2203.02155"),
    "page": ("Page et al., 2021", "Page, M. J., McKenzie, J. E., Bossuyt, P. M., Boutron, I., Hoffmann, T. C., Mulrow, C. D., ... Moher, D. (2021). The PRISMA 2020 statement: An updated guideline for reporting systematic reviews. *BMJ, 372*, n71. https://doi.org/10.1136/bmj.n71"),
    "ralph": ("Ralph et al., 2020", "Ralph, P., bin Ali, N., Baltes, S., Bianculli, D., Diaz, J., Dittrich, Y., ... Vegas, S. (2020). Empirical standards for software engineering research. *arXiv preprint arXiv:2010.03525*. https://doi.org/10.48550/arXiv.2010.03525"),
    "rafailov": ("Rafailov et al., 2023", "Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., & Finn, C. (2023). Direct preference optimization: Your language model is secretly a reward model. In *Advances in Neural Information Processing Systems 36*. https://doi.org/10.48550/arXiv.2305.18290"),
    "schulman": ("Schulman et al., 2017", "Schulman, J., Wolski, F., Dhariwal, P., Radford, A., & Klimov, O. (2017). Proximal policy optimization algorithms. *arXiv preprint arXiv:1707.06347*. https://doi.org/10.48550/arXiv.1707.06347"),
    "shao": ("Shao et al., 2024", "Shao, Z., Wang, P., Zhu, Q., Xu, R., Song, J., Bi, X., ... Guo, D. (2024). DeepSeekMath: Pushing the limits of mathematical reasoning in open language models. *arXiv preprint arXiv:2402.03300*. https://doi.org/10.48550/arXiv.2402.03300"),
    "skalse": ("Skalse et al., 2022", "Skalse, J., Howe, N. H. R., Krasheninnikov, D., & Krueger, D. (2022). Defining and characterizing reward hacking. In *Advances in Neural Information Processing Systems 35*. https://doi.org/10.48550/arXiv.2209.13085"),
    "wang_tse": ("Wang et al., 2024", "Wang, J., Huang, Y., Chen, C., Liu, Z., Wang, S., & Wang, Q. (2024). Software testing with large language models: Survey, landscape, and vision. *IEEE Transactions on Software Engineering, 50*(4), 911–936. https://doi.org/10.1109/TSE.2024.3368208"),
    "wang_swebench": ("Wang et al., 2026", "Wang, Y., Pradel, M., & Liu, Z. (2026). Are \"solved issues\" in SWE-bench really solved correctly? An empirical study. In *Proceedings of the 48th IEEE/ACM International Conference on Software Engineering*. https://doi.org/10.1145/3744916.3764576"),
    "wohlin": ("Wohlin, 2014", "Wohlin, C. (2014). Guidelines for snowballing in systematic literature studies and a replication in software engineering. In *Proceedings of the 18th International Conference on Evaluation and Assessment in Software Engineering* (Article 38). https://doi.org/10.1145/2601248.2601268"),
    "yao": ("Yao et al., 2024", "Yao, S., Shinn, N., Razavi, P., & Narasimhan, K. (2024). τ-bench: A benchmark for tool-agent-user interaction in real-world domains. *arXiv preprint arXiv:2406.12045*. https://doi.org/10.48550/arXiv.2406.12045"),
    "zhong": ("Zhong et al., 2025", "Zhong, Z., Raghunathan, A., & Carlini, N. (2025). ImpossibleBench: Measuring LLMs' propensity of exploiting test cases. *arXiv preprint arXiv:2510.20270*. https://doi.org/10.48550/arXiv.2510.20270"),
}
