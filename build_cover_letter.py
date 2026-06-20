# -*- coding: utf-8 -*-
"""Generate Updesh Bajaj's cover letter (DOCX) matching the resume style."""
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r"C:\Users\gigabyte\Downloads\CoverLetter_Updesh_Bajaj.docx"

doc = Document()
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal.paragraph_format.space_after = Pt(0)

# tighten page margins a touch
for s in doc.sections:
    s.top_margin = s.bottom_margin = Pt(54)
    s.left_margin = s.right_margin = Pt(54)


def spacer(pts=8):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(pts)
    return p


# ---- Header (matches resume) ----
h = doc.add_paragraph()
r = h.add_run("Updesh Bajaj")
r.bold = True
r.font.size = Pt(20)
h.paragraph_format.space_after = Pt(2)

c = doc.add_paragraph()
cr = c.add_run("+91-8810322572  |  updeshbajaj24@gmail.com  |  linkedin.com/in/updesh-bajaj  |  updesh-4.github.io/Portfolio")
cr.font.size = Pt(9.5)
cr.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
c.paragraph_format.space_after = Pt(6)

# bottom rule under header
pPr = c._p.get_or_add_pPr()
pbdr = OxmlElement("w:pBdr")
bottom = OxmlElement("w:bottom")
bottom.set(qn("w:val"), "single")
bottom.set(qn("w:sz"), "6")
bottom.set(qn("w:space"), "2")
bottom.set(qn("w:color"), "000000")
pbdr.append(bottom)
pPr.append(pbdr)

spacer(10)

# ---- Date ----
d = doc.add_paragraph("June 18, 2026")
d.paragraph_format.space_after = Pt(10)

# ---- Recipient ----
for line in ["Hiring Team — Technology", "[Company Name]", "Ahmedabad, Gujarat, India"]:
    p = doc.add_paragraph(line)
    p.paragraph_format.space_after = Pt(0)
spacer(10)

# ---- Subject + Salutation ----
sub = doc.add_paragraph()
sr = sub.add_run("Re: Application for Graduate Engineer Trainee – Technology")
sr.bold = True
sub.paragraph_format.space_after = Pt(8)
doc.add_paragraph("Dear Hiring Manager,").paragraph_format.space_after = Pt(8)

body = [
    "I am writing to apply for the Graduate Engineer Trainee – Technology position in Ahmedabad. "
    "As a final-year Computer Science undergraduate (CGPA 9.2/10) at GGSIPU and a current Software "
    "Engineer Intern, I have spent the past year designing and maintaining backend APIs and business "
    "logic for production web applications — exactly the kind of work this role centers on — and I am "
    "excited by the opportunity to grow as an API engineer on your team.",

    "Across internships at Statsmatics Consulting, BPAAS Solutions, Power Grid Corporation of India, and "
    "Acredge Landworks, I have designed, developed, and maintained RESTful APIs using Node.js and Express, "
    "implemented core business logic, and integrated API layers with frontend and mobile-style clients. "
    "I have worked with both SQL (MySQL) and NoSQL (MongoDB) databases to support reliable data flows, "
    "and I bring a solid grounding in OOP fundamentals, DBMS, and operating systems. I have also built "
    "real-time API layers with WebSockets and focused on performance and clean, maintainable code.",

    "Beyond building features, I have contributed in Agile teams through code reviews and debugging, written "
    "unit and module tests (Jest, Pytest), and maintained clear documentation — practices that align directly "
    "with this role's emphasis on design/code reviews, testing, and documentation. I am comfortable picking up "
    "new frameworks quickly; while my backend experience is strongest in Node.js, I am eager to ramp up on "
    "C#/.NET, GraphQL, and the Dotrez API ecosystem, and I learn fast under real project demands.",

    "I also keep close to digital and AI advancements: I recently built ApplyWise AI, a resume-customization "
    "assistant that integrates a large language model through an OpenAI-compatible API with a fact-grounded, "
    "reliable fallback. This reflects the kind of forward-looking, problem-solving mindset I would bring to "
    "improving and scaling your API platform.",

    "I would be glad to contribute to your technology team in Ahmedabad and to discuss how my API development "
    "experience can add value. Thank you for your time and consideration; I look forward to hearing from you.",
]
for para in body:
    p = doc.add_paragraph(para)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(8)

# ---- Sign-off ----
spacer(4)
doc.add_paragraph("Sincerely,").paragraph_format.space_after = Pt(2)
sig = doc.add_paragraph()
sr = sig.add_run("Updesh Bajaj")
sr.bold = True

doc.save(OUT)
print("WROTE", OUT)
