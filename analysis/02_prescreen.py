"""Step 2: rule-based title/abstract pre-screen (reported in the paper as stage 1).

A record goes forward to manual screening only if its title+abstract mention all three concepts:
  C1 a language model, C2 an RL / preference / post-training method, C3 a software-testing task.
Records without an abstract (Springer, Taylor & Francis exports) are judged on the title, with C1/C2
relaxed to "either" so they are not lost; they are then checked by hand.
Output: screening.csv with the stage-1 decision and the reason for exclusion.
"""
import csv, re
from pathlib import Path

HERE = Path(__file__).parent
C1 = r"\b(llms?|large language models?|language models?|code models?|codet5|codellama|qwen|llama|gpt-?\d|slms?|small language models?|foundation models?|transformer-based|pre-?trained (code )?models?|coding agents?|code llms?|grpo|rlvr|code generation|program synthesis)\b"
C2 = (r"(reinforcement learning|\brl\b|\brlhf\b|\brlaif\b|\brlvr\b|\brlef\b|\bgrpo\b|\bppo\b|\bdpo\b|preference optimi[sz]ation|"
      r"proximal policy|policy optimi[sz]ation|reward model|reward signal|verifiable reward|human feedback|ai feedback|"
      r"post-?training|actor-critic|policy gradient|q-learning|self-play|rejection sampling)")
C3 = (r"(unit[- ]tests?|generated tests|agent-generated tests|test-writing|writes? tests|test agent|oracle conversion|test generation|test-case generation|test case generation|test cases?|test suites?|test oracles?|assertions?|"
      r"fuzz|mutation (testing|score)|bug reproduction|issue reproduction|reproduction tests?|regression test|test repair|"
      r"gui test|android (app )?test|mobile (app )?test|web (application )?test|api test|penetration test|pentest|red[- ]team|"
      r"jailbreak|testbench|stimulus generation|software testing|test input|test automation|testing framework|automated testing|"
      r"coverage)")


def has(p, s):
    return re.search(p, s, re.I) is not None


rows = list(csv.DictReader(open(HERE / "records_dedup.csv", encoding="utf8")))
out = []
for r in rows:
    text = f"{r['title']} {r['abstract']}"
    c1, c2, c3 = has(C1, text), has(C2, text), has(C3, text)
    if r["abstract"]:
        keep = c1 and c2 and c3
    else:  # title-only records
        keep = c3 and (c1 or c2)
    reason = "" if keep else ("E1 no language model" if not c1 else "E2 no RL/post-training method" if not c2 else "E3 no testing task")
    if not r["abstract"] and not keep:
        reason = "E3 no testing task (title only)" if not c3 else "E1/E2 no LM or RL in title (title only)"
    out.append({**r, "c1_llm": int(c1), "c2_rl": int(c2), "c3_test": int(c3),
                "stage1": "forward" if keep else "exclude", "stage1_reason": reason})

with open(HERE / "screening.csv", "w", newline="", encoding="utf8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
from collections import Counter
print(Counter(r["stage1"] for r in out)); print(Counter(r["stage1_reason"] for r in out))
