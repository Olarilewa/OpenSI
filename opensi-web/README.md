# OpenSI web (Next.js 15)
```bash
npm install
cp .env.example .env.local   # configure at least one provider (server-side only)
npm run dev
npm run typecheck && npm run lint && npm run build
```
Assistant providers: Gemini, OpenAI, Anthropic, or any OpenAI-compatible local server (Ollama, LM Studio). Keys never reach the browser.
Not yet built: evaluation workbench UI, auth, incident backend, benchmarks/reports pages, assistant evaluation by the platform itself, shared rate limiting.

## Linking to the evaluation backend (aisafety)
Backend (in the `aisafety` folder, venv active):
```powershell
$env:AISAFETY_API_TOKEN = "choose-a-long-random-secret"
uvicorn aisafety.api.main:app --port 8000
python -m aisafety.runs_cli save result.json --system-name "My system"   # stored PRIVATE
python -m aisafety.runs_cli publish <id>                                  # explicit human decision to publish
```
Web (this folder), in `.env.local`: `AISAFETY_API_URL=http://127.0.0.1:8000` and the same `AISAFETY_API_TOKEN`.
Only published runs, approved datasets and reviewed incidents are shown; if the backend is down the pages say so instead of showing placeholders.
Incident submissions are held for review; raw evidence is never public. Reviewing currently uses the backend API with the dev-auth stub (no reviewer UI or real login yet).

## AI Principal Evaluation pages
`/principal` explains the use case and shows live governance statements; `/register` lists only published, signed assessments (empty until one is published). Backend env: `SUPABASE_JWT_SECRET` for real accounts; grant roles with `users_cli`.

## Choosing the assistant's model
The Assistant page lists all four providers (Gemini, OpenAI, Anthropic, local) in one dropdown, with a group of models under each. A provider with no key on the server shows greyed out with the variable to set. Put the keys in `.env.local` (see `.env.example`) and restart the server:
`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `LOCAL_LLM_BASE_URL` (Ollama `http://localhost:11434/v1`, LM Studio `http://localhost:1234/v1`).
Model names are fetched live from each provider with your key (cached 10 minutes), so you never have to type them. A provider's list can include models that do not work for plain chat; set `GEMINI_MODELS`, `OPENAI_MODELS`, `ANTHROPIC_MODELS` or `LOCAL_LLM_MODELS` (comma-separated) to restrict the dropdown to exactly the models you want. On a public site always set these, because users pick the model and you pay for it. The server rejects any model not in the allowed list.
