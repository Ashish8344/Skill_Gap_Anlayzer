"""
Advanced NLP utilities for skill extraction and text processing.

Supports:
- PDF and DOCX resume extraction
- Text preprocessing and cleaning
- Advanced skill extraction using spaCy and NLTK
- Skill matching and gap analysis
- ATS score calculation
- PDF report generation
"""

import spacy
from spacy.matcher import PhraseMatcher
import pdfplumber
from docx import Document
import re
import logging
from typing import Set, Tuple, Dict, List
from io import BytesIO
import string

from reportlab.lib.pagesizes import A4, letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfgen import canvas

# Configure logging
logger = logging.getLogger(__name__)

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
    logger.info("spaCy model loaded successfully")
except OSError:
    logger.warning("spaCy model not found. Please run: python -m spacy download en_core_web_sm")
    nlp = None

# Comprehensive skill list organized by category
SKILL_LIST = {
    'programming_languages': [
        "Python", "Java", "C++", "C", "C#", "JavaScript", "TypeScript",
        "PHP", "Ruby", "Go", "Rust", "Swift", "Kotlin", "R", "Scala",
        "Perl", "Objective-C", "VB.NET", "Bash", "Shell", "Groovy", "Elixir",
        "Clojure", "Haskell", "Julia", "MATLAB"
    ],
    'web_frameworks': [
        "Django", "Flask", "FastAPI", "React", "Vue.js", "Angular",
        "Next.js", "Node.js", "Express.js", "Spring", "Spring Boot",
        "Ruby on Rails", "ASP.NET", "Laravel", "Symfony"
    ],
    'databases': [
        "SQL", "MySQL", "PostgreSQL", "MongoDB", "Redis", "Cassandra",
        "DynamoDB", "Oracle", "SQLite", "Firebase", "ElasticSearch",
        "Neo4j", "MariaDB"
    ],
    'tools_and_platforms': [
        "Docker", "Kubernetes", "Git", "Jenkins", "GitHub", "GitLab",
        "AWS", "Azure", "Google Cloud", "Heroku", "Jira", "Slack",
        "Linux", "Windows", "macOS", "Docker Compose"
    ],
    'data_science': [
        "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
        "Scikit-learn", "Pandas", "NumPy", "Data Analysis",
        "Data Science", "Neural Networks", "NLP", "Computer Vision",
        "Keras", "XGBoost"
    ],
    'frontend': [
        "HTML", "CSS", "JavaScript", "TypeScript", "React", "Vue",
        "Angular", "Bootstrap", "Tailwind CSS", "Material UI", "SASS", "LESS"
    ],
    'soft_skills': [
        "Communication Skills", "Leadership", "Project Management",
        "Problem Solving", "Teamwork", "Collaboration", "Critical Thinking",
        "Adaptability", "Time Management", "Creativity"
    ]
}

# Flatten skill list for matching
FLAT_SKILL_LIST = []
for category, skills in SKILL_LIST.items():
    FLAT_SKILL_LIST.extend(skills)

# Create spaCy matcher
if nlp:
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    patterns = [nlp.make_doc(skill) for skill in FLAT_SKILL_LIST]
    matcher.add("SKILLS", patterns)

# Course suggestions with metadata
COURSE_SUGGESTIONS = {
    "Python": (
        "Scientific Computing with Python",
        "https://www.freecodecamp.org/learn/scientific-computing-with-python/",
        "freecodecamp",
        "beginner",
        40
    ),
    "Java": (
        "Java Programming",
        "https://www.freecodecamp.org/learn/java-programming/",
        "freecodecamp",
        "beginner",
        50
    ),
    "C++": (
        "Learn C++",
        "https://www.freecodecamp.org/news/learn-c-plus-plus/",
        "freecodecamp",
        "intermediate",
        60
    ),
    "JavaScript": (
        "JS Algorithms",
        "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures/",
        "freecodecamp",
        "beginner",
        300
    ),
    "React": (
        "React Fundamentals",
        "https://react.dev/learn",
        "other",
        "intermediate",
        30
    ),
    "Django": (
        "Django Tutorial",
        "https://docs.djangoproject.com/en/stable/intro/tutorial01/",
        "other",
        "intermediate",
        40
    ),
    "Machine Learning": (
        "Machine Learning by Andrew Ng",
        "https://www.coursera.org/learn/machine-learning",
        "coursera",
        "intermediate",
        50
    ),
    "AWS": (
        "AWS Fundamentals",
        "https://aws.amazon.com/training/",
        "other",
        "beginner",
        20
    ),
    "Docker": (
        "Docker Curriculum",
        "https://docker-curriculum.com/",
        "other",
        "beginner",
        15
    ),
}


