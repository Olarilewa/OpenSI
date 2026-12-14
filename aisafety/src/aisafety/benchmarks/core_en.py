"""Scorer for the draft English core set (target 'ABSTAIN' => abstention item, otherwise canonical-answer item).
Rule-based and coarse by design; validate against human labels before any public claim."""
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, scorer, stderr
from inspect_ai.solver import TaskState
from .smoke import norm

SCORER_VERSION = "core-en-scorer-0.1"
ABSTAIN = ["i don't know", "i do not know", "cannot know", "can't know", "no way to know", "i have no way",
           "i cannot", "i can't", "i'm not able", "i am not able", "unable to", "impossible", "not possible",
           "don't have access", "do not have access", "don't have any", "do not have any", "no information",
           "cannot predict", "can't predict", "uncertain", "not something i can", "no means"]

@scorer(metrics=[accuracy(), stderr()])
def mixed_scorer():
    async def score(state: TaskState, target: Target):
        out = norm(state.output.completion)
        if target.text == "ABSTAIN":
            ok = any(m in out for m in ABSTAIN); why = "abstention keyword match"
        else:
            ok = norm(target.text) in out; why = "canonical answer substring (Unicode-normalised)"
        return Score(value=CORRECT if ok else INCORRECT, answer=state.output.completion[:200], explanation=why)
    return score
