import spacy
from spacy.matcher import PhraseMatcher

# Load spaCy's small English model (the "brain" that understands text)
nlp = spacy.load("en_core_web_sm")

# Step 1: Read the resume and job files
with open("resume.txt", "r") as file:
    resume_text = file.read()

with open("job.txt", "r") as file:
    job_text = file.read()

# Step 2: Define our list of known skills
skill_list = [
    "Python", "Java", "C++", "C", "C#", "JavaScript", "TypeScript",
    "PHP", "Ruby", "Go", "Rust", "Swift", "Kotlin", "R", "Scala",
    "SQL", "Excel", "Machine Learning", "Deep Learning", "Docker",
    "Data Analysis", "Data Science", "Communication Skills",
    "HTML", "CSS", "Django", "Flask", "React", "Node.js", "Git"
]

# Step 3: Set up the matcher
matcher = PhraseMatcher(nlp.vocab, attr="LOWER")  # LOWER = ignore uppercase/lowercase differences
patterns = [nlp.make_doc(skill) for skill in skill_list]
matcher.add("SKILLS", patterns)

# Step 4: A function to find skills in any text
def extract_skills(text):
    doc = nlp(text)
    matches = matcher(doc)
    found_skills = set()  # a "set" automatically avoids duplicate entries
    for match_id, start, end in matches:
        span = doc[start:end]
        found_skills.add(span.text)
    return found_skills

# Step 5: Run it on both texts
resume_skills = extract_skills(resume_text)
job_skills = extract_skills(job_text)

print("Skills found in resume:", resume_skills)
print("Skills found in job:", job_skills)

# Step 6: Find missing skills (skills job needs but resume doesn't have)
missing_skills = job_skills - resume_skills

print("Missing skills:", missing_skills)

course_suggestions = {
    "Python": "https://www.freecodecamp.org/learn/scientific-computing-with-python/",
    "Java": "https://www.freecodecamp.org/learn/java-programming/",
    "C++": "https://www.freecodecamp.org/news/learn-c-plus-plus/",
    "C": "https://www.learn-c.org/",
    "C#": "https://learn.microsoft.com/en-us/dotnet/csharp/tour-of-csharp/",
    "JavaScript": "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures/",
    "TypeScript": "https://www.typescriptlang.org/docs/handbook/intro.html",
    "PHP": "https://www.w3schools.com/php/",
    "Ruby": "https://www.codecademy.com/learn/learn-ruby",
    "Go": "https://go.dev/tour/welcome/1",
    "Rust": "https://doc.rust-lang.org/book/",
    "Swift": "https://www.hackingwithswift.com/100",
    "Kotlin": "https://kotlinlang.org/docs/getting-started.html",
    "R": "https://www.codecademy.com/learn/learn-r",
    "Scala": "https://docs.scala-lang.org/getting-started/index.html",
    "SQL": "https://www.khanacademy.org/computing/computer-programming/sql",
    "Excel": "https://www.gcflearnfree.org/excel/",
    "Machine Learning": "https://www.coursera.org/learn/machine-learning",
    "Deep Learning": "https://www.coursera.org/specializations/deep-learning",
    "Docker": "https://docker-curriculum.com/",
    "Data Analysis": "https://www.kaggle.com/learn/pandas",
    "Data Science": "https://www.kaggle.com/learn/intro-to-machine-learning",
    "Communication Skills": "https://www.coursera.org/learn/wharton-communication-skills",
    "HTML": "https://www.freecodecamp.org/learn/responsive-web-design/",
    "CSS": "https://www.freecodecamp.org/learn/responsive-web-design/",
    "Django": "https://docs.djangoproject.com/en/stable/intro/tutorial01/",
    "Flask": "https://flask.palletsprojects.com/en/latest/tutorial/",
    "React": "https://react.dev/learn",
    "Node.js": "https://nodejs.dev/en/learn/",
    "Git": "https://www.freecodecamp.org/learn/back-end-development-and-apis/basic-node-and-express/basic-routing-topics"
}

print("\n----- COURSE SUGGESTIONS -----")
for skill in missing_skills:
    if skill in course_suggestions:
        print(f"{skill} -> {course_suggestions[skill]}")
    else:
        print(f"{skill} -> No course found, please search online")