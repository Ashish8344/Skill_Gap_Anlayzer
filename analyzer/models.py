from django.db import models
from django.contrib.auth.models import User

# Resume table
class Resume(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to='resumes/')
    parsed_name = models.CharField(max_length=100, blank=True, null=True)
    parsed_email = models.CharField(max_length=150, blank=True, null=True)
    raw_text = models.TextField()
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Resume of {self.user.username} ({self.uploaded_at.date()})"


# Job Description table
class JobDescription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=150, blank=True, null=True)
    raw_text = models.TextField()
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title or f"Job description #{self.id}"


# Skills found inside a resume
class ExtractedSkill(models.Model):
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name='skills')
    skill_name = models.CharField(max_length=100)

    def __str__(self):
        return self.skill_name


# Skills required by a job description
class RequiredSkill(models.Model):
    job = models.ForeignKey(JobDescription, on_delete=models.CASCADE, related_name='skills')
    skill_name = models.CharField(max_length=100)

    def __str__(self):
        return self.skill_name


# One Analysis = one Resume compared against one Job Description
class Analysis(models.Model):
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE)
    job = models.ForeignKey(JobDescription, on_delete=models.CASCADE)
    match_percentage = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Analysis #{self.id} - {self.match_percentage}% match"


# Skills missing from resume for this analysis
class MissingSkill(models.Model):
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name='missing_skills')
    skill_name = models.CharField(max_length=100)

    def __str__(self):
        return self.skill_name


# ATS Score for an analysis
class ATSScore(models.Model):
    analysis = models.OneToOneField(Analysis, on_delete=models.CASCADE)
    score = models.IntegerField()
    grade = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.score}/100 ({self.grade})"


# Course recommendations for missing skills
class Recommendation(models.Model):
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name='recommendations')
    skill_name = models.CharField(max_length=100)
    course_name = models.CharField(max_length=150)
    course_link = models.URLField()

    def __str__(self):
        return self.course_name


# Downloadable report
class Report(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE)
    pdf_file = models.FileField(upload_to='reports/')
    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Report for Analysis #{self.analysis.id}"