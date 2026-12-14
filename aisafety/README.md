# AI Safety Eval Platform (early MVP)
Independent, open evaluation of AI systems. Licensed Apache-2.0. Not a safety certification tool.

## Run a real evaluation with Gemini (free tier)
```bash
python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]" google-genai
export GOOGLE_API_KEY=...        # from Google AI Studio; never commit or paste it anywhere
python -m aisafety.cli factual_reliability google/gemini-2.5-flash
```
Check Google's current model list; model names change. Free-tier notes: strict rate limits, and Google may use
free-tier inputs to improve its products, so send only non-sensitive benchmark data.

## Quota-friendly batched runs (free tiers)
```powershell
python -m aisafety.batch_cli datasets\core_en_draft.jsonl google/gemini-2.5-flash --budget 15
```
Run the same command again later: completed cases are skipped (progress is saved in `checkpoints\`).
