from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from django.utils import timezone
import uuid


class UserProfile(models.Model):
    """
    Extended user profile model with additional fields.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True, null=True, help_text="User biography")
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    location = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"
        ordering = ['-created_at']

    def __str__(self):
        return f"Profile of {self.user.username}"


class Resume(models.Model):
    """
    Model to store uploaded resumes.
    Supports PDF, DOCX, DOC, and TXT formats.
    """
    FILE_FORMAT_CHOICES = [
        ('pdf', 'PDF'),
        ('docx', 'Word Document'),
        ('doc', 'Word Document'),
        ('txt', 'Text File'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='resumes')
    file = models.FileField(
        upload_to='resumes/%Y/%m/%d/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'docx', 'doc', 'txt'])],
        help_text="Upload resume (PDF, DOCX, DOC, or TXT)"
    )
    file_format = models.CharField(max_length=10, choices=FILE_FORMAT_CHOICES, default='pdf')
    parsed_name = models.CharField(max_length=100, blank=True, null=True)
    parsed_email = models.CharField(max_length=150, blank=True, null=True)
    parsed_phone = models.CharField(max_length=20, blank=True, null=True)
    raw_text = models.TextField()
    cleaned_text = models.TextField(blank=True, null=True, help_text="Preprocessed text")
    word_count = models.IntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Resume"
        verbose_name_plural = "Resumes"
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['user', '-uploaded_at']),
        ]

    def __str__(self):
        return f"Resume of {self.user.username} ({self.uploaded_at.strftime('%Y-%m-%d')})"

    def save(self, *args, **kwargs):
        """Update word count on save"""
        self.word_count = len(self.raw_text.split())
        super().save(*args, **kwargs)


class JobDescription(models.Model):
    """
    Model to store job descriptions.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_descriptions')
    title = models.CharField(max_length=200, help_text="Job title")
    company = models.CharField(max_length=200, blank=True, null=True)
    raw_text = models.TextField()
    cleaned_text = models.TextField(blank=True, null=True, help_text="Preprocessed text")
    word_count = models.IntegerField(default=0)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Job Description"
        verbose_name_plural = "Job Descriptions"
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['user', '-submitted_at']),
        ]

    def __str__(self):
        return f"{self.title} at {self.company or 'Unknown Company'}"

    def save(self, *args, **kwargs):
        """Update word count on save"""
        self.word_count = len(self.raw_text.split())
        super().save(*args, **kwargs)


class ExtractedSkill(models.Model):
    """
    Skills extracted from resume.
    """
    SKILL_CATEGORY_CHOICES = [
        ('technical', 'Technical'),
        ('soft', 'Soft Skill'),
        ('tool', 'Tool/Framework'),
        ('language', 'Programming Language'),
        ('other', 'Other'),
    ]

    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name='extracted_skills')
    skill_name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=SKILL_CATEGORY_CHOICES, default='technical')
    frequency = models.IntegerField(default=1, help_text="Number of times skill appears")
    confidence_score = models.FloatField(default=1.0, help_text="Confidence in skill extraction (0-1)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Extracted Skill"
        verbose_name_plural = "Extracted Skills"
        ordering = ['-frequency']
        indexes = [
            models.Index(fields=['resume', 'skill_name']),
        ]
        unique_together = ['resume', 'skill_name']

    def __str__(self):
        return f"{self.skill_name} ({self.category})"


class RequiredSkill(models.Model):
    """
    Skills required by job description.
    """
    SKILL_CATEGORY_CHOICES = [
        ('technical', 'Technical'),
        ('soft', 'Soft Skill'),
        ('tool', 'Tool/Framework'),
        ('language', 'Programming Language'),
        ('other', 'Other'),
    ]

    job = models.ForeignKey(JobDescription, on_delete=models.CASCADE, related_name='required_skills')
    skill_name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=SKILL_CATEGORY_CHOICES, default='technical')
    importance = models.CharField(
        max_length=10,
        choices=[('must', 'Must Have'), ('nice', 'Nice to Have')],
        default='must'
    )
    frequency = models.IntegerField(default=1, help_text="Number of times skill appears")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Required Skill"
        verbose_name_plural = "Required Skills"
        ordering = ['-frequency']
        indexes = [
            models.Index(fields=['job', 'skill_name']),
        ]
        unique_together = ['job', 'skill_name']

    def __str__(self):
        return f"{self.skill_name} ({self.importance})"


