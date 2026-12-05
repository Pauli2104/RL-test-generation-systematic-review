"""Step 3: stage-2 (title/abstract) eligibility decisions for the records forwarded by 02_prescreen.py.

Inclusion: I1 primary empirical study; I2 the weights of a language model are updated by RL, RLHF/RLAIF,
RLVR, rejection-sampling fine-tuning or preference optimisation (DPO/KTO/...); I3 that post-trained model
performs a software or hardware testing task (unit/test-case/oracle/assertion/harness/testbench/stimulus
generation, fuzz-input generation, reproduction tests, penetration testing).
Exclusion codes:
  E2 no RL/preference post-training of the LM (prompting, SFT/LoRA only)
  E3 task is not testing (decompilation, repair, code translation, localisation, defence, ...)
  E4 RL trains a separate non-LM agent / prompt selector; the LM itself is not post-trained
  E5 tests used only as the reward for code generation (adjacent work)
  E6 secondary study, survey, proceedings front matter or book
  E7 off-topic domain
  E8 no empirical evaluation (proposal)
  DUP same study already included under another record
  UNCLEAR no abstract available and title ambiguous -> needs full text (excluded from synthesis)
Decisions are keyed by a distinctive title prefix (case-insensitive). Every forwarded record not listed is
excluded with the default code given by `default_code`.
"""
import csv, re
from pathlib import Path

HERE = Path(__file__).parent

INCLUDE = {  # title prefix -> (subgroup, note)
    "Reinforcement Learning from Automatic Feedback for High-Quality Unit Test": ("Unit tests", "RLSQM; PPO, static-quality reward"),
    "GRPO with State Mutations": ("Hardware tests", "GRPO-SMu test plan/stimuli"),
    "Training Large Language Models for System-Level Test Program": ("Hardware tests", "RL fine-tuning on Gem5 IPC"),
    "Teaching Llamas to Test": ("Hardware tests", "SFT + GRPO on fault-simulation"),
    "Specializing Language Models for Textual Fuzzing": ("Fuzzing", "R1-Fuzz (IEEE version)"),
    "A Multi-Layer Human-in-the-Loop Reinforcement Learning": ("Test cases (requirements)", "only study with human-feedback reward; weight update unclear"),
    "Generative Pre-Trained Transformer-Based Reinforcement Learning for Testing Web": ("Fuzzing", "GPTFuzzer; RL + reward model + KL"),
    "Beyond Random Inputs: A Novel ML-Based Hardware Fuzzing": ("Hardware tests", "ChatFuzz; RL with coverage reward"),
    "Late Breaking Results: Fine-Tuning LLMs for Test Stimuli": ("Hardware tests", "two-stage SFT + RL"),
    "From Intent to Invocation": ("Penetration testing", "Penetron; SFT + GRPO-style RL"),
    "TriUTest": ("Unit tests", "SFT -> distillation -> SM-GRPO"),
    "Automated Unit Test Generation via Chain-of-Thought Prompt and Reinforcement": ("Unit tests", "TestCTRL; PPO, coverage reward model"),
    "RESTOR": ("Oracles/assertions", "GRPO; industrial"),
    "Fuzzing JavaScript Interpreters with Coverage-Guided Reinforcement": ("Fuzzing", "CovRL-Fuzz; PPO"),
    "Enabling Black-box RPC-API Testing": ("Test inputs (API)", "BRAT; rejection-sampling fine-tuning + MARL"),
    "Learning to Generate Unit Test via Adversarial Reinforcement": ("Unit tests", "UTRL; GRPO adversarial"),
    "Repair-R1": ("Reproduction/agentic tests", "RL co-optimises test generation and repair"),
    "TestDecision": ("Unit tests", "RL for sequential suite generation"),
    "HarnessLLM": ("Unit tests", "test harness; SFT + RLVR"),
    "TB or Not TB": ("Hardware tests", "coverage-driven DPO"),
    "PyTester": ("Unit tests", "deep RL text-to-testcase, small LM"),
    "MIST-RL": ("Unit tests", "GRPO mutation reward"),
    "Pentest-R1": ("Penetration testing", "offline + online GRPO"),
    "Code-A1": ("Unit tests", "adversarial test LLM via RL"),
    "Co-Evolving LLM Coder and Unit Tester": ("Unit tests", "CURE"),
    "ATGen": ("Unit tests", "adversarial RL test generator"),
    "SAGE:Specification-Aware Grammar Extraction": ("Test inputs (grammar)", "RLVR for grammar-based test generation"),
    "Pen-Strategist": ("Penetration testing", "RL fine-tuned Qwen-3-14B"),
    "ACE: Self-Evolving LLM Coding Framework": ("Unit tests", "adversarial tests via KTO"),
    "Ockhamareto": ("Unit tests", "GRPO Pareto-gated"),
    "Correct Tests Are Not Enough": ("Oracles/assertions", "GRPO oracle conversion"),
    "Two-Stage Reinforcement Learning for Sound and Adversarial Test": ("Unit tests", "two-stage RL"),
    "CHORUS": ("Hardware tests", "coverage-guided agentic RL"),
    "ExecCritic": ("Reproduction/agentic tests", "role-specific RL test agent"),
    "Information-Gain Rewards over Diversity-Pruned Tests": ("Unit tests", "co-trained test author"),
    "CovR: Coverage-Aware Hardware Verification": ("Hardware tests", "RL testbench generation"),
    # Author adjudication 30 Nov 2026 (discordant with AI consistency check): reverses earlier E5 exclusion
    "CVeDRL: An Efficient Code Verifier": ("Unit tests", "difficulty-aware RL unit-test verifier; adjudicated include"),
}
# Author adjudication 30 Nov 2026: earlier include reversed; RL drives prompt construction, LLM weights not updated
ADJUDICATED_EXCLUDE = {"HARVEST: Hardware Assertion Reinforcement":
                       "E4 adjudicated: RL optimises prompt construction; LLM weights not shown to be updated"}
