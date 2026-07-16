import spacy
from spacy.matcher import PhraseMatcher
import pdfplumber

nlp = spacy.load("en_core_web_sm")

SKILL_LIST = [
    "Python", "Java", "C++", "C", "C#", "JavaScript", "TypeScript",
    "PHP", "Ruby", "Go", "Rust", "Swift", "Kotlin", "R", "Scala",
    "SQL", "Excel", "Machine Learning", "Deep Learning", "Docker",
    "Data Analysis", "Data Science", "Communication Skills",
    "HTML", "CSS", "Django", "Flask", "React", "Node.js", "Git"
]

COURSE_SUGGESTIONS = {
    "Python": ("Scientific Computing with Python", "https://www.freecodecamp.org/learn/scientific-computing-with-python/"),
    "Java": ("Java Programming", "https://www.freecodecamp.org/learn/java-programming/"),
    "C++": ("Learn C++", "https://www.freecodecamp.org/news/learn-c-plus-plus/"),
    "C": ("Learn C", "https://www.learn-c.org/"),
    "C#": ("Tour of C#", "https://learn.microsoft.com/en-us/dotnet/csharp/tour-of-csharp/"),
    "JavaScript": ("JS Algorithms", "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures/"),
    "TypeScript": ("TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html"),
    "PHP": ("PHP Tutorial", "https://www.w3schools.com/php/"),
    "Ruby": ("Learn Ruby", "https://www.codecademy.com/learn/learn-ruby"),
    "Go": ("A Tour of Go", "https://go.dev/tour/welcome/1"),
    "Rust": ("The Rust Book", "https://doc.rust-lang.org/book/"),
    "Swift": ("100 Days of Swift", "https://www.hackingwithswift.com/100"),
    "Kotlin": ("Kotlin Docs", "https://kotlinlang.org/docs/getting-started.html"),
    "R": ("Learn R", "https://www.codecademy.com/learn/learn-r"),
    "Scala": ("Scala Getting Started", "https://docs.scala-lang.org/getting-started/index.html"),
    "SQL": ("SQL Basics", "https://www.khanacademy.org/computing/computer-programming/sql"),
    "Excel": ("Excel Basics", "https://www.gcflearnfree.org/excel/"),
    "Machine Learning": ("Machine Learning", "https://www.coursera.org/learn/machine-learning"),
    "Deep Learning": ("Deep Learning Specialization", "https://www.coursera.org/specializations/deep-learning"),
    "Docker": ("Docker Curriculum", "https://docker-curriculum.com/"),
    "Data Analysis": ("Pandas", "https://www.kaggle.com/learn/pandas"),
    "Data Science": ("Intro to ML", "https://www.kaggle.com/learn/intro-to-machine-learning"),
    "Communication Skills": ("Communication Skills", "https://www.coursera.org/learn/wharton-communication-skills"),
    "HTML": ("Responsive Web Design", "https://www.freecodecamp.org/learn/responsive-web-design/"),
    "CSS": ("Responsive Web Design", "https://www.freecodecamp.org/learn/responsive-web-design/"),
    "Django": ("Django Tutorial", "https://docs.djangoproject.com/en/stable/intro/tutorial01/"),
    "Flask": ("Flask Tutorial", "https://flask.palletsprojects.com/en/latest/tutorial/"),
    "React": ("React Docs", "https://react.dev/learn"),
    "Node.js": ("Node.js Learn", "https://nodejs.dev/en/learn/"),
    "Git": ("Git Basics", "https://www.freecodecamp.org/learn/back-end-development-and-apis/basic-node-and-express/basic-routing-topics"),
}

matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
patterns = [nlp.make_doc(skill) for skill in SKILL_LIST]
matcher.add("SKILLS", patterns)


def extract_skills(text):
    doc = nlp(text)
    matches = matcher(doc)
    found_skills = set()
    for match_id, start, end in matches:
        span = doc[start:end]
        # Normalize to title case so "Python", "PYTHON", "python" all become "Python"
        found_skills.add(span.text.title())
    return found_skills


def read_pdf_text(file_obj):
    if file_obj.name.lower().endswith('.pdf'):
        try:
            text = ""
            with pdfplumber.open(file_obj) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text
        except Exception as e:
            print("PDF extraction error:", e)
            return ""
    else:
        file_obj.seek(0)
        return file_obj.read().decode('utf-8', errors='ignore')


def calculate_ats_score(match_percentage, resume_skill_count):
    score = int(match_percentage * 0.8 + min(resume_skill_count, 10) * 2)
    score = min(score, 100)
    if score >= 80:
        grade = "Excellent"
    elif score >= 60:
        grade = "Good"
    elif score >= 40:
        grade = "Average"
    else:
        grade = "Poor"
    return score, grade

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from io import BytesIO


def generate_report_pdf(analysis, ats, matched_skills, missing_skills, recommendations):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                             topMargin=0.8 * inch, bottomMargin=0.8 * inch,
                             leftMargin=0.9 * inch, rightMargin=0.9 * inch)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Skill Gap Analysis Report", styles['Title']))
    elements.append(Spacer(1, 12))

    elements.append(Paragraph(f"Job Title: {analysis.job.title or 'Untitled'}", styles['Normal']))
    elements.append(Paragraph(f"Date: {analysis.created_at.strftime('%d %b %Y, %I:%M %p')}", styles['Normal']))
    elements.append(Spacer(1, 12))

    elements.append(Paragraph(f"ATS Score: {ats.score}/100 ({ats.grade})", styles['Heading2']))
    elements.append(Paragraph(f"Job Match Percentage: {analysis.match_percentage}%", styles['Heading2']))
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Matched Skills:", styles['Heading3']))
    matched_text = ", ".join([s.skill_name for s in matched_skills]) or "None"
    elements.append(Paragraph(matched_text, styles['Normal']))
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("Missing Skills:", styles['Heading3']))
    missing_text = ", ".join([s.skill_name for s in missing_skills]) or "None"
    elements.append(Paragraph(missing_text, styles['Normal']))
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("Recommended Courses:", styles['Heading3']))
    for rec in recommendations:
        elements.append(Paragraph(f"{rec.skill_name} — {rec.course_name} ({rec.course_link})", styles['Normal']))

    doc.build(elements)
    buffer.seek(0)
    return buffer