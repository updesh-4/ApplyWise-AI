# ApplyWise AI — Architecture

A two-tier app: a **React (Vite) single-page frontend** talks over HTTP/JSON to a
**FastAPI backend**. The backend is **AI-powered via the DeepSeek LLM**
(OpenAI-compatible API) with a **deterministic rule-based fallback** so it never
hard-fails. There is no database and no authentication — all state is in-memory
on the client.

```
┌──────────────────────────────┐        HTTP / JSON         ┌──────────────────────────────┐
│  Frontend (Vite dev server)  │   POST /api/analyze        │  Backend (FastAPI + Uvicorn)  │
│  http://127.0.0.1:5173       │   POST /api/chat           │  http://127.0.0.1:8010        │
│                              │   GET  /api/health         │                               │
│  React 19 SPA (src/main.jsx) │ ─────────────────────────▶ │  main.py                      │
│  - Profile form              │ ◀───────────────────────── │   ├─ rule engine (grounding)  │──┐
│  - Job description editor    │      JSON response         │   └─ LLM generation ──────────┼─▶│ DeepSeek API
│  - Resume preview + score    │                            │                               │  │ deepseek-v4-flash
│  - Chat panel                │   CORS: any localhost port │  in-memory, stateless         │◀─┘ (thinking)
└──────────────────────────────┘                            └──────────────────────────────┘
```

## Components

### Frontend (`frontend/`)
- **Stack:** React 19, Vite 6, plain CSS, `lucide-react`. Single `App` component, `useState`/`useEffect`.
- **Entry:** `index.html` → `src/main.jsx` (mounts `<App/>` into `#root`).
- **Backend URL:** `import.meta.env.VITE_API_URL` with fallback `http://127.0.0.1:8010/api` (`main.jsx:14`). Configure via `frontend/.env`.
- **Networking:** all calls go through `postJSON()` (`main.jsx:24`) — a `fetch` wrapper with a 120s `AbortController` timeout and FastAPI `detail` error parsing.
- **State (ephemeral, client-side):** `profile`, `jobDescription`, `analysis`, `chatMessages`, `chatSending`, `loading`, `error`, `theme`. Only `theme` persists (localStorage); the rest reset on reload.
- **Theming (light/dark):** `styles.css` is fully variable-driven. `getInitialTheme()` reads `localStorage["applywise-theme"]` or the OS `prefers-color-scheme`; a `useEffect` writes `data-theme` onto `<html>` and persists it. A Sun/Moon toggle in the topbar flips it. All colors/shadows come from CSS custom properties defined on `:root` (light) and `[data-theme="dark"]`. Includes gradient accents, panel hover-lift, and entrance animations (respecting `prefers-reduced-motion`).
- **Resume features:** upload a PDF/DOCX to auto-fill the profile (`onUpload`); export the tailored result as **PDF/DOCX** (`exportResume`, blob download); **copy** any section to clipboard (`copyText`); **regenerate/shorten/formalize** a section in place (`refineSection`); **streaming** chat answers (`askChat` reads an SSE stream).

