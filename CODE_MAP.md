# ApplyWise AI — Code Map

File-by-file and symbol-by-symbol index. Line numbers reflect the current tree.

## Repository Layout

```
testing1/
├── README.md                 Run instructions
├── PROJECT_CONTEXT.md        Product vision / pitch (aspirational future RAG)
├── ARCHITECTURE.md           System design
├── CODE_MAP.md               This file
├── .gitignore                Ignores .env, venv, node_modules, dist, logs
├── .claude/launch.json       Preview-tool config for the frontend dev server
├── backend/
│   ├── main.py               Backend API + LLM + rule engine
│   ├── exporters.py          PDF/DOCX resume builders (reportlab / python-docx)
│   ├── requirements.txt       fastapi, uvicorn, pydantic, openai, python-dotenv, reportlab, python-docx, pypdf, python-multipart
│   ├── .env                   Secrets (gitignored): DeepSeek key + model config
│   ├── .env.example           Template for .env
│   ├── .venv/                 Python 3.10 virtualenv
│   └── server.log/.err.log    Captured run logs
└── frontend/
    ├── index.html             HTML shell, loads /src/main.jsx
    ├── package.json           Vite scripts + deps (react, react-dom, lucide-react; dev: vite, plugin-react)
    ├── vite.config.js         React plugin + dev server host/port
    ├── .env.example           Template (VITE_API_URL)
    ├── src/
    │   ├── main.jsx           ENTIRE React app (single App component)
    │   └── styles.css         All styling: CSS-variable theming (light/dark), effects, responsive, print
    └── node_modules/
```

## Backend — `backend/main.py`

### Config & LLM client
| Lines     | Symbol                          | Role |
|-----------|---------------------------------|------|
| 14        | `load_dotenv()`                 | Load `backend/.env` |
| 16–25     | `DEEPSEEK_*` constants           | API key, base URL, model, reasoning effort, timeout |
| 27–40     | `_llm_client`                    | OpenAI client → DeepSeek (timeout + max_retries); `None` if no key |
| 42–43     | `llm_available()`                | True when the client is configured |
| 46–74     | `call_llm()`                     | Single chat call. Omits `temperature` when reasoning is on; returns `None` on error or `finish_reason == "length"` (truncation) |
| 83        | `app` (FastAPI)                  | App instance (v0.3.0) |
| 85–102    | CORS middleware                  | `CORS_ORIGINS` allow-list, else regex for any localhost port |

