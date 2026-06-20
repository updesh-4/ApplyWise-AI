# -*- coding: utf-8 -*-
"""Rebuild Updesh Bajaj's resume with the ApplyWise AI project added."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.colors import HexColor
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, ListFlowable, ListItem
)

OUT = r"C:\Users\gigabyte\Downloads\Resume_Updesh_Bajaj_Updated.pdf"
DARK = HexColor("#111111")
LINK = HexColor("#1155cc")

name_style = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=20,
                            alignment=TA_CENTER, textColor=DARK, spaceAfter=2, leading=23)
contact_style = ParagraphStyle("contact", fontName="Helvetica", fontSize=8.5,
                               alignment=TA_CENTER, textColor=DARK, leading=12)
section_style = ParagraphStyle("section", fontName="Helvetica-Bold", fontSize=10.5,
                               textColor=DARK, spaceBefore=8, spaceAfter=1, leading=12)
body = ParagraphStyle("body", fontName="Helvetica", fontSize=9, textColor=DARK,
                      leading=11.5, alignment=TA_JUSTIFY)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=10, bulletIndent=0,
                        spaceBefore=1, spaceAfter=1)
entry_left = ParagraphStyle("eleft", fontName="Helvetica-Bold", fontSize=9.5, textColor=DARK, leading=12)
entry_right = ParagraphStyle("eright", fontName="Helvetica-Oblique", fontSize=8.5,
                             textColor=DARK, leading=12, alignment=2)
role_style = ParagraphStyle("role", fontName="Helvetica-Oblique", fontSize=9, textColor=DARK, leading=12)
tech_style = ParagraphStyle("tech", fontName="Helvetica-Oblique", fontSize=8.7, textColor=DARK, leading=11)


def section(title):
    return [Paragraph(title, section_style),
            HRFlowable(width="100%", thickness=0.7, color=DARK, spaceBefore=1, spaceAfter=3)]


def header_row(left, right):
    t = Table([[Paragraph(left, entry_left), Paragraph(right, entry_right)]],
              colWidths=[118 * mm, 50 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 0),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    return t


def bullets(items):
    return ListFlowable(
        [ListItem(Paragraph(x, body), leftIndent=10, value="•") for x in items],
        bulletType="bullet", start="•", leftIndent=12, bulletFontSize=8,
        spaceBefore=1, spaceAfter=1,
    )


def link(url, text=None):
    return f'<a href="https://{url}" color="#1155cc">{text or url}</a>'


story = []
story.append(Paragraph("Updesh Bajaj", name_style))
contact = (
    "+91-8810322572  |  updeshbajaj24@gmail.com  |  "
    + link("github.com/updesh-4", "github.com/updesh-4") + "  |  "
    + link("leetcode.com/u/updeshbajaj4/", "leetcode.com/u/updeshbajaj4") + "  |  "
    + link("linkedin.com/in/updesh-bajaj", "linkedin.com/in/updesh-bajaj") + "  |  "
    + link("updesh-4.github.io/Portfolio", "updesh-4.github.io/Portfolio")
)
story.append(Paragraph(contact, contact_style))
story.append(Spacer(1, 4))

# OBJECTIVE
story += section("OBJECTIVE")
story.append(Paragraph(
    "Computer Science undergraduate with a strong foundation in core computer science concepts and "
    "hands-on experience in software development. Demonstrates structured problem-solving, clear "
    "communication, and analytical thinking. Seeking an entry-level software engineering role to apply "
    "technical skills and contribute to real-world, impact-driven solutions.", body))

# SKILLS
story += section("SKILLS")
for label, val in [
    ("Languages", "C++, JavaScript, SQL, React Native"),
    ("Web Technologies", "HTML, CSS, React.js, Node.js, Express.js, Tailwind CSS, Bootstrap, Material UI"),
    ("Databases", "MongoDB, MySQL"),
    ("Relevant Coursework", "Database Management Systems (DBMS), Operating Systems (OS), Object-Oriented Programming (OOPS), Data Structures &amp; Algorithms"),
    ("Tools", "Git, GitHub, Postman, Microsoft Word, Excel, PowerPoint"),
]:
    story.append(Paragraph(f"<b>{label}:</b> {val}", body))

# EDUCATION
story += section("EDUCATION")
story.append(header_row("Guru Tegh Bahadur 4th Centenary Engineering College, GGSIPU, India", "2022&#8211;2026"))
story.append(Paragraph("B.Tech in Computer Science and Engineering  |  CGPA: 9.2/10", role_style))
story.append(Spacer(1, 2))
story.append(header_row("DL Dav Model School, India", ""))
story.append(Paragraph("CBSE (Class XII), Aggregate: 90% (CS-100/100)", role_style))
story.append(Paragraph("CBSE (Class X), Aggregate: 93.5% (CS-99/100)", role_style))

# EXPERIENCE
story += section("EXPERIENCE")
story.append(header_row("Statsmatics Consulting LLP, Okhla, India", "Feb'26&#8211;Present"))
story.append(Paragraph("Software Engineer  |  Onsite", role_style))
story.append(bullets([
    "Contributing to full-stack software development initiatives, collaborating with cross-functional teams to design, build, and deploy scalable web applications.",
    "Developing and maintaining RESTful APIs and frontend interfaces, ensuring high performance, code quality, and seamless user experience across products.",
]))
story.append(Spacer(1, 2))
story.append(header_row("Power Grid Corporation of India Limited, Gurgaon, India", "Aug'25&#8211;Sep'25"))
story.append(Paragraph("Full Stack Web Developer", role_style))
story.append(Paragraph("Tech Stack: React.js, React Native, Node.js, Express.js, Socket.IO, MongoDB, Realm DB", tech_style))
story.append(bullets([
    "Built a real-time workspace scheduling and management application using React.js and Node.js with instant messaging, secure authentication, and session management.",
    "Designed a responsive React.js interface with an Interactive Dashboard and slot booking window; developed backend logic with RESTful APIs using Node.js and Express.js.",
]))
story.append(Spacer(1, 2))
story.append(header_row("Acredge Landworks Pvt Ltd, Gurgaon, India", "Jun'25&#8211;Aug'25"))
story.append(Paragraph("Frontend Web Developer", role_style))
story.append(Paragraph("Tech Stack: HTML, CSS, JavaScript, React.js, Bootstrap, ShadcnUI", tech_style))
story.append(bullets([
    "Developed responsive and interactive web pages using HTML, CSS, JavaScript, React.js, and Tailwind CSS.",
    "Integrated REST APIs and collaborated with team members to enhance user experience and UI/UX design.",
    "Improved administrative efficiency by automating coordination and record-keeping workflows.",
]))

# PROJECTS
story += section("PROJECTS")
story.append(Paragraph(f"<b>BiteGram</b>  {link('bitegram.live','[LIVE]')}  {link('github.com/updesh-4','[GITHUB]')}", entry_left))
story.append(Paragraph("Tech Stack: React.js, Tailwind CSS, Node.js, Express.js, MongoDB, Socket.io, Cloudinary, Razorpay, Leaflet", tech_style))
story.append(bullets([
    "Built a real-time food delivery platform connecting customers, restaurants, and delivery personnel — enabling browsing, ordering, and live delivery tracking.",
    "Streamlined platform operations with order/menu management, secure authentication, dual payment options (COD &amp; online), and cloud-based media handling.",
]))
story.append(Spacer(1, 2))
story.append(Paragraph(f"<b>MindMate</b>  {link('github.com/updesh-4','[LIVE]')}  {link('github.com/updesh-4','[GITHUB]')}", entry_left))
story.append(Paragraph("Tech Stack: Next.js, TypeScript, React, Tailwind CSS, Node.js, Express, MongoDB, Google Gemini AI", tech_style))
story.append(bullets([
    "Developed an AI-powered mental health platform with secure authentication, therapy conversations, and mood tracking.",
    "Integrated interactive mindfulness activities like breathing exercises, zen garden, and forest walks, increasing average session duration.",
]))
story.append(Spacer(1, 2))
# NEW PROJECT: ApplyWise AI
story.append(Paragraph(f"<b>ApplyWise AI</b>  {link('github.com/updesh-4','[GITHUB]')}", entry_left))
story.append(Paragraph("Tech Stack: React.js, Vite, FastAPI, Python, Pydantic, DeepSeek LLM API", tech_style))
story.append(bullets([
    "Built a RAG-ready resume customization assistant that tailors a candidate's profile to any job description, generating a match score, matched/missing skills, ATS-friendly resume sections, a cover letter, and interview questions.",
    "Integrated the DeepSeek LLM through an OpenAI-compatible API with a deterministic rule-based fallback, and added a chat panel for real-time, fact-grounded resume refinement.",
]))

# ACHIEVEMENTS
story += section("EXTRACURRICULAR AND ACADEMIC ACHIEVEMENTS")
story.append(bullets([
    "Consistently ranked in the top 10% of the university batch based on academic performance.",
    "Solved 150+ DSA problems on LeetCode.",
    "Member of the Empirical Society Creative Team, contributed to content creation and design for college-level fests and events.",
]))

doc = SimpleDocTemplate(OUT, pagesize=A4,
                        leftMargin=14 * mm, rightMargin=14 * mm,
                        topMargin=12 * mm, bottomMargin=12 * mm,
                        title="Updesh Bajaj - Resume")
doc.build(story)
print("WROTE", OUT)
