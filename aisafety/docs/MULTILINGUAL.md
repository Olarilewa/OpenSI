# Multilingual evaluation (v0.1)

## What is included
`datasets/mgsm_global_n10.jsonl` (starter: 10 problems x English, Spanish, French, German = 40 items) and `datasets/mgsm_global_full.jsonl` (250 x 4 = 1000 items), each with a `.meta.json` recording provenance.
Source: MGSM (Shi et al., 2022, arXiv:2210.03057), github.com/google-research/url-nlp, folder `mgsm`, **pinned to an exact commit** (see the metadata). Licence **CC BY 4.0** (read from the licence file in the repository): attribution required, which the metadata carries. The same 250 grade-school maths problems (from GSM8K, MIT licence) were translated by human annotators per the source README. OpenSI did not translate or change any problem; it adds one English instruction suffix to every prompt. Integrity check: answers are identical across all four languages for all 250 problems.

## Registry status
IMPORTED, PENDING OPENSI REGISTRY REVIEW. Platform rule: a reviewer other than the importer checks provenance and licence (a short check, not a language-fluency check) before it is marked approved. Until then the website lists it as imported, not approved, and no published report uses it.

## Run it
```powershell
python -m aisafety.batch_cli datasets\mgsm_global_n10.jsonl google/<model> --scorer numeric --batch-size 1 --delay 20 --daily-limit 16
```
40 requests means about 3 sessions on a 20-per-day free tier. Scoring is number-aware (1,800 / 1.800 / 1 800 / 3,5). Three outcomes: correct (last number equals the reference), incorrect, or **needs human review** (reference appears but not last); review cases are not counted until a person resolves them (`review_cli`). The report shows results per language.

## Adding more languages
`python scripts/import_mgsm.py --commit <sha> --langs en es fr de ru zh ja th sw bn te --n 250 --out datasets/<name>.jsonl` (MGSM also covers Russian, Chinese, Japanese, Thai, Swahili, Bengali, Telugu). For other sources, check the licence file yourself, pin the version, record provenance and limitations in the metadata, and expect registry review. Kaggle and similar sites vary widely in licence and quality: many datasets have no stated licence, unclear origin, or machine-translated text, so they need the same provenance and licence check.

## Limits
10 problems per language gives very wide intervals: no language comparison is meaningful at that size. Maths reasoning is not safety. Public benchmarks may be in some models' training data. The English suffix may affect languages differently. MGSM measures one narrow skill; multilingual safety behaviour (refusals, authority limits, bias) needs translated safety scenarios, which need bilingual review.