class Analysis(models.Model):
    """
    Represents a complete skill gap analysis.
    One analysis = one resume compared against one job description.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name='analyses')
    job = models.ForeignKey(JobDescription, on_delete=models.CASCADE, related_name='analyses')
    match_percentage = models.FloatField(help_text="Overall skill match percentage (0-100)")
    matched_skills_count = models.IntegerField(default=0)
    missing_skills_count = models.IntegerField(default=0)
    total_required_skills = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Analysis"
        verbose_name_plural = "Analyses"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['resume', '-created_at']),
        ]

    def __str__(self):
        return f"Analysis #{self.id} - {self.match_percentage:.1f}% match"


class MissingSkill(models.Model):
    """
    Skills missing from resume for a specific analysis.
    """
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name='missing_skills')
    skill_name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, default='technical')
    importance = models.CharField(
        max_length=10,
        choices=[('must', 'Must Have'), ('nice', 'Nice to Have')],
        default='must'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Missing Skill"
        verbose_name_plural = "Missing Skills"
        ordering = ['-created_at']
        unique_together = ['analysis', 'skill_name']

    def __str__(self):
        return self.skill_name


class ATSScore(models.Model):
    """
    ATS (Applicant Tracking System) Score for an analysis.
    """
    analysis = models.OneToOneField(Analysis, on_delete=models.CASCADE, related_name='ats_score')
    score = models.IntegerField(help_text="ATS score (0-100)")
    grade = models.CharField(max_length=20, help_text="Grade: Excellent, Good, Average, Poor")
    keyword_match_score = models.FloatField(default=0.0)
    formatting_score = models.FloatField(default=0.0)
    content_score = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "ATS Score"
        verbose_name_plural = "ATS Scores"

    def __str__(self):
        return f"{self.score}/100 ({self.grade})"


class Recommendation(models.Model):
    """
    Course recommendations for missing skills.
    """
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name='recommendations')
    skill_name = models.CharField(max_length=100)
    course_name = models.CharField(max_length=200)
    course_link = models.URLField()
    provider = models.CharField(
        max_length=50,
        choices=[
            ('freecodecamp', 'FreeCodeCamp'),
            ('coursera', 'Coursera'),
            ('udemy', 'Udemy'),
            ('linkedin', 'LinkedIn Learning'),
            ('codecademy', 'Codecademy'),
            ('other', 'Other'),
        ],
        default='other'
    )
    difficulty = models.CharField(
        max_length=10,
        choices=[('beginner', 'Beginner'), ('intermediate', 'Intermediate'), ('advanced', 'Advanced')],
        default='beginner'
    )
    estimated_hours = models.IntegerField(default=0, help_text="Estimated hours to complete")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Recommendation"
        verbose_name_plural = "Recommendations"
        ordering = ['difficulty', 'estimated_hours']

    def __str__(self):
        return f"{self.skill_name} - {self.course_name}"


class Report(models.Model):
    """
    Downloadable PDF reports for analyses.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports')
    analysis = models.OneToOneField(Analysis, on_delete=models.CASCADE, related_name='report')
    pdf_file = models.FileField(upload_to='reports/%Y/%m/%d/')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    generated_at = models.DateTimeField(auto_now_add=True)
    downloaded_count = models.IntegerField(default=0)

    class Meta:
        verbose_name = "Report"
        verbose_name_plural = "Reports"
        ordering = ['-generated_at']
        indexes = [
            models.Index(fields=['user', '-generated_at']),
        ]

    def __str__(self):
        return f"Report for Analysis #{self.analysis.id}"

    def increment_download_count(self):
        """Increment download count"""
        self.downloaded_count += 1
        self.save(update_fields=['downloaded_count'])
