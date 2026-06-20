from __future__ import annotations

import io
import json
import os
import re
from collections import Counter
from typing import Iterable

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

import exporters

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip()
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash").strip()
# Thinking depth for v4 models ("low" | "medium" | "high"); blank disables it.
DEEPSEEK_REASONING_EFFORT = os.getenv("DEEPSEEK_REASONING_EFFORT", "").strip()

# The LLM client is optional. If no key is configured (or the SDK is missing),
# the app falls back to the deterministic rule-based engine below, so it never
# breaks — it just stops being "AI-powered".
DEEPSEEK_TIMEOUT = float(os.getenv("DEEPSEEK_TIMEOUT", "120"))

_llm_client = None
if DEEPSEEK_API_KEY:
    try:
        from openai import OpenAI

        _llm_client = OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL,
            timeout=DEEPSEEK_TIMEOUT,
            max_retries=1,
        )
    except Exception:  # pragma: no cover - defensive
        _llm_client = None


def llm_available() -> bool:
    return _llm_client is not None


def call_llm(
    system: str,
    user: str,
    *,
    temperature: float = 0.5,
    max_tokens: int = 1200,
    as_json: bool = False,
) -> str | None:
    """Call DeepSeek (OpenAI-compatible). Returns text, or None on any failure."""
    if _llm_client is None:
        return None
    kwargs: dict = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": max_tokens,
    }
    if as_json:
        kwargs["response_format"] = {"type": "json_object"}
    if DEEPSEEK_REASONING_EFFORT:
        # Reasoning ("thinking") models ignore/deny sampling temperature, so omit it.
        kwargs["reasoning_effort"] = DEEPSEEK_REASONING_EFFORT
    else:
        kwargs["temperature"] = temperature
    try:
        response = _llm_client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        # finish_reason == "length" means the output was truncated mid-generation.
        if getattr(choice, "finish_reason", None) == "length":
            return None
        return (choice.message.content or "").strip()
    except Exception:
        return None


def stream_llm(system: str, user: str, *, max_tokens: int = 1500):
    """Yield answer tokens from DeepSeek as they arrive. Yields nothing if the
    client is unavailable or the stream errors (caller handles the fallback)."""
    if _llm_client is None:
        return
    kwargs: dict = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": max_tokens,
        "stream": True,
    }
    if DEEPSEEK_REASONING_EFFORT:
        kwargs["reasoning_effort"] = DEEPSEEK_REASONING_EFFORT
    else:
        kwargs["temperature"] = 0.6
    try:
        for chunk in _llm_client.chat.completions.create(**kwargs):
            if not chunk.choices:
                continue
            token = chunk.choices[0].delta.content or ""
            if token:
                yield token
    except Exception:
        return


app = FastAPI(title="ApplyWise AI API", version="0.3.0")

# Allow any localhost/127.0.0.1 port by default so the app keeps working even if
# Vite falls back from 5173 to 5174 etc. Override with CORS_ORIGINS (comma list).
_env_origins = os.getenv("CORS_ORIGINS", "").strip()
if _env_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in _env_origins.split(",") if o.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


SKILL_KEYWORDS = {
    "python",
    "java",
    "javascript",
    "typescript",
    "react",
    "next.js",
    "node.js",
    "express",
    "fastapi",
    "django",
    "flask",
    "html",
    "css",
    "tailwind",
    "sql",
    "mysql",
    "postgresql",
    "mongodb",
    "firebase",
    "aws",
    "azure",
    "gcp",
    "docker",
    "kubernetes",
    "git",
    "github",
    "rest api",
    "graphql",
    "machine learning",
    "deep learning",
    "nlp",
    "rag",
    "langchain",
    "llm",
    "data analysis",
    "power bi",
    "tableau",
    "excel",
    "pandas",
    "numpy",
    "scikit-learn",
    "tensorflow",
    "pytorch",
    "communication",
    "problem solving",
    "leadership",
    "agile",
    "testing",
}

STOPWORDS = {
    "and",
    "are",
    "for",
    "from",
    "have",
    "into",
    "that",
    "the",
    "this",
    "with",
    "will",
    "you",
    "your",
    "our",
    "job",
    "role",
    "team",
    "work",
    "using",
    "years",
    "good",
    "strong",
    "must",
    "should",
    "build",
    "create",
    "develop",
    "developer",
    "engineer",
    "experience",
    "knowledge",
}