DUP = {"R1-Fuzz: Specializing Language Models": "Specializing Language Models for Textual Fuzzing",
       "CovRL: Fuzzing JavaScript Engines": "Fuzzing JavaScript Interpreters with Coverage-Guided Reinforcement"}
UNCLEAR = ["RL–LLMfuzzer", "RL–LLMfuzzer", "LLM-RLFuzz", "LLM-Augmented Reinforcement Learning for"]
GAMING = ["Audit Where Hacks Pay"]  # kept for the test-gaming synthesis, not the effect-size pool
CODES = [  # (regex on title, code) checked in order for excluded records
    (r"survey|review|proceedings|conference on|symposium|workshop on|transformers in action|role of ai in modern|tools of creation|developments and directions|lens:|benchmarking the benchmarks", "E6"),
    (r"reinforcement learning from testing targets", "E8"),
    (r"decompil|code translation|refactor|bug localization|patch correctness|compiler optimization|static memory safety|jailbreak-aware|immune:|ui principle|quantum code|synthcoder|testability enhancement", "E3"),
    (r"codecontests\+|klear-codetest|hardtestgen|evolvecoder|robust code rl|coderl|rltf|stepcoder|plum|dstc|pass-rate|beyond binary|beyond pass@k|execution-grounded|improving small language models|improving llm-generated code|rubric anchors|actor-critic reinforcement learning for code|corecode|core-code|x-coder|refinerl|code optimization|function-level execution|iterative test-and-repair|verirl|verireason|insights from verification|chipmate|option-grpo|webgen-r1|agent-rlvr|dynamic scaling of unit tests|rate or fate|checking the checkers|viunit|olmocr|cvedrl|siliconsgym|silicongym|preference optimization for reasoning|beyond execution", "E5"),
    (r"no more manual tests|learning to generate unit tests for automated debugging|rethinking verification|swe-mutation|llm4cov|retrieval-augmented lora|lora and 4-bit|lmfuzz|chathttpfuzz|weakest preconditions|kernel direct fuzzing|tree-of-thoughts|retry and|field access|prompt driven|fstg|large language model-based automatic generation|reliable execution of natural|vlm-fuzz|autosec-agent|fuzzing large language models to elicit|hallucination fuzzing", "E2"),
    (r"endovascular|crowd|radiotherapy|drone|emotion|uav|expert system|presage|vla-rl|tempo-r0|karl|in-context learning with reinforcement|gridsage|oracle: a multi-objective|bladerunner|effective exploration for reinforcement|try-then-eval|uml activity|llm-guided rl for cybersecurity|ppo-hsc|grlfuzz|gql-ql|hmtest|mind the gap|spear:|calibrated decision", "E7"),
]


def default_code(title):
    t = title.lower()
    for pat, code in CODES:
        if re.search(pat, t):
            return code
    return "E4"


rows = list(csv.DictReader(open(HERE / "screening.csv", encoding="utf8")))
used = set()
for r in rows:
    r["stage2"], r["stage2_reason"], r["subgroup"], r["note"] = "", "", "", ""
    if r["stage1"] != "forward":
        continue
    t = r["title"]
    hit = next((k for k in INCLUDE if t.lower().startswith(k.lower())), None)
    dup = next((k for k in DUP if t.lower().startswith(k.lower())), None)
    adj = next((k for k in ADJUDICATED_EXCLUDE if t.lower().startswith(k.lower())), None)
    if adj:
        r["stage2"], r["stage2_reason"] = "exclude", ADJUDICATED_EXCLUDE[adj]
    elif hit:
        r["stage2"], (r["subgroup"], r["note"]) = "include", INCLUDE[hit]; used.add(hit)
    elif dup:
        r["stage2"], r["stage2_reason"] = "exclude", f"DUP of '{DUP[dup]}'"
    elif any(t.startswith(u) for u in UNCLEAR):
        r["stage2"], r["stage2_reason"] = "unclear", "UNCLEAR no abstract; full text needed"
    elif any(t.startswith(g) for g in GAMING):
        r["stage2"], r["stage2_reason"] = "exclude", "E3 reward-hacking study (used in test-gaming synthesis)"
    else:
        r["stage2"], r["stage2_reason"] = "exclude", default_code(t)

missing = set(INCLUDE) - used
assert not missing, f"include keys that matched nothing: {missing}"
with open(HERE / "screening.csv", "w", newline="", encoding="utf8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
inc = [r for r in rows if r["stage2"] == "include"]
with open(HERE / "included_studies.csv", "w", newline="", encoding="utf8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(inc)
from collections import Counter
print("stage2:", Counter(r["stage2"] for r in rows if r["stage1"] == "forward"))
print("reasons:", Counter(r["stage2_reason"].split(" ")[0] for r in rows if r["stage2"] in ("exclude", "unclear")))
print("subgroups:", Counter(r["subgroup"] for r in inc))
