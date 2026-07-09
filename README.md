# ReadyIndex — AI-Powered GitHub Codebase Analyzer (v0.1.0)

Full-stack app: connect GitHub → pick a public repo → get an AI-generated
project summary, tech-stack detection, bug/code-review report, a code
quality score, and a RAG chat interface over the codebase.

## Stack
- **Backend:** FastAPI, PyGithub, LangChain, ChromaDB, Groq + Gemini (LLM routing), Google/SentenceTransformer embeddings, tree-sitter chunking, SQLite, FastAPI BackgroundTasks.
- **Frontend:** React (Vite), axios, react-router.

## 1. Prerequisites
- Python 3.11+
- Node.js 18+
- A GitHub OAuth App (https://github.com/settings/developers → "New OAuth App")
  - Homepage URL: `http://localhost:5173`
  - Authorization callback URL: `http://localhost:8000/auth/github/callback`
- A Groq API key: https://console.groq.com/keys
- A Google AI API key (Gemini + embeddings): https://aistudio.google.com/apikey

## 2. Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Generate an encryption key and paste it into TOKEN_ENCRYPTION_KEY:
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Fill in GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET / GROQ_API_KEY / GOOGLE_API_KEY / JWT_SECRET

uvicorn app.main:app --reload --port 8000
```

Backend runs at `http://localhost:8000`. Check `http://localhost:8000/health`.

## 3. Frontend setup

```bash
cd frontend
npm install
cp .env.example .env   # defaults already point at localhost:8000
npm run dev
```

Frontend runs at `http://localhost:5173`.

## 4. Using the app
1. Open `http://localhost:5173`, click "Sign in with GitHub".
2. You'll be redirected to GitHub, then back to the app with your public repos listed.
3. Click "Analyze" on a repo — watch the live progress stages (Fetching → Chunking → Embedding → Analyzing → Done).
4. View the summary, tech stack, quality score, and bug list.
5. Click "Chat with this repo" to ask free-form questions answered via RAG over the indexed codebase.

## 5. Testing each phase in isolation

**Auth (Phase 1):**
```bash
curl -i http://localhost:8000/auth/github/login   # should 302 to GitHub
```

**Repo listing (Phase 2):** after logging in via the browser (to get the session cookie), open dev tools → copy the `ri_session` cookie value, then:
```bash
curl http://localhost:8000/repos --cookie "ri_session=<value>"
```

**Fetch + chunk (Phase 3):** from a Python shell inside `backend/`:
```python
from app.github.fetch_service import fetch_repo_files
from app.analysis.chunking import chunk_files
files = fetch_repo_files("<access_token>", "octocat/Hello-World", "master")
chunks = chunk_files(files)
print(len(files), len(chunks))
```

**Embeddings + Chroma (Phase 4):**
```python
from app.analysis.vectorstore import build_vectorstore
store = build_vectorstore("test_collection", chunks)
print(store.similarity_search("what does this file do", k=3))
```

**Analysis chains (Phase 5):**
```python
from app.analysis.chains import generate_repo_summary, review_chunks, compute_score
summary, tech = generate_repo_summary(chunks)
bugs = review_chunks(chunks)
print(summary, tech, compute_score(chunks, bugs))
```

**End-to-end (Phases 6-8):** use the UI — start an analysis from `RepoPicker`, watch `AnalysisDashboard` poll `/analysis/status/{job_id}`, then view results and try the chat page.

## 6. Notes & security
- OAuth scope is `read:user public_repo` only — the app never requests private repo access.
- GitHub access tokens are encrypted at rest (Fernet) and never sent to the frontend; auth uses an httpOnly session cookie (JWT).
- `/analysis/start` is rate-limited per user (`ANALYSIS_RATE_LIMIT_PER_HOUR` in `.env`).
- Embedding provider (`google` | `sentence_transformer`) and LLM provider routing (`groq` | `gemini`) are fully swappable via `.env` — no provider names are hardcoded in business logic.
- Tree-sitter chunking is used where a grammar is available; everything else falls back to `RecursiveCharacterTextSplitter` automatically.

## 7. Known limitations / next steps
- Very large repos are capped (`MAX_FILES_FOR_MAP_STEP` in `chains.py`, `max_chunks` in `review_chunks`) to bound LLM cost/latency — tune as needed.
- ChromaDB here is local/persistent on disk; for multi-instance deployments swap for a hosted vector DB.
- No Celery/Redis — background jobs use FastAPI `BackgroundTasks`, which is fine at this scale but won't survive a server restart mid-job (the job will be left in its last-recorded state; consider a periodic sweeper for orphaned jobs in production).