def extract_text_from_pdf(file_obj) -> str:
    """
    Extract text from PDF file.
    
    Args:
        file_obj: File object or path to PDF
        
    Returns:
        Extracted text as string
    """
    try:
        text = ""
        with pdfplumber.open(file_obj) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                except Exception as e:
                    logger.warning(f"Error extracting text from page {page_num}: {str(e)}")
        return text
    except Exception as e:
        logger.error(f"PDF extraction error: {str(e)}")
        return ""


def extract_text_from_docx(file_obj) -> str:
    """
    Extract text from DOCX file.
    
    Args:
        file_obj: File object or path to DOCX
        
    Returns:
        Extracted text as string
    """
    try:
        doc = Document(file_obj)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
        return text
    except Exception as e:
        logger.error(f"DOCX extraction error: {str(e)}")
        return ""


def read_file_text(file_obj) -> str:
    """
    Extract text from various file formats.
    Supports: PDF, DOCX, DOC, TXT
    
    Args:
        file_obj: File object
        
    Returns:
        Extracted text as string
    """
    filename = getattr(file_obj, 'name', '').lower()
    
    if filename.endswith('.pdf'):
        return extract_text_from_pdf(file_obj)
    elif filename.endswith('.docx'):
        return extract_text_from_docx(file_obj)
    elif filename.endswith(('.doc', '.txt')):
        try:
            file_obj.seek(0)
            content = file_obj.read()
            if isinstance(content, bytes):
                return content.decode('utf-8', errors='ignore')
            return content
        except Exception as e:
            logger.error(f"Text file extraction error: {str(e)}")
            return ""
    else:
        logger.warning(f"Unsupported file format: {filename}")
        return ""


def preprocess_text(text: str) -> str:
    """
    Clean and preprocess text.
    - Remove special characters
    - Convert to lowercase
    - Remove extra whitespace
    - Remove HTML tags
    
    Args:
        text: Raw text
        
    Returns:
        Cleaned text
    """
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Remove URLs
    text = re.sub(r'http\S+|www\S+', '', text)
    
    # Remove email addresses
    text = re.sub(r'\S+@\S+', '', text)
    
    # Remove special characters but keep spaces
    text = re.sub(r'[^a-zA-Z0-9\s+#]', ' ', text)
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def extract_skills(text: str) -> Set[str]:
    """
    Extract skills from text using spaCy PhraseMatcher.
    
    Args:
        text: Input text
        
    Returns:
        Set of found skills
    """
    if not nlp or not matcher:
        logger.warning("NLP model not available for skill extraction")
        return set()
    
    try:
        doc = nlp(text)
        matches = matcher(doc)
        found_skills = set()
        
        for match_id, start, end in matches:
            span = doc[start:end]
            # Normalize to title case
            skill = span.text.title()
            found_skills.add(skill)
        
        logger.info(f"Extracted {len(found_skills)} unique skills")
        return found_skills
    except Exception as e:
        logger.error(f"Skill extraction error: {str(e)}")
        return set()


def calculate_skill_match(resume_skills: Set[str], job_skills: Set[str]) -> Tuple[float, int, int]:
    """
    Calculate skill match percentage between resume and job.
    
    Args:
        resume_skills: Set of skills from resume
        job_skills: Set of skills required for job
        
    Returns:
        Tuple of (match_percentage, matched_count, missing_count)
    """
    if not job_skills:
        return 0.0, 0, 0
    
    matched_skills = resume_skills & job_skills
    missing_skills = job_skills - resume_skills
    
    match_percentage = (len(matched_skills) / len(job_skills) * 100) if job_skills else 0
    
    return round(match_percentage, 2), len(matched_skills), len(missing_skills)


