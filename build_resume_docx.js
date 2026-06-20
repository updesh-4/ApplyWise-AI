const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, AlignmentType, LevelFormat,
  ExternalHyperlink, BorderStyle, TabStopType,
} = require("docx");

const OUT = "C:\\Users\\gigabyte\\Downloads\\Resume_Updesh_Bajaj_MNC.docx";
const CONTENT_W = 10322; // A4 (11906) - 2*792 margins

// ---- helpers ----
const link = (text, url) =>
  new ExternalHyperlink({ children: [new TextRun({ text, style: "Hyperlink", size: 17 })], link: url });

const sep = () => new TextRun({ text: "  |  ", size: 17 });

function section(title) {
  return new Paragraph({
    spacing: { before: 64, after: 24 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: "000000", space: 1 } },
    children: [new TextRun({ text: title, bold: true, size: 21, color: "000000" })],
  });
}

// company (bold left) + date (right via tab)
function entryHeader(left, right) {
  return new Paragraph({
    tabStops: [{ type: TabStopType.RIGHT, position: CONTENT_W }],
    spacing: { before: 44, after: 0 },
    children: [
      new TextRun({ text: left, bold: true, size: 19 }),
      new TextRun({ text: "\t" + right, italics: true, size: 17 }),
    ],
  });
}

const role = (t) => new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: t, italics: true, size: 17 })] });
const tech = (t) => new Paragraph({ spacing: { after: 6 }, children: [new TextRun({ text: "Tech Stack: ", italics: true, size: 17 }), new TextRun({ text: t, italics: true, size: 17 })] });

function bullet(t) {
  return new Paragraph({
    numbering: { reference: "b", level: 0 },
    spacing: { after: 6 },
    children: [new TextRun({ text: t, size: 17 })],
  });
}

function skill(label, val) {
  return new Paragraph({
    spacing: { after: 5 },
    children: [
      new TextRun({ text: label + ": ", bold: true, size: 17 }),
      new TextRun({ text: val, size: 17 }),
    ],
  });
}

// project title with optional links
function projectTitle(name, links) {
  const kids = [new TextRun({ text: name, bold: true, size: 19 })];
  links.forEach(([label, url]) => { kids.push(new TextRun({ text: "  ", size: 17 })); kids.push(link(label, url)); });
  return new Paragraph({ spacing: { before: 42, after: 0 }, children: kids });
}

const GH = "https://github.com/updesh-4";

