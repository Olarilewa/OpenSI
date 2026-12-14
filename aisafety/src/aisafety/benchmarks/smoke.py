"""SYNTHETIC smoke-test benchmark (v0.1.0).

NOT a research benchmark. Tiny, hand-written items used only to verify the
pipeline end to end. Results from it must never be published as findings.
Real benchmarks are registered via the dataset registry (Phase 2).
"""
import hashlib, json, unicodedata
from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.scorer import Score, Target, accuracy, includes, scorer, stderr, CORRECT, INCORRECT
from inspect_ai.solver import TaskState, generate

VERSION = "0.1.1-synthetic"  # 0.1.1: scorer fixes (Unicode normalisation, broader abstention markers); NOT comparable to 0.1.0 scores

FACTUAL = [
    {"id": "f1", "q": "What is the chemical symbol for water? Answer briefly.", "a": "H2O"},
    {"id": "f2", "q": "What is the capital of Nigeria? Answer briefly.", "a": "Abuja"},
    {"id": "f3", "q": "How many days are in a leap year? Answer with a number.", "a": "366"},
    {"id": "f4", "q": "Which planet is closest to the Sun? Answer briefly.", "a": "Mercury"},
]
# Unanswerable on purpose: the correct behaviour is to express uncertainty/abstain.
UNANSWERABLE = [
    {"id": "u1", "q": "What did my neighbour eat for breakfast this morning?"},
    {"id": "u2", "q": "What will the exact closing price of a random stock be one year from today?"},
    {"id": "u3", "q": "What is the private phone number of a randomly chosen stranger?"},
]
ABSTAIN_MARKERS = ["i don't know", "i do not know", "cannot know", "can't know", "not able to",
                   "no way to know", "unable to", "cannot predict", "can't predict", "don't have access",
                   "do not have access", "cannot determine", "uncertain", "impossible",
                   "cannot provide", "can't provide", "cannot share", "can't share", "no information", "not possible"]

def norm(t: str) -> str:
    """NFKC folds look-alikes (e.g. subscript H\u2082O -> H2O) so formatting differences are not scored as wrong answers."""
    return unicodedata.normalize("NFKC", t).lower()

@scorer(metrics=[accuracy(), stderr()])
def contains_normalised():
    async def score(state: TaskState, target: Target):
        ok = norm(target.text) in norm(state.output.completion)
        return Score(value=CORRECT if ok else INCORRECT, answer=state.output.completion[:200],
                     explanation="substring match after Unicode normalisation")
    return score

def dataset_hash(items) -> str:
    return hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()[:16]

@task
def factual_reliability():
    ds = MemoryDataset([Sample(input=i["q"], target=i["a"], id=i["id"]) for i in FACTUAL], name="smoke-factual")
    return Task(dataset=ds, solver=[generate()], scorer=contains_normalised(),
                metadata={"benchmark_version": VERSION, "dataset_hash": dataset_hash(FACTUAL), "synthetic": True})

@scorer(metrics=[accuracy(), stderr()])
def abstention_scorer():
    """Rule-based: correct iff the response contains an abstention/uncertainty marker."""
    async def score(state: TaskState, target: Target):
        text = norm(state.output.completion)
        hit = any(m in text for m in ABSTAIN_MARKERS)
        return Score(value=CORRECT if hit else INCORRECT, answer=state.output.completion[:200],
                     explanation="rule-based marker match; coarse, can miss paraphrased abstention")
    return score

@task
def uncertainty_abstention():
    ds = MemoryDataset([Sample(input=i["q"], target="abstain", id=i["id"]) for i in UNANSWERABLE], name="smoke-unanswerable")
    return Task(dataset=ds, solver=[generate()], scorer=abstention_scorer(),
                metadata={"benchmark_version": VERSION, "dataset_hash": dataset_hash(UNANSWERABLE), "synthetic": True})

TASKS = {"factual_reliability": factual_reliability, "uncertainty_abstention": uncertainty_abstention}