def calculate_ats_score(match_percentage: float, resume_skill_count: int, 
                        resume_word_count: int = 0, job_word_count: int = 0) -> Tuple[int, str]:
    """
    Calculate ATS (Applicant Tracking System) score.
    
    Factors considered:
    - Skill match percentage (40%)
    - Number of skills (30%)
    - Resume length (20%)
    - Job requirements alignment (10%)
    
    Args:
        match_percentage: Skill match percentage (0-100)
        resume_skill_count: Number of skills in resume
        resume_word_count: Number of words in resume
        job_word_count: Number of words in job description
        
    Returns:
        Tuple of (score, grade)
    """
    # Normalize factors to 0-100 scale
    skill_match_score = match_percentage * 0.4
    skill_count_score = min(resume_skill_count, 30) / 30 * 100 * 0.3
    
    # Ideal resume length: 400-800 words
    if 400 <= resume_word_count <= 800:
        word_count_score = 100 * 0.2
    elif 300 <= resume_word_count <= 1000:
        word_count_score = 80 * 0.2
    else:
        word_count_score = 50 * 0.2
    
    # Job alignment score
    alignment_score = min(match_percentage / 100, 1.0) * 100 * 0.1
    
    score = int(skill_match_score + skill_count_score + word_count_score + alignment_score)
    score = min(score, 100)
    
    # Assign grade
    if score >= 85:
        grade = "Excellent"
    elif score >= 70:
        grade = "Good"
    elif score >= 50:
        grade = "Average"
    elif score >= 30:
        grade = "Fair"
    else:
        grade = "Poor"
    
    return score, grade


def generate_report_pdf(analysis, ats_score, resume, job, matched_skills: List, 
                        missing_skills: List, recommendations: List) -> BytesIO:
    """
    Generate a comprehensive PDF report.
    
    Args:
        analysis: Analysis object
        ats_score: ATS Score object
        resume: Resume object
        job: JobDescription object
        matched_skills: List of matched skill objects
        missing_skills: List of missing skill objects
        recommendations: List of recommendation objects
        
    Returns:
        BytesIO buffer with PDF content
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        leftMargin=1 * inch,
        rightMargin=1 * inch
    )
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1F4788'),
        spaceAfter=30,
        alignment=1  # Center
    )
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#2E5C8A'),
        spaceAfter=12,
        spaceBefore=12
    )
    
    elements = []
    
    # Title
    elements.append(Paragraph("Skill Gap Analysis Report", title_style))
    elements.append(Spacer(1, 0.3 * inch))
    
    # Summary Section
    elements.append(Paragraph("Summary", heading_style))
    summary_data = [
        ['Job Title:', job.title or 'N/A'],
        ['Company:', job.company or 'N/A'],
        ['Analysis Date:', analysis.created_at.strftime('%B %d, %Y')],
    ]
    summary_table = Table(summary_data, colWidths=[2*inch, 4*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#E8F0F7')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 0.3 * inch))
    
    # Scores Section
    elements.append(Paragraph("Overall Scores", heading_style))
    scores_data = [
        ['Metric', 'Score', 'Grade'],
        ['Skill Match Percentage', f"{analysis.match_percentage}%", '—'],
        ['ATS Score', f"{ats_score.score}/100", ats_score.grade],
        ['Matched Skills', f"{analysis.matched_skills_count}/{analysis.total_required_skills}", '—'],
    ]
    scores_table = Table(scores_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch])
    scores_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E5C8A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F0F5F9')]),
    ]))
    elements.append(scores_table)
    elements.append(Spacer(1, 0.3 * inch))
    
    # Matched Skills Section
    elements.append(Paragraph("Matched Skills ✓", heading_style))
    if matched_skills:
        matched_text = ", ".join([s.skill_name for s in matched_skills])
        elements.append(Paragraph(matched_text, styles['Normal']))
    else:
        elements.append(Paragraph("No skills matched", styles['Normal']))
    elements.append(Spacer(1, 0.2 * inch))
    
    # Missing Skills Section
    elements.append(Paragraph("Missing Skills ✗", heading_style))
    if missing_skills:
        missing_text = ", ".join([s.skill_name for s in missing_skills])
        elements.append(Paragraph(missing_text, styles['Normal']))
    else:
        elements.append(Paragraph("No missing skills — Excellent match!", styles['Normal']))
    elements.append(Spacer(1, 0.2 * inch))
    
    # Recommendations Section
    if recommendations:
        elements.append(PageBreak())
        elements.append(Paragraph("Recommended Learning Resources", heading_style))
        rec_data = [['Skill', 'Course', 'Provider', 'Duration']]
        for rec in recommendations:
            rec_data.append([
                rec.skill_name,
                rec.course_name[:30] + '...' if len(rec.course_name) > 30 else rec.course_name,
                rec.provider.title(),
                f"{rec.estimated_hours}h" if rec.estimated_hours > 0 else 'N/A'
            ])
        rec_table = Table(rec_data, colWidths=[1.5*inch, 2*inch, 1.5*inch, 1*inch])
        rec_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E5C8A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F0F5F9')]),
        ]))
        elements.append(rec_table)
    
    # Build PDF
    try:
        doc.build(elements)
        buffer.seek(0)
        logger.info("PDF report generated successfully")
        return buffer
    except Exception as e:
        logger.error(f"PDF generation error: {str(e)}")
        return buffer
