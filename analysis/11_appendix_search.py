"""Write ../manuscript/latex/appendix_search.tex (Appendix A: full search strings per database) from 06_manuscript.py's srch list."""
import re
from pathlib import Path

HERE = Path(__file__).parent
src = open(HERE / "06_manuscript.py", encoding="utf8").read()
i = src.index("srch = ["); j = src.index("\n]\n", i) + 3
ns = {"HERE": HERE, "open": open}
exec(src[i:j], ns)


def esc(s):
    s = s.replace("\\", r"\textbackslash{}")
    for ch in "&%#_$":
        s = s.replace(ch, "\\" + ch)
    s = s.replace("~", r"\textasciitilde{}").replace("^", r"\textasciicircum{}").replace("–", "--").replace("|", r"\textbar{}")
    s = s.replace("<", r"\textless{}").replace(">", r"\textgreater{}")
    return re.sub(r'"([^"]*)"', r"``\1''", s)


out = []
for name, s in ns["srch"]:
    out.append(r"\noindent\textbf{" + esc(name) + r".} {\footnotesize\raggedright " + esc(s) + r"\par}" + "\n" + r"\medskip" + "\n")
(HERE.parent / "manuscript" / "latex" / "appendix_search.tex").write_text("\n".join(out), encoding="utf8")
print(len(ns["srch"]), "search strings written")
