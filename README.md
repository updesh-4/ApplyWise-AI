# ApplyWise AI

A FastAPI + React MVP for a RAG-ready resume customization assistant.

## What It Does

- Stores a candidate profile in the UI
- Accepts a job description
- Finds matching and missing skills
- Generates tailored resume sections
- Generates a cover letter and interview questions
- Provides a chat panel for resume refinement prompts

## Run Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8010
```

If `python` is not available on PATH, use the bundled Python executable shown by Codex.

## Run Frontend

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://127.0.0.1:5173`.

The React app calls the backend at `http://127.0.0.1:8010/api`.

## Future Upgrade

Replace the rule-based matcher in `backend/main.py` with a real RAG pipeline:

- Parse uploaded resumes
- Chunk profile and job description text
- Store embeddings in FAISS/Chroma/Qdrant
- Retrieve relevant candidate facts
- Generate answer with citations and anti-hallucination checks
