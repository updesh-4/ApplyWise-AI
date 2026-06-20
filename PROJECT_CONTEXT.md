# ApplyWise AI Project Context

## Project Idea

ApplyWise AI is a resume customization and job matching assistant for students, freshers, and early-career candidates.

The user enters their qualifications, skills, projects, education, experience, certifications, and achievements. Then they paste a job description. The app analyzes both and generates a customized resume version for that specific job.

The goal is to help candidates avoid sending the same generic resume everywhere. Instead, the app highlights the most relevant qualifications, rewrites resume sections, identifies missing skills, and prepares the user for the role.

## Problem Statement

Freshers often have useful skills and projects, but they struggle to present them according to each job description. Many resumes fail because they are too generic, miss ATS keywords, or do not clearly connect the candidate's profile to the job requirements.

ApplyWise AI solves this by comparing the candidate profile with the job description and generating a role-specific resume draft.

## Target Users

- College students
- Freshers applying for internships or jobs
- Early-career developers
- Job seekers who need customized resumes for multiple applications

## Core Workflow

1. User fills in or uploads their profile/resume.
2. User pastes a job description.
3. Backend extracts important skills, keywords, and role requirements.
4. App compares the job description with the candidate profile.
5. App generates:
   - Match score
   - Matched skills
   - Missing skills
   - Customized resume summary
   - ATS-friendly skills section
   - Rewritten project and experience bullets
   - Cover letter
   - Interview questions
6. User can chat with the assistant to refine resume sections.

## MVP Features

- Candidate profile form
- Job description input
- Skill matching
- Match score calculation
- Missing skill detection
- Customized resume section generation
- Cover letter generation
- Resume refinement chatbot
- Print/export resume option

## Future RAG Features

The current app is designed to become a RAG-based assistant.

Future RAG layer:

- Parse uploaded resume PDF/DOCX
- Convert resume and profile into structured candidate facts
- Chunk candidate profile, projects, achievements, and job description
- Store embeddings in a vector database
- Retrieve the most relevant candidate facts for each job description
- Generate resume content using retrieved evidence
- Prevent fake claims by only using facts from the user's profile
- Add citations showing which profile details were used

## Suggested Tech Stack

Frontend:

- React
- Vite
- CSS
- Lucide React icons

Backend:

- FastAPI
- Pydantic
- Uvicorn

Future AI/RAG:

- LangChain or LlamaIndex
- FAISS, ChromaDB, or Qdrant
- OpenAI, Gemini, or local LLM
- Sentence Transformers or OpenAI embeddings
- PyMuPDF or pdfplumber for resume parsing

## Backend Responsibilities

- Accept candidate profile data
- Accept job description text
- Extract job-related skills and keywords
- Compare candidate skills with job requirements
- Generate tailored resume sections
- Generate cover letter
- Generate interview questions
- Handle chat-style refinement requests

## Frontend Responsibilities

- Provide candidate profile form
- Provide job description editor
- Show match analysis
- Show customized resume preview
- Show matched and missing skills
- Provide chat interface for refining resume content
- Allow print/export of generated resume

## Important Rule

The app must not invent fake qualifications.

It should only rewrite, reorder, and highlight information already present in the candidate profile. If the job requires something the candidate does not have, the app should mark it as a missing skill instead of pretending the candidate knows it.

## Example User Prompt

"Here is my profile and this job description. Customize my resume for this role, make it ATS-friendly, and tell me what skills I am missing."

## Example Output

- Match score: 72%
- Matched skills: React, JavaScript, HTML, CSS, Git
- Missing skills: TypeScript, Redux
- Tailored resume summary
- Improved project bullets
- ATS skills section
- Cover letter
- Interview questions

## Project Pitch

ApplyWise AI is a RAG-ready resume customization assistant that helps freshers tailor their resumes for specific job descriptions. It analyzes the candidate's qualifications and the job requirements, then generates a customized resume draft, match score, skill gap analysis, cover letter, and interview preparation questions.

## Interview Explanation

"I built ApplyWise AI to solve a common problem faced by freshers: they often send the same resume to every job, even though each job description asks for different skills. My app takes a candidate profile and a job description, compares them, and generates a customized resume version. The current version uses rule-based matching, and the architecture is designed so I can add a RAG layer with resume parsing, embeddings, vector search, and LLM-based generation later."