### Vocabularies & models
| Lines     | Symbol                          | Role |
|-----------|---------------------------------|------|
| 106–155   | `SKILL_KEYWORDS`                 | Fixed skill vocabulary (rule-based grounding/fallback) |
| 157–189   | `STOPWORDS`                      | Stopwords for keyword extraction |
| 192–200   | `CandidateProfile`               | Profile form model |
| 203–205   | `AnalyzeRequest`                 | `profile` + `job_description` (min 20) |
| 208–210   | `ResumeSection`                  | `{title, content[]}` |
| 213–224   | `AnalyzeResponse`                | Response; includes `ai_generated: bool` |
| 226–230   | `ChatRequest`                    | Adds `instruction` (min 3) + optional `analysis` (client's prior analysis) |

### Rule-based engine (grounding + fallback)
| Lines     | Symbol                          | Role |
|-----------|---------------------------------|------|
| 233–243   | `normalize_text`, `split_lines`, `words` | Text helpers |
| 245–253   | `extract_skills`                 | Match `SKILL_KEYWORDS` via word-boundary regex |
| 255–259   | `extract_keywords`               | Top-N frequent non-stopword tokens |
| 261–272   | `infer_role`                     | Regex to guess role title from JD |
| 274–283   | `unique_keep_order`              | Order-preserving de-dup |
| 285–305   | `relevant_bullets`, `stronger_bullet` | Rank/rewrite profile lines |
| 308–345   | `build_sections`                 | 5 rule-based resume sections |
| 347–360   | `build_cover_letter`             | Templated cover letter |
| 362–371   | `build_interview_questions`      | Templated interview Qs |

### LLM generation & orchestration
| Lines     | Symbol                          | Role |
|-----------|---------------------------------|------|
| 374–385   | `RESUME_SYSTEM_PROMPT`           | Anti-hallucination resume-writer prompt |
| 387–427   | `llm_generate_resume`            | One JSON call → sections, cover, interview Qs, **matched/missing skills, match_score**; returns dict or `None` |
| 429–437   | `_as_list`                       | Coerce ragged LLM values to clean string lists |
| 439–445   | `_clean_skill_list`              | De-dup + cap LLM skill lists |
| 447–509   | `analyze_profile(use_llm=True)`  | Compute grounding → merge LLM output → `AnalyzeResponse` (`ai_generated`). `use_llm=False` = rule-only, no network |
| 511–519   | `CHAT_SYSTEM_PROMPT`             | Chat coach prompt |
| 523–539   | `rule_based_chat_answer`         | Keyword-routed fallback answer |

### Endpoints
| Lines     | Endpoint                        | Role |
|-----------|---------------------------------|------|
| `GET /api/health`               | | `{status, ai_enabled, model}` |
| `POST /api/analyze`             | | Returns `AnalyzeResponse` |
| `POST /api/chat`                | | Reuses `request.analysis` (or cheap rule-based grounding) → **single** LLM answer call → `{answer, ai}` |
| `POST /api/chat/stream`         | | Same, but **SSE** token stream (`stream_llm`); rule-based fallback as one chunk |
| `POST /api/refine`              | | Regenerate/re-tone one section → `{content, ai}` |
| `POST /api/export`              | | PDF/DOCX download via `exporters` (StreamingResponse + Content-Disposition) |
| `POST /api/parse-resume`        | | Multipart upload → extract text → LLM → profile fields |

Supporting symbols: `stream_llm` (:87, streaming generator), `_build_chat_prompt`
(:600), `RefineRequest`/`ExportRequest` models (:266/:275),
`_extract_resume_text` + `PARSE_SYSTEM_PROMPT` (resume text extraction).

## Backend — `backend/exporters.py`
| Symbol               | Role |
|----------------------|------|
| `build_resume_pdf`   | Tailored analysis → PDF bytes (reportlab Platypus) |
| `build_resume_docx`  | Tailored analysis → DOCX bytes (python-docx, bordered headings) |

## Frontend — `frontend/src/main.jsx`

| Lines     | Symbol                          | Role |
|-----------|---------------------------------|------|
| 1–13      | imports                         | React (+ `useEffect`), lucide-react (incl. Sun/Moon), styles |
| 14        | `API_URL`                       | `VITE_API_URL` env or local default |
| 15        | `THEME_KEY`                     | localStorage key `"applywise-theme"` |
| 17–25     | `getInitialTheme()`             | Saved theme → else OS `prefers-color-scheme` |
| 27–28     | `MIN_JD_LENGTH`, `REQUEST_TIMEOUT_MS` | Client-side guards |
| 31–73     | `postJSON()`                    | `fetch` + 120s AbortController timeout + `detail`/HTTP error parsing |
| 75–84     | `sampleProfile`, `sampleJob`    | Demo seed data |
| 86–95     | `App` state                     | profile, jobDescription, analysis, chatMessages, chatSending, loading, error, **theme** |
| 97–106    | theme `useEffect` + `toggleTheme` | Writes `data-theme` on `<html>`, persists to localStorage |
| 108–124   | `profileFields`, `updateProfile`| Form config + updater |
| ~136      | `analyze`                       | JD length check → `postJSON("/analyze")` → set analysis; notes offline mode if `ai_generated === false` |
| ~161      | `askChat`                       | **Streams** `/api/chat/stream` (SSE reader) → appends tokens to a live assistant bubble |
| ~247      | `onUpload`                      | Multipart POST `/api/parse-resume` → merges parsed fields into profile |
| ~279      | `exportResume`                  | POST `/api/export` → blob download (PDF/DOCX) |
| ~306      | `copyText`                      | `navigator.clipboard` + transient "Copied" state |
| ~316      | `refineSection`                 | POST `/api/refine` → replace one section's content in `analysis` |
| ~346      | `resetDemo`                     | Restore demo, clear state |
| —         | new state                       | `uploading`, `exporting`, `copiedKey`, `refining`, `fileInputRef` |
| 204–230   | topbar JSX                      | Title + **theme toggle (Sun/Moon)** + reset + Customize button |
| 232–290   | workspace JSX                   | Profile form + JD editor |
| 292–331   | results-grid JSX                | Score, chips, sections, cover letter, interview questions (index-based keys) |
| 333–368   | chat-panel JSX                  | Chat window + "Thinking…" bubble + input disabled while sending |
| 370       | `createRoot(...).render`        | Mounts App |

## Styling — `frontend/src/styles.css`

| Section                 | Role |
|-------------------------|------|
| `:root`                 | Light-theme CSS variables (bg, panel, text, accent, shadows, chips, etc.) |
| `[data-theme="dark"]`   | Dark-theme overrides for the same variables |
| `body`                  | Layered radial + linear gradient backdrop, theme transition |
| `.panel`                | Card with hover-lift, top accent bar, entrance animation |
| `.primary-button` / `.icon-button` | Gradient/glow buttons; icon-button used for theme toggle |
| `.score`, `.topbar h1`  | Gradient (background-clip) text |
| `@keyframes`            | `fade-up`, `msg-in`, `pop-in` entrance effects |
| `@media (prefers-reduced-motion)` | Disables animations/transitions |
| `@media print`          | Hides chrome, forces clean light layout for resume export |

## API Contract (frontend ⇄ backend)

| Endpoint           | Request body                                              | Response |
|--------------------|----------------------------------------------------------|----------|
| `GET  /api/health` | —                                                        | `{status, ai_enabled, model}` |
| `POST /api/analyze`| `{profile, job_description}`                             | `AnalyzeResponse` (+ `ai_generated`) |
| `POST /api/chat`   | `{profile, job_description, instruction, analysis?}`     | `{answer, ai}` |

> Field-name note: the API uses **`job_description`** (snake_case). The frontend
> sends the correct key, and now also echoes the prior `analysis` to `/chat` so
> the server avoids a second LLM analysis pass.
