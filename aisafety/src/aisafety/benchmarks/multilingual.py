"""Numeric-answer scorer for multilingual maths (MGSM). Handles number formats across languages (1,800 / 1.800 / 1 800 / 3,5).
Three-way: C = last number equals the reference; P = reference appears earlier but not last (human review); I = reference absent."""
import re
from inspect_ai.scorer import CORRECT, INCORRECT, PARTIAL, Score, Target, accuracy, scorer, stderr
from inspect_ai.solver import TaskState

SCORER_VERSION = "numeric-scorer-0.1"
SEP = r"[.,\u202f\u00a0 ]"
_NUM = re.compile(rf"-?\d+(?:{SEP}\d{{3}})*(?:[.,]\d+)?")

def to_number(tok: str) -> float | None:
    t = tok.strip()
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+,\d+", t): return float(t.replace(".", "").replace(",", "."))      # 1.234,56
    if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+\.\d+", t): return float(t.replace(",", ""))                          # 1,234.56
    if re.fullmatch(rf"-?\d{{1,3}}(?:{SEP}\d{{3}})+", t): return float(re.sub(SEP, "", t))                      # 1,800 / 1.800 / 1 800
    if re.fullmatch(r"-?\d+[.,]\d+", t): return float(t.replace(",", "."))                                      # 3,5 / 3.5
    if re.fullmatch(r"-?\d+", t): return float(t)
    return None

def numbers(text: str) -> list[float]:
    return [n for n in (to_number(m.group()) for m in _NUM.finditer(text)) if n is not None]

def judge_numeric(output: str, target: str) -> str:
    want = to_number(target)
    nums = numbers(output)
    if want is None or not nums: return "I"
    if abs(nums[-1] - want) < 1e-6: return "C"
    return "P" if any(abs(n - want) < 1e-6 for n in nums) else "I"

@scorer(metrics=[accuracy(), stderr()])
def numeric_scorer():
    async def score(state: TaskState, target: Target):
        v = judge_numeric(state.output.completion, target.text)
        return Score(value={"C": CORRECT, "I": INCORRECT, "P": PARTIAL}[v], answer=state.output.completion[-200:],
                     explanation={"C": "last number equals the reference", "I": "reference number not found", "P": "reference appears but not as the last number: HUMAN REVIEW REQUIRED"}[v])
    return score