### Backend (`backend/`)
- **Stack:** FastAPI, Uvicorn, Pydantic 2, `openai` SDK (pointed at DeepSeek), `python-dotenv`. Resume I/O uses `reportlab` (PDF), `python-docx` (DOCX), `pypdf` (PDF text), `python-multipart` (uploads). Code: `main.py` + `exporters.py`.
- **Config (env / `.env`):** `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, `DEEPSEEK_MODEL` (default `deepseek-v4-flash`), `DEEPSEEK_REASONING_EFFORT` (`low|medium|high`, blank disables thinking), `DEEPSEEK_TIMEOUT` (default 120s), `CORS_ORIGINS` (optional override).
- **LLM client:** created only if a key is present; `timeout` + `max_retries=1` set (`main.py:27`). If the key/SDK is missing, `_llm_client` stays `None` and the app runs rule-based.
- **CORS:** if `CORS_ORIGINS` is set, uses that allow-list; otherwise an `allow_origin_regex` permits **any** `localhost`/`127.0.0.1` port (so a Vite fallback to 5174 still works) (`main.py:83`).

## How the "AI" works (and degrades)

`analyze_profile()` (`main.py:447`) always computes a **deterministic grounding**
first (skill match via the `SKILL_KEYWORDS` set, keyword counts, role inference,
templated sections). It then calls the LLM:

1. **LLM path (normal):** `llm_generate_resume()` asks DeepSeek for one JSON object
   containing the tailored summary, ATS skills, customized project/experience
   bullets, skill gaps, cover letter, interview questions, **and** the LLM's own
   `matched_skills` / `missing_skills` / `match_score` (judged over the whole JD,
   not the fixed keyword list). Validated values replace the rule-based ones;
   `ai_generated = True`.
2. **Fallback path:** if the LLM is unavailable, errors, times out, or returns
   truncated/invalid JSON (`finish_reason == "length"` is treated as failure),
   the deterministic grounding is returned as-is and `ai_generated = False`. The
   UI surfaces this as an "Offline mode" note.

**Anti-hallucination:** both system prompts forbid inventing skills/jobs/degrees;
gaps the candidate lacks go to `skill_gaps`, never into claimed skills.

**Thinking model note:** `deepseek-v4-flash` is a reasoning model. When
`DEEPSEEK_REASONING_EFFORT` is set, `call_llm()` omits `temperature` (thinking
models ignore it) and reasoning consumes part of `max_tokens` (budgets are sized
to leave room for the answer).

## Request Flow

1. **Generate resume** — "Customize Resume" → `analyze()` validates JD length
   (≥20 chars) client-side, POSTs `{profile, job_description}` to `/api/analyze`.
   Returns `AnalyzeResponse` (incl. `ai_generated`). UI renders score, skill
   chips, resume sections, cover letter, interview questions; seeds the chat.
2. **Chat refinement** — `askChat()` POSTs `{profile, job_description,
   instruction, analysis}`. **The already-generated `analysis` is sent back**, so
   the server does **not** re-run the LLM analysis — it makes a single LLM call
   for the answer (`main.py:553`), grounded in that analysis, with a rule-based
   fallback. A "Thinking…" bubble shows while in flight.
3. **Health** — `GET /api/health` → `{status, ai_enabled, model}`.

### Additional feature endpoints
- **`POST /api/chat/stream`** — same as `/chat` but streams the answer token-by-token
  as **Server-Sent Events** (`data: {"token": "..."}` … `data: [DONE]`). The frontend
  reads `response.body` and appends tokens live (no more dead spinner). Falls back to
  a single rule-based chunk if the LLM is unavailable.
- **`POST /api/refine`** — regenerate / re-tone **one** resume section
  (`regenerate` | `shorter` | `formal` | `impactful` | free text). Returns
  `{content: [...]}`; the UI swaps just that section in place.
- **`POST /api/export`** — generate a downloadable **PDF or DOCX** from the tailored
  analysis (`exporters.build_resume_pdf` / `build_resume_docx`). Streamed back with a
  `Content-Disposition` attachment header.
- **`POST /api/parse-resume`** — multipart upload (PDF/DOCX/TXT). Text is extracted
  (`pypdf` / `python-docx`), then the LLM maps it into the profile fields (JSON);
  fallback dumps raw text into `experience`. Powers "Upload resume → auto-fill".

## Data Model (`backend/main.py`)

- `CandidateProfile` (`:192`) — name, target_role, education, skills, projects, experience, certifications, achievements (all `str`).
- `AnalyzeRequest` (`:203`) — `profile`, `job_description` (min length 20).
- `ResumeSection` (`:208`) / `AnalyzeResponse` (`:213`) — response shape; `AnalyzeResponse` includes `ai_generated: bool`.
- `ChatRequest(AnalyzeRequest)` (`:226`) — adds `instruction` (min 3) and optional `analysis: AnalyzeResponse | None` (the client's prior analysis, to avoid re-analysis).

## Run Targets

| Tier     | Command (from its dir)                                             | URL                       |
|----------|-------------------------------------------------------------------|---------------------------|
| Backend  | `.\.venv\Scripts\python -m uvicorn main:app --reload --port 8010` | http://127.0.0.1:8010     |
| Frontend | `npm run dev`                                                     | http://127.0.0.1:5173     |

Secrets live in `backend/.env` (gitignored; see `.env.example`). A `.claude/launch.json`
lets the Claude preview tool drive the frontend.

## Known Limitations / Future Work
- **Rule-based grounding vocabulary:** when the LLM is *off*, skill match still
  relies on the fixed `SKILL_KEYWORDS` set; unknown skills are invisible in
  fallback mode. (With the LLM on, skills/score come from the model.)
- **No persistence / auth / rate limiting.**
- **True RAG not implemented:** still no resume parsing, embeddings, or vector DB
  (the "RAG-ready" framing remains aspirational — see PROJECT_CONTEXT.md).
