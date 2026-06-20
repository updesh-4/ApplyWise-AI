import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BriefcaseBusiness,
  Check,
  Copy,
  FileDown,
  FileText,
  FileType2,
  MessageSquareText,
  Moon,
  RefreshCw,
  RotateCcw,
  Sparkles,
  Sun,
  Upload,
} from "lucide-react";
import "./styles.css";

const THEME_KEY = "applywise-theme";

function getInitialTheme() {
  try {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    /* localStorage unavailable */
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

// Configurable via .env (VITE_API_URL); falls back to the local backend.
const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8010/api";

const MIN_JD_LENGTH = 20;
const REQUEST_TIMEOUT_MS = 120000;

// fetch with a timeout so the UI never hangs forever on a slow/stuck request.
async function postJSON(path, body) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
    if (!response.ok) {
      let detail = "";
      try {
        const err = await response.json();
        detail = Array.isArray(err?.detail)
          ? err.detail.map((d) => d.msg).join("; ")
          : err?.detail || "";
      } catch {
        /* non-JSON error body */
      }
      throw new Error(detail || `Request failed (HTTP ${response.status}).`);
    }
    return await response.json();
  } catch (e) {
    if (e.name === "AbortError") {
      throw new Error("The request timed out. The AI may be busy — please try again.");
    }
    if (e instanceof TypeError) {
      throw new Error("Cannot reach the backend. Make sure the API is running on the expected port.");
    }
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

const sampleProfile = {
  name: "Aarav Sharma",
  target_role: "Frontend Developer",
  education: "B.Tech Computer Science, 2026",
  skills: "React, JavaScript, HTML, CSS, SQL, Git, problem solving, communication",
  projects:
    "Built a student dashboard using React and REST APIs\nCreated a portfolio website with responsive UI and project filters\nDeveloped a library management mini project using SQL",
  experience:
    "Completed virtual internship focused on web development fundamentals\nLed final-year project planning and UI implementation",
  certifications: "JavaScript Basics, React Fundamentals, SQL for Beginners",
  achievements: "Won college web design contest; solved 150 coding problems",
};

const sampleJob =
  "Looking for a Frontend Developer Intern with strong React, JavaScript, HTML, CSS, Git, REST API knowledge and good communication skills. The candidate should build responsive interfaces, work with backend APIs, debug UI issues, and collaborate with the product team.";

function App() {
  const [profile, setProfile] = useState(sampleProfile);
  const [jobDescription, setJobDescription] = useState(sampleJob);
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [chatInput, setChatInput] = useState("Rewrite my project section for this job");
  const [chatMessages, setChatMessages] = useState([]);
  const [chatSending, setChatSending] = useState(false);
  const [error, setError] = useState("");
  const [theme, setTheme] = useState(getInitialTheme);
  const [uploading, setUploading] = useState(false);
  const [exporting, setExporting] = useState("");
  const [copiedKey, setCopiedKey] = useState(null);
  const [refining, setRefining] = useState("");
  const fileInputRef = useRef(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch {
      /* ignore */
    }
  }, [theme]);

  const toggleTheme = () => setTheme((t) => (t === "dark" ? "light" : "dark"));

  const profileFields = useMemo(
    () => [
      ["name", "Name"],
      ["target_role", "Target role"],
      ["education", "Education"],
      ["skills", "Skills"],
      ["projects", "Projects"],
      ["experience", "Experience"],
      ["certifications", "Certifications"],
      ["achievements", "Achievements"],
    ],
    []
  );

  const updateProfile = (field, value) => {
    setProfile((current) => ({ ...current, [field]: value }));
  };

  const analyze = async () => {
    setError("");
    if (jobDescription.trim().length < MIN_JD_LENGTH) {
      setError(`Please paste a longer job description (at least ${MIN_JD_LENGTH} characters).`);
      return;
    }
    setLoading(true);
    try {
      const data = await postJSON("/analyze", { profile, job_description: jobDescription });
      setAnalysis(data);
      setChatMessages([
        {
          role: "assistant",
          content:
            `Resume customized for ${data.role_title}. Match score: ${data.match_score}%.` +
            (data.ai_generated === false ? " (Offline mode: AI unavailable, using rule-based draft.)" : ""),
        },
      ]);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  };

  const askChat = async () => {
    if (chatSending) return;
    const text = chatInput.trim();
    if (!text) return;
    if (text.length < 3) {
      setChatMessages((messages) => [
        ...messages,
        { role: "assistant", content: "Please type a slightly longer request (at least 3 characters)." },
      ]);
      return;
    }
    if (jobDescription.trim().length < MIN_JD_LENGTH) {
      setChatMessages((messages) => [
        ...messages,
        { role: "assistant", content: `Add a job description first (at least ${MIN_JD_LENGTH} characters), then ask again.` },
      ]);
      return;
    }

    const userMessage = { role: "user", content: text };
    // Add the user message + an empty assistant bubble to fill as tokens stream in.
    setChatMessages((messages) => [...messages, userMessage, { role: "assistant", content: "" }]);
    setChatInput("");
    setChatSending(true);

    const appendToken = (token) =>
      setChatMessages((messages) => {
        const copy = [...messages];
        const last = copy[copy.length - 1];
        copy[copy.length - 1] = { ...last, content: last.content + token };
        return copy;
      });
    const setLast = (content) =>
      setChatMessages((messages) => {
        const copy = [...messages];
        copy[copy.length - 1] = { ...copy[copy.length - 1], content };
        return copy;
      });

    try {
      const res = await fetch(`${API_URL}/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          profile,
          job_description: jobDescription,
          instruction: userMessage.content,
          analysis, // reuse already-generated analysis so the server skips re-analysis
        }),
      });
      if (!res.ok || !res.body) throw new Error(`Chat failed (HTTP ${res.status}).`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let got = false;
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let idx;
        while ((idx = buffer.indexOf("\n\n")) >= 0) {
          const line = buffer.slice(0, idx).trim();
          buffer = buffer.slice(idx + 2);
          if (!line.startsWith("data:")) continue;
          const payload = line.slice(5).trim();
          if (payload === "[DONE]") continue;
          try {
            const { token } = JSON.parse(payload);
            if (token) {
              got = true;
              appendToken(token);
            }
          } catch {
            /* ignore malformed chunk */
          }
        }
      }
      if (!got) setLast("(No answer returned.)");
    } catch (requestError) {
      setLast(requestError.message || "Chat is unavailable right now.");
    } finally {
      setChatSending(false);
    }
  };

  const onUpload = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = ""; // allow re-selecting the same file later
    if (!file) return;
    setError("");
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_URL}/parse-resume`, { method: "POST", body: form });
      if (!res.ok) {
        let detail = "";
        try {
          const err = await res.json();
          detail = Array.isArray(err?.detail) ? err.detail.map((d) => d.msg).join("; ") : err?.detail;
        } catch {
          /* ignore */
        }
        throw new Error(detail || "Could not read that file.");
      }
      const data = await res.json();
      setProfile((current) => ({ ...current, ...data.profile }));
      if (data.ai === false) {
        setError("Resume text imported, but AI parsing was unavailable — please review the fields.");
      }
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setUploading(false);
    }
  };

  const exportResume = async (format) => {
    if (!analysis || exporting) return;
    setExporting(format);
    setError("");
    try {
      const res = await fetch(`${API_URL}/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile, analysis, format }),
      });
      if (!res.ok) throw new Error(`Export failed (HTTP ${res.status}).`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${(profile.name || "resume").replace(/\s+/g, "_")}_ApplyWise.${format}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setExporting("");
    }
  };

  const copyText = async (key, text) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey((k) => (k === key ? null : k)), 1500);
    } catch {
      setError("Clipboard copy was blocked by the browser.");
    }
  };

  const refineSection = async (title, content, instruction) => {
    const busyKey = `${title}:${instruction}`;
    if (refining) return;
    setRefining(busyKey);
    setError("");
    try {
      const data = await postJSON("/refine", {
        profile,
        job_description: jobDescription,
        section_title: title,
        current_content: content,
        instruction,
      });
      setAnalysis((prev) =>
        prev
          ? {
              ...prev,
              resume_sections: prev.resume_sections.map((s) =>
                s.title === title ? { ...s, content: data.content } : s
              ),
            }
          : prev
      );
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setRefining("");
    }
  };

  const resetDemo = () => {
    setProfile(sampleProfile);
    setJobDescription(sampleJob);
    setAnalysis(null);
    setChatMessages([]);
    setChatSending(false);
    setError("");
  };

  return (
    <main className="app-shell">
      <section className="topbar">
        <div>
          <p className="eyebrow">RAG-ready fresher project</p>
          <h1>ApplyWise AI</h1>
        </div>
        <div className="top-actions">
          <button
            className="icon-button"
            onClick={toggleTheme}
            aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            title={theme === "dark" ? "Light mode" : "Dark mode"}
          >
            {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <button className="icon-button" onClick={resetDemo} aria-label="Reset demo">
            <RotateCcw size={18} />
          </button>
          <button className="primary-button" onClick={analyze} disabled={loading}>
            <Sparkles size={18} />
            {loading ? "Customizing..." : "Customize Resume"}
          </button>
        </div>
      </section>

      {error && <div className="error-banner">{error}</div>}

      <section className="workspace">
        <div className="panel form-panel">
          <div className="panel-heading spread">
            <div className="heading-title">
              <FileText size={20} />
              <h2>Candidate Profile</h2>
            </div>
            <button
              className="mini-button"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              title="Import a PDF/DOCX resume and auto-fill these fields"
            >
              <Upload size={14} />
              {uploading ? "Parsing…" : "Upload resume"}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt"
              hidden
              onChange={onUpload}
            />
          </div>
          <div className="field-grid">
            {profileFields.map(([field, label]) => (
              <label className={["projects", "experience"].includes(field) ? "wide-field" : ""} key={field}>
                <span>{label}</span>
                {["projects", "experience", "achievements"].includes(field) ? (
                  <textarea value={profile[field]} onChange={(event) => updateProfile(field, event.target.value)} />
                ) : (
                  <input value={profile[field]} onChange={(event) => updateProfile(field, event.target.value)} />
                )}
              </label>
            ))}
          </div>
        </div>

        <div className="panel jd-panel">
          <div className="panel-heading">
            <BriefcaseBusiness size={20} />
            <h2>Job Description</h2>
          </div>
          <textarea
            className="jd-input"
            value={jobDescription}
            onChange={(event) => setJobDescription(event.target.value)}
          />
        </div>
      </section>

      <section className="results-grid">
        <div className="panel result-panel">
          <div className="panel-heading spread">
            <div>
              <p className="eyebrow">Customized output</p>
              <h2>{analysis?.role_title || "Resume Preview"}</h2>
            </div>
            {analysis && (
              <div className="export-actions">
                <button
                  className="mini-button"
                  onClick={() => exportResume("pdf")}
                  disabled={!!exporting}
                  title="Download as PDF"
                >
                  <FileDown size={14} />
                  {exporting === "pdf" ? "…" : "PDF"}
                </button>
                <button
                  className="mini-button"
                  onClick={() => exportResume("docx")}
                  disabled={!!exporting}
                  title="Download as Word document"
                >
                  <FileType2 size={14} />
                  {exporting === "docx" ? "…" : "DOCX"}
                </button>
              </div>
            )}
          </div>

          {!analysis ? (
            <div className="empty-state">Fill the profile, paste a JD, then generate a customized resume.</div>
          ) : (
            <div className="resume-preview">
              <div className="score-row">
                <div>
                  <span className="score">{analysis.match_score}%</span>
                  <span className="score-label">match</span>
                </div>
                <div className="chips">
                  {analysis.matched_skills.map((skill, i) => (
                    <span className="chip positive" key={`m-${i}-${skill}`}>{skill}</span>
                  ))}
                  {analysis.missing_skills.slice(0, 4).map((skill, i) => (
                    <span className="chip missing" key={`x-${i}-${skill}`}>{skill}</span>
                  ))}
                </div>
              </div>

              {analysis.resume_sections.map((section) => {
                const busy = refining.startsWith(`${section.title}:`);
                return (
                  <article className={`resume-section${busy ? " busy" : ""}`} key={section.title}>
                    <div className="section-head">
                      <h3>{section.title}</h3>
                      <div className="section-actions">
                        <button className="chip-button" onClick={() => copyText(section.title, section.content.join("\n"))}>
                          {copiedKey === section.title ? <Check size={12} /> : <Copy size={12} />}
                          {copiedKey === section.title ? "Copied" : "Copy"}
                        </button>
                        <button className="chip-button" disabled={busy} onClick={() => refineSection(section.title, section.content, "regenerate")}>
                          <RefreshCw size={12} /> Regenerate
                        </button>
                        <button className="chip-button" disabled={busy} onClick={() => refineSection(section.title, section.content, "shorter")}>
                          Shorter
                        </button>
                        <button className="chip-button" disabled={busy} onClick={() => refineSection(section.title, section.content, "formal")}>
                          Formal
                        </button>
                      </div>
                    </div>
                    <ul>
                      {section.content.map((item, i) => (
                        <li key={`${section.title}-${i}`}>{item}</li>
                      ))}
                    </ul>
                  </article>
                );
              })}

              <article className="resume-section">
                <div className="section-head">
                  <h3>Cover Letter</h3>
                  <div className="section-actions">
                    <button className="chip-button" onClick={() => copyText("cover", analysis.cover_letter)}>
                      {copiedKey === "cover" ? <Check size={12} /> : <Copy size={12} />}
                      {copiedKey === "cover" ? "Copied" : "Copy"}
                    </button>
                  </div>
                </div>
                <p className="letter">{analysis.cover_letter}</p>
              </article>

              {analysis.interview_questions?.length > 0 && (
                <article className="resume-section">
                  <div className="section-head">
                    <h3>Interview Questions</h3>
                    <div className="section-actions">
                      <button className="chip-button" onClick={() => copyText("interview", analysis.interview_questions.join("\n"))}>
                        {copiedKey === "interview" ? <Check size={12} /> : <Copy size={12} />}
                        {copiedKey === "interview" ? "Copied" : "Copy"}
                      </button>
                    </div>
                  </div>
                  <ul>
                    {analysis.interview_questions.map((question, i) => (
                      <li key={`q-${i}`}>{question}</li>
                    ))}
                  </ul>
                </article>
              )}
            </div>
          )}
        </div>

        <div className="panel chat-panel">
          <div className="panel-heading">
            <MessageSquareText size={20} />
            <h2>Resume Chat</h2>
          </div>
          <div className="chat-window">
            {chatMessages.length === 0 ? (
              <div className="empty-state small">Ask for ATS skills, project bullets, summary, cover letter, or interview prep.</div>
            ) : (
              chatMessages.map((message, index) => {
                const pending = message.role === "assistant" && !message.content;
                return (
                  <div className={`message ${message.role}${pending ? " pending" : ""}`} key={`${message.role}-${index}`}>
                    {message.content || "Thinking…"}
                  </div>
                );
              })
            )}
          </div>
          <div className="chat-input">
            <input
              value={chatInput}
              onChange={(event) => setChatInput(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") askChat();
              }}
              placeholder="Ask to rewrite a resume section..."
              disabled={chatSending}
            />
            <button className="primary-button compact" onClick={askChat} disabled={chatSending}>
              <Sparkles size={16} />
              {chatSending ? "..." : "Ask"}
            </button>
          </div>
        </div>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