class CandidateProfile(BaseModel):
    name: str = ""
    target_role: str = ""
    education: str = ""
    skills: str = ""
    projects: str = ""
    experience: str = ""
    certifications: str = ""
    achievements: str = ""


class AnalyzeRequest(BaseModel):
    profile: CandidateProfile
    job_description: str = Field(min_length=20)


class ResumeSection(BaseModel):
    title: str
    content: list[str]


class AnalyzeResponse(BaseModel):
    role_title: str
    match_score: int
    matched_skills: list[str]
    missing_skills: list[str]
    jd_keywords: list[str]
    resume_sections: list[ResumeSection]
    cover_letter: str
    interview_questions: list[str]
    # True when the resume content came from the LLM; False = rule-based fallback.
    ai_generated: bool = False


class ChatRequest(AnalyzeRequest):
    instruction: str = Field(min_length=3)
    # Optional: the analysis the client already generated, so chat doesn't have to
    # re-run the (expensive) LLM analysis on every message.
    analysis: AnalyzeResponse | None = None


class RefineRequest(BaseModel):
    profile: CandidateProfile
    job_description: str = Field(min_length=20)
    section_title: str
    current_content: list[str]
    # "regenerate" | "shorter" | "formal" | "impactful" | free text
    instruction: str = "regenerate"


class ExportRequest(BaseModel):
    profile: CandidateProfile
    analysis: AnalyzeResponse
    format: str = "pdf"  # "pdf" | "docx"


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def split_lines(value: str) -> list[str]:
    return [line.strip(" -\t") for line in value.splitlines() if line.strip(" -\t")]