const children = [
  // Name
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 20 },
    children: [new TextRun({ text: "Updesh Bajaj", bold: true, size: 40 })] }),
  // Contact
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 20 },
    children: [
      new TextRun({ text: "+91-8810322572", size: 17 }), sep(),
      new TextRun({ text: "updeshbajaj24@gmail.com", size: 17 }), sep(),
      link("GitHub", "https://github.com/updesh-4"), sep(),
      link("LinkedIn", "https://linkedin.com/in/updesh-bajaj"), sep(),
      link("LeetCode", "https://leetcode.com/u/updeshbajaj4/"), sep(),
      link("Portfolio", "https://updesh-4.github.io/Portfolio"),
    ] }),

  // SUMMARY
  section("SUMMARY"),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 6 },
    children: [new TextRun({ size: 17, text:
      "Computer Science undergraduate (CGPA 9.2/10) and Software Engineer Intern with hands-on experience designing, building, and deploying full-stack web applications using React, Node.js, Express, and FastAPI. Strong foundation in data structures and algorithms (150+ problems solved) and RESTful API design. Seeking a software engineering role to build scalable, reliable, user-focused products." })] }),

  // SKILLS
  section("TECHNICAL SKILLS"),
  skill("Languages", "C++, JavaScript, TypeScript, SQL"),
  skill("Frontend & Mobile", "React.js, React Native, Next.js, Tailwind CSS, Bootstrap, Material UI, ShadcnUI, HTML, CSS"),
  skill("Backend", "Node.js, Express.js, FastAPI, RESTful APIs, WebSockets (Socket.IO)"),
  skill("AI / GenAI", "LLM Integration (DeepSeek, Google Gemini), Prompt Engineering, OpenAI-compatible APIs, RAG fundamentals"),
  skill("Databases", "MongoDB, MySQL, Realm DB"),
  skill("DevOps & Cloud", "Docker, CI/CD (GitHub Actions), AWS (EC2, S3)"),
  skill("CS Fundamentals", "Data Structures & Algorithms, DBMS, Operating Systems, Object-Oriented Programming"),
  skill("Testing & Tools", "Jest, Pytest, Git, GitHub, Postman, Agile, Cloudinary, Payment Integration"),

  // EXPERIENCE
  section("EXPERIENCE"),
  entryHeader("Statsmatics Consulting, Okhla, India", "Feb 2026 – Present"),
  role("Software Engineer Intern  |  Onsite"),
  bullet("Engineer full-stack features across React and Node.js for production web applications, collaborating with cross-functional teams through design, build, and deployment cycles."),
  bullet("Design and maintain RESTful APIs and responsive frontend interfaces, improving performance, code quality, and end-to-end user experience across products."),

  entryHeader("BPAAS Solutions Pvt Ltd, Gurgaon, India", "Nov 2025 – Jan 2026"),
  role("Software Engineer Intern  |  Onsite"),
  bullet("Developed and maintained full-stack web application features using React.js and Node.js, contributing to clean, scalable, and maintainable production code."),
  bullet("Built and consumed RESTful APIs and worked with relational and NoSQL databases to support reliable data flows across the application."),
  bullet("Collaborated with cross-functional teams in an Agile environment, participating in code reviews and debugging to deliver features on schedule."),

  entryHeader("Power Grid Corporation of India Limited, Gurgaon, India", "Aug 2025 – Sep 2025"),
  role("Full Stack Web Developer Intern"),
  tech("React.js, React Native, Node.js, Express.js, Socket.IO, MongoDB, Realm DB"),
  bullet("Built a real-time workspace scheduling and management application with instant messaging, secure authentication, and session management for internal teams."),
  bullet("Developed an interactive dashboard and slot-booking module in React.js, backed by RESTful APIs in Node.js and Express.js, streamlining manual scheduling workflows."),

  entryHeader("Acredge Landworks Pvt Ltd, Gurgaon, India", "Jun 2025 – Aug 2025"),
  role("Frontend Web Developer Intern"),
  tech("HTML, CSS, JavaScript, React.js, Bootstrap, ShadcnUI"),
  bullet("Developed responsive, interactive web pages using React.js and Tailwind CSS, improving cross-device usability."),
  bullet("Integrated REST APIs and automated coordination and record-keeping workflows, improving administrative efficiency."),

  // PROJECTS — ApplyWise AI first
  section("PROJECTS"),
  projectTitle("ApplyWise AI", [["GitHub", GH]]),
  tech("React.js, Vite, FastAPI, Python, Pydantic, DeepSeek LLM API"),
  bullet("Built a RAG-ready resume customization assistant that tailors a candidate profile to any job description, generating a match score, skill-gap analysis, ATS-optimized resume sections, a cover letter, and interview questions."),
  bullet("Integrated the DeepSeek LLM via an OpenAI-compatible API with a deterministic rule-based fallback and a fact-grounded chat panel for real-time resume refinement, ensuring no fabricated qualifications."),

  projectTitle("BiteGram", [["GitHub", GH]]),
  tech("React.js, Tailwind CSS, Node.js, Express.js, MongoDB, Socket.io, Cloudinary, Razorpay, Leaflet"),
  bullet("Built a real-time food-delivery platform connecting customers, restaurants, and delivery personnel with browsing, ordering, and live delivery tracking."),
  bullet("Implemented order/menu management, secure authentication, dual payments (COD & online), and cloud-based media handling."),

  projectTitle("MindMate", [["GitHub", GH]]),
  tech("Next.js, TypeScript, React, Tailwind CSS, Node.js, Express, MongoDB, Google Gemini AI"),
  bullet("Developed an AI-powered mental-health platform with secure authentication, therapy conversations, and mood tracking."),
  bullet("Built interactive mindfulness features (breathing exercises, zen garden, forest walks) that increased average session duration."),

  // EDUCATION
  section("EDUCATION"),
  entryHeader("Guru Tegh Bahadur 4th Centenary Engineering College, GGSIPU, India", "2022 – 2026"),
  role("B.Tech in Computer Science and Engineering  |  CGPA: 9.2/10"),
  entryHeader("DL DAV Model School, India (CBSE)", ""),
  role("Class XII: 90% (Computer Science 100/100)  |  Class X: 93.5% (Computer Science 99/100)"),

  // ACHIEVEMENTS
  section("ACHIEVEMENTS & EXTRACURRICULAR"),
  bullet("Consistently ranked in the top 10% of the university batch based on academic performance."),
  bullet("Solved 150+ Data Structures & Algorithms problems on LeetCode."),
  bullet("Member of the Empirical Society Creative Team — contributed to content creation and design for college-level fests and events."),
];

const doc = new Document({
  styles: { default: { document: { run: { font: "Calibri", size: 17, color: "000000" } } } },
  numbering: { config: [{ reference: "b", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 200 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 600, bottom: 600, left: 792, right: 792 } } },
    children,
  }],
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(OUT, buf); console.log("WROTE", OUT); });