def words(value: str) -> list[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z+#.\-]{1,}", value.lower())


def extract_skills(*texts: str) -> list[str]:
    haystack = normalize_text(" ".join(texts))
    found = []
    for skill in SKILL_KEYWORDS:
        pattern = r"(?<![a-z0-9+#.])" + re.escape(skill) + r"(?![a-z0-9+#.])"
        if re.search(pattern, haystack):
            found.append(skill)
    return sorted(found)


def extract_keywords(text: str, limit: int = 12) -> list[str]:
    tokens = [token for token in words(text) if len(token) > 2 and token not in STOPWORDS]
    counts = Counter(tokens)
    return [word for word, _ in counts.most_common(limit)]


def infer_role(job_description: str, fallback: str) -> str:
    patterns = [
        r"(?:hiring|looking for|seeking)\s+(?:an?\s+)?([a-zA-Z ]{3,40}?(?:developer|engineer|analyst|intern|designer|manager))",
        r"role\s*[:\-]\s*([a-zA-Z ]{3,40})",
        r"position\s*[:\-]\s*([a-zA-Z ]{3,40})",
    ]
    for pattern in patterns:
        match = re.search(pattern, job_description, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip().title()
    return fallback.strip() or "Target Role"


def unique_keep_order(items: Iterable[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def relevant_bullets(raw_text: str, matched_skills: list[str], keywords: list[str], limit: int = 4) -> list[str]:
    lines = split_lines(raw_text)
    if not lines:
        return []

    priority_terms = [*matched_skills, *keywords[:6]]

    def score(line: str) -> int:
        lowered = line.lower()
        return sum(1 for term in priority_terms if term.lower() in lowered)

    ranked = sorted(lines, key=score, reverse=True)
    return unique_keep_order(ranked)[:limit]


def stronger_bullet(line: str, role: str, matched_skills: list[str]) -> str:
    clean = line.rstrip(".")
    skills = ", ".join(matched_skills[:3])
    if skills:
        return f"{clean}, highlighting {skills} for {role} responsibilities."
    return f"{clean}, aligned with {role} responsibilities."


def build_sections(profile: CandidateProfile, role: str, matched_skills: list[str], missing_skills: list[str], keywords: list[str]) -> list[ResumeSection]:
    profile_skills = extract_skills(profile.skills, profile.projects, profile.experience)
    selected_skills = unique_keep_order([*matched_skills, *profile_skills])[:10]

    summary_bits = [
        f"{profile.name or 'Candidate'} is a {profile.target_role or role} profile tailored for {role}.",
        f"Relevant strengths include {', '.join(selected_skills[:5])}." if selected_skills else "Relevant strengths are mapped from the candidate profile.",
        f"Resume is optimized around JD keywords such as {', '.join(keywords[:5])}.",
    ]

    project_lines = relevant_bullets(profile.projects, matched_skills, keywords)
    experience_lines = relevant_bullets(profile.experience, matched_skills, keywords)

    tailored_projects = [
        stronger_bullet(line, role, matched_skills) for line in project_lines
    ] or [
        f"Add 2-3 project bullets that clearly show impact, tools used, and relevance to {role}."
    ]

    tailored_experience = [
        stronger_bullet(line, role, matched_skills) for line in experience_lines
    ] or [
        f"Show internship, freelance, academic, or volunteer work that proves readiness for {role}."
    ]

    gap_lines = (
        [f"Learn or strengthen {skill} because it appears in the job description." for skill in missing_skills[:5]]
        or ["No major keyword gaps found from the current job description."]
    )

    return [
        ResumeSection(title="Tailored Summary", content=summary_bits),
        ResumeSection(title="ATS Skills", content=selected_skills or ["Add concrete tools, languages, frameworks, and databases."]),
        ResumeSection(title="Customized Projects", content=tailored_projects),
        ResumeSection(title="Customized Experience", content=tailored_experience),
        ResumeSection(title="Skill Gaps", content=gap_lines),
    ]


def build_cover_letter(profile: CandidateProfile, role: str, matched_skills: list[str], keywords: list[str]) -> str:
    name = profile.name or "Candidate"
    skills = ", ".join(matched_skills[:4]) or "the required technical skills"
    focus = ", ".join(keywords[:4]) or "the role requirements"
    return (
        f"Dear Hiring Team,\n\n"
        f"I am excited to apply for the {role} position. My background in {skills} "
        f"matches your focus on {focus}. Through my projects and learning experience, "
        f"I have built a practical foundation for solving real problems, collaborating clearly, "
        f"and learning quickly in a professional environment.\n\n"
        f"I would welcome the opportunity to discuss how my profile can contribute to your team.\n\n"
        f"Sincerely,\n{name}"
    )


def build_interview_questions(role: str, matched_skills: list[str], missing_skills: list[str]) -> list[str]:
    skill_questions = [f"How have you used {skill} in a project?" for skill in matched_skills[:3]]
    gap_questions = [f"If asked about {skill}, how would you explain your current learning plan?" for skill in missing_skills[:2]]
    return [
        f"Tell me about yourself for a {role} role.",
        "Which project best proves you are ready for this job?",
        *skill_questions,
        *gap_questions,
        "Why should we hire you over another fresher?",
    ][:7]


RESUME_SYSTEM_PROMPT = (
    "You are an expert resume writer and career coach for students and early-career "
    "candidates. You tailor a candidate's existing profile to a specific job description.\n"
    "STRICT RULES:\n"
    "1. Use ONLY facts present in the candidate profile. Never invent skills, jobs, "
    "tools, degrees, dates, employers, or achievements.\n"
    "2. If the job needs something the candidate does not have, list it under skill_gaps "
    "- never pretend the candidate has it.\n"
    "3. Rewrite, reorder, and emphasize real profile facts to match the job.\n"
    "4. Keep it ATS-friendly and concise. Reply with STRICT JSON only."
)


def llm_generate_resume(
    profile: CandidateProfile,
    role: str,
    matched_skills: list[str],
    missing_skills: list[str],
    keywords: list[str],
) -> dict | None:
    """Generate resume content with the LLM. Returns a dict or None on failure."""
    payload = {
        "target_role": role,
        "candidate_profile": profile.model_dump(),
        "matched_skills": matched_skills,
        "missing_skills_from_job": missing_skills,
        "job_keywords": keywords,
    }
    user_prompt = (
        "Tailor this candidate for the target role. Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "tailored_summary": [string, ...],        // 2-3 punchy sentences\n'
        '  "ats_skills": [string, ...],              // skills FROM the profile, ordered by relevance\n'
        '  "customized_projects": [string, ...],     // rewritten project bullets, impact-first\n'
        '  "customized_experience": [string, ...],   // rewritten experience bullets\n'
        '  "skill_gaps": [string, ...],              // honest gaps vs the job, with a learning tip\n'
        '  "cover_letter": string,                   // 3 short paragraphs, addressed to "Hiring Team"\n'
        '  "interview_questions": [string, ...],     // 6-7 likely questions for this candidate+role\n'
        '  "matched_skills": [string, ...],          // skills the JOB asks for that the candidate HAS\n'
        '  "missing_skills": [string, ...],          // skills the JOB asks for that the candidate LACKS\n'
        '  "match_score": integer                    // 0-100 overall fit of candidate to this job\n'
        "}\n\n"
        "For matched_skills/missing_skills, consider ALL technologies and skills in the job "
        "description (not a fixed list), and judge presence from the full candidate profile.\n"
        "Candidate and job data (JSON):\n" + json.dumps(payload, ensure_ascii=False)
    )
    raw = call_llm(RESUME_SYSTEM_PROMPT, user_prompt, temperature=0.5, max_tokens=5000, as_json=True)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None


def _as_list(value, fallback: list[str]) -> list[str]:
    if isinstance(value, list):
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        if cleaned:
            return cleaned
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return fallback


def _clean_skill_list(value, fallback: list[str]) -> list[str]:
    if isinstance(value, list):
        cleaned = unique_keep_order([str(item).strip() for item in value if str(item).strip()])
        if cleaned:
            return cleaned[:12]
    return fallback


def analyze_profile(request: AnalyzeRequest, *, use_llm: bool = True) -> AnalyzeResponse:
    """Build the analysis. When use_llm is False, only the fast rule-based engine
    runs (no network call) — used as cheap grounding/fallback for chat."""
    profile = request.profile
    jd = request.job_description
    role = infer_role(jd, profile.target_role)

    profile_text = " ".join(profile.model_dump().values())
    profile_skills = extract_skills(profile_text)
    jd_skills = extract_skills(jd)
    matched_skills = [skill for skill in jd_skills if skill in profile_skills]
    missing_skills = [skill for skill in jd_skills if skill not in profile_skills]
    jd_keywords = extract_keywords(jd)

    if jd_skills:
        match_score = round((len(matched_skills) / len(jd_skills)) * 100)
    else:
        overlap = set(words(profile_text)) & set(words(jd))
        match_score = min(85, 35 + len(overlap) * 3)

    # Deterministic results used as both grounding and fallback.
    fallback_sections = build_sections(profile, role, matched_skills, missing_skills, jd_keywords)
    fallback_cover = build_cover_letter(profile, role, matched_skills, jd_keywords)
    fallback_questions = build_interview_questions(role, matched_skills, missing_skills)

    generated = llm_generate_resume(profile, role, matched_skills, missing_skills, jd_keywords) if use_llm else None

    if generated:
        section_by_title = {section.title: section.content for section in fallback_sections}
        resume_sections = [
            ResumeSection(title="Tailored Summary", content=_as_list(generated.get("tailored_summary"), section_by_title["Tailored Summary"])),
            ResumeSection(title="ATS Skills", content=_as_list(generated.get("ats_skills"), section_by_title["ATS Skills"])),
            ResumeSection(title="Customized Projects", content=_as_list(generated.get("customized_projects"), section_by_title["Customized Projects"])),
            ResumeSection(title="Customized Experience", content=_as_list(generated.get("customized_experience"), section_by_title["Customized Experience"])),
            ResumeSection(title="Skill Gaps", content=_as_list(generated.get("skill_gaps"), section_by_title["Skill Gaps"])),
        ]
        cover_letter = generated.get("cover_letter") if isinstance(generated.get("cover_letter"), str) and generated.get("cover_letter").strip() else fallback_cover
        interview_questions = _as_list(generated.get("interview_questions"), fallback_questions)
        # Prefer the LLM's skill/score judgement (not limited to a fixed keyword list).
        matched_skills = _clean_skill_list(generated.get("matched_skills"), matched_skills)
        missing_skills = _clean_skill_list(generated.get("missing_skills"), missing_skills)
        gen_score = generated.get("match_score")
        if isinstance(gen_score, (int, float)) and 0 <= gen_score <= 100:
            match_score = int(round(gen_score))
        ai_generated = True
    else:
        resume_sections = fallback_sections
        cover_letter = fallback_cover
        interview_questions = fallback_questions
        ai_generated = False

    return AnalyzeResponse(
        role_title=role,
        match_score=match_score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        jd_keywords=jd_keywords,
        resume_sections=resume_sections,
        cover_letter=cover_letter,
        interview_questions=interview_questions,
        ai_generated=ai_generated,
    )


CHAT_SYSTEM_PROMPT = (
    "You are ApplyWise AI, a resume coach for early-career candidates. You help the "
    "user refine resume sections, skills, cover letters, and interview prep for a "
    "specific job.\n"
    "STRICT RULES:\n"
    "1. Use ONLY facts present in the candidate profile. Never invent skills, jobs, "
    "tools, degrees, or achievements.\n"
    "2. If the job needs something the candidate lacks, say so honestly as a gap.\n"
    "3. Be concise and practical. Plain text only (no markdown headers)."
)


def rule_based_chat_answer(analysis: AnalyzeResponse, instruction: str) -> str:
    sections = {section.title: section.content for section in analysis.resume_sections}
    if "summary" in instruction and sections.get("Tailored Summary"):
        return "\n".join(sections["Tailored Summary"])
    if "project" in instruction and sections.get("Customized Projects"):
        return "\n".join(f"- {line}" for line in sections["Customized Projects"])
    if ("skill" in instruction or "ats" in instruction) and sections.get("ATS Skills"):
        return "Prioritize these ATS skills: " + ", ".join(sections["ATS Skills"])
    if "cover" in instruction:
        return analysis.cover_letter
    if "interview" in instruction:
        return "\n".join(f"- {question}" for question in analysis.interview_questions)
    return (
        f"For {analysis.role_title}, your strongest matches are "
        f"{', '.join(analysis.matched_skills) or 'not clear yet'}. "
        f"Improve the resume by emphasizing JD keywords: {', '.join(analysis.jd_keywords[:6])}."
    )


@app.get("/api/health")
def health() -> dict[str, object]:
    return {"status": "ok", "ai_enabled": llm_available(), "model": DEEPSEEK_MODEL if llm_available() else None}


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    return analyze_profile(request)


def _build_chat_prompt(analysis: AnalyzeResponse, request: ChatRequest) -> str:
    context = {
        "target_role": analysis.role_title,
        "match_score": analysis.match_score,
        "matched_skills": analysis.matched_skills,
        "missing_skills": analysis.missing_skills,
        "candidate_profile": request.profile.model_dump(),
        "job_description": request.job_description,
        "current_resume_sections": {s.title: s.content for s in analysis.resume_sections},
    }
    return (
        "User request: " + request.instruction + "\n\n"
        "Use this context (JSON) to answer:\n" + json.dumps(context, ensure_ascii=False)
    )


@app.post("/api/chat")
def chat(request: ChatRequest) -> dict[str, object]:
    # Reuse the analysis the client already generated. Only if it wasn't sent do
    # we compute a cheap rule-based grounding (no extra LLM analysis call).
    analysis = request.analysis or analyze_profile(request, use_llm=False)
    answer = call_llm(CHAT_SYSTEM_PROMPT, _build_chat_prompt(analysis, request), temperature=0.6, max_tokens=3000)
    used_ai = bool(answer)
    if not answer:
        answer = rule_based_chat_answer(analysis, request.instruction.lower())
    return {"answer": answer, "ai": used_ai}


@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest) -> StreamingResponse:
    """Stream the chat answer token-by-token as Server-Sent Events."""
    analysis = request.analysis or analyze_profile(request, use_llm=False)
    prompt = _build_chat_prompt(analysis, request)

    def event_gen():
        produced = False
        try:
            for token in stream_llm(CHAT_SYSTEM_PROMPT, prompt, max_tokens=3000):
                produced = True
                yield f"data: {json.dumps({'token': token})}\n\n"
        except Exception:
            produced = produced  # fall through to fallback below
        if not produced:
            # LLM unavailable/failed -> send the rule-based answer as one chunk.
            fallback = rule_based_chat_answer(analysis, request.instruction.lower())
            yield f"data: {json.dumps({'token': fallback})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


REFINE_INSTRUCTIONS = {
    "regenerate": "Rewrite these bullets with fresh wording and stronger phrasing.",
    "shorter": "Make each bullet noticeably shorter and tighter (one line each).",
    "formal": "Rewrite in a more formal, professional tone.",
    "impactful": "Make the bullets more impact-driven with strong action verbs and outcomes.",
}


@app.post("/api/refine")
def refine(request: RefineRequest) -> dict[str, object]:
    """Regenerate / re-tone a single resume section. Returns new content list."""
    directive = REFINE_INSTRUCTIONS.get(request.instruction.lower().strip(), request.instruction)
    payload = {
        "section_title": request.section_title,
        "current_content": request.current_content,
        "job_description": request.job_description,
        "candidate_profile": request.profile.model_dump(),
    }
    system = (
        "You rewrite a single resume section for a specific job. Use ONLY facts in the "
        "candidate profile — never invent skills, jobs, or achievements. "
        'Reply with STRICT JSON: {"content": [string, ...]}.'
    )
    user = (
        f"Task: {directive}\n"
        "Keep it tailored to the job and ATS-friendly. Return the same kind of items "
        "(bullets / skills / paragraphs) as the section currently has.\n\n"
        "Section data (JSON):\n" + json.dumps(payload, ensure_ascii=False)
    )
    raw = call_llm(system, user, temperature=0.6, max_tokens=2000, as_json=True)
    if raw:
        try:
            data = json.loads(raw)
            content = _as_list(data.get("content"), request.current_content)
            return {"content": content, "ai": True}
        except (json.JSONDecodeError, TypeError):
            pass
    return {"content": request.current_content, "ai": False}


@app.post("/api/export")
def export_resume(request: ExportRequest):
    """Generate a downloadable PDF or DOCX from the tailored analysis."""
    profile = request.profile.model_dump()
    analysis = request.analysis.model_dump()
    name = (profile.get("name") or "resume").strip().replace(" ", "_") or "resume"
    fmt = request.format.lower().strip()

    if fmt == "docx":
        data = exporters.build_resume_docx(profile, analysis)
        media = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = f"{name}_ApplyWise.docx"
    elif fmt == "pdf":
        data = exporters.build_resume_pdf(profile, analysis)
        media = "application/pdf"
        filename = f"{name}_ApplyWise.pdf"
    else:
        raise HTTPException(status_code=400, detail="format must be 'pdf' or 'docx'.")

    return StreamingResponse(
        iter([data]),
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


PARSE_SYSTEM_PROMPT = (
    "You extract structured resume data from raw resume text. Map the text into the "
    "given fields. Copy facts faithfully — do not invent anything. If a field is "
    "absent, return an empty string. Reply with STRICT JSON only."
)


def _extract_resume_text(filename: str, data: bytes) -> str:
    lower = (filename or "").lower()
    if lower.endswith(".pdf"):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if lower.endswith(".docx"):
        from docx import Document

        document = Document(io.BytesIO(data))
        return "\n".join(p.text for p in document.paragraphs)
    if lower.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    raise HTTPException(status_code=400, detail="Upload a .pdf, .docx, or .txt file.")


@app.post("/api/parse-resume")
async def parse_resume(file: UploadFile = File(...)) -> dict[str, object]:
    """Parse an uploaded resume into the candidate profile fields."""
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    text = _extract_resume_text(file.filename or "", data).strip()
    if not text:
        raise HTTPException(status_code=422, detail="Could not extract text from this file.")

    fields = list(CandidateProfile.model_fields.keys())
    user = (
        "Extract this resume into JSON with EXACTLY these string keys: "
        f"{fields}.\n"
        "For skills, return a comma-separated string. For projects/experience, keep "
        "one item per line.\n\nResume text:\n" + text[:12000]
    )
    raw = call_llm(PARSE_SYSTEM_PROMPT, user, temperature=0.2, max_tokens=2500, as_json=True)
    if raw:
        try:
            parsed = json.loads(raw)
            profile = {k: str(parsed.get(k, "") or "").strip() for k in fields}
            return {"profile": profile, "ai": True}
        except (json.JSONDecodeError, TypeError):
            pass

    # Fallback: no LLM — dump the raw text into the experience field so nothing is lost.
    profile = {k: "" for k in fields}
    profile["experience"] = text[:4000]
    return {"profile": profile, "ai": False}
