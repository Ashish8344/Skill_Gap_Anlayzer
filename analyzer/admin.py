from django.contrib import admin
from django.utils.html import format_html
from .models import (
    UserProfile, Resume, JobDescription, ExtractedSkill, RequiredSkill,
    Analysis, MissingSkill, ATSScore, Recommendation, Report
)


class UserProfileAdmin(admin.ModelAdmin):
    """Admin interface for UserProfile model."""
    list_display = ('get_username', 'phone', 'location', 'created_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('user__username', 'user__email', 'phone', 'location')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Profile Details', {
            'fields': ('bio', 'phone', 'location')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_username(self, obj):
        return obj.user.username
    get_username.short_description = 'Username'


class ResumeAdmin(admin.ModelAdmin):
    """Admin interface for Resume model."""
    list_display = ('get_user', 'file_format', 'word_count', 'uploaded_at', 'is_active')
    list_filter = ('file_format', 'is_active', 'uploaded_at')
    search_fields = ('user__username', 'user__email', 'parsed_email')
    readonly_fields = ('id', 'word_count', 'uploaded_at', 'updated_at', 'preview_text')
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'user', 'file', 'file_format', 'is_active')
        }),
        ('Parsed Data', {
            'fields': ('parsed_name', 'parsed_email', 'parsed_phone')
        }),
        ('Content', {
            'fields': ('raw_text', 'cleaned_text', 'preview_text', 'word_count'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('uploaded_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_user(self, obj):
        return obj.user.username
    get_user.short_description = 'User'

    def preview_text(self, obj):
        preview = obj.raw_text[:200] + '...' if len(obj.raw_text) > 200 else obj.raw_text
        return preview
    preview_text.short_description = 'Text Preview'


class JobDescriptionAdmin(admin.ModelAdmin):
    """Admin interface for JobDescription model."""
    list_display = ('title', 'company', 'get_user', 'word_count', 'submitted_at')
    list_filter = ('submitted_at', 'updated_at')
    search_fields = ('user__username', 'title', 'company')
    readonly_fields = ('id', 'word_count', 'submitted_at', 'updated_at', 'preview_text')
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'user', 'title', 'company')
        }),
        ('Content', {
            'fields': ('raw_text', 'cleaned_text', 'preview_text', 'word_count'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('submitted_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_user(self, obj):
        return obj.user.username
    get_user.short_description = 'User'

    def preview_text(self, obj):
        preview = obj.raw_text[:200] + '...' if len(obj.raw_text) > 200 else obj.raw_text
        return preview
    preview_text.short_description = 'Text Preview'


class ExtractedSkillInline(admin.TabularInline):
    """Inline admin for ExtractedSkill model."""
    model = ExtractedSkill
    extra = 0
    fields = ('skill_name', 'category', 'frequency', 'confidence_score')
    readonly_fields = ('skill_name',)


class RequiredSkillInline(admin.TabularInline):
    """Inline admin for RequiredSkill model."""
    model = RequiredSkill
    extra = 0
    fields = ('skill_name', 'category', 'importance', 'frequency')
    readonly_fields = ('skill_name',)


class MissingSkillInline(admin.TabularInline):
    """Inline admin for MissingSkill model."""
    model = MissingSkill
    extra = 0
    fields = ('skill_name', 'category', 'importance')
    readonly_fields = ('skill_name',)


class RecommendationInline(admin.TabularInline):
    """Inline admin for Recommendation model."""
    model = Recommendation
    extra = 0
    fields = ('skill_name', 'course_name', 'provider', 'difficulty', 'estimated_hours')
    readonly_fields = ('skill_name', 'course_name')


class ATSScoreInline(admin.TabularInline):
    """Inline admin for ATSScore model."""
    model = ATSScore
    extra = 0
    fields = ('score', 'grade', 'keyword_match_score', 'formatting_score', 'content_score')
    readonly_fields = ('score', 'grade')


class AnalysisAdmin(admin.ModelAdmin):
    """Admin interface for Analysis model."""
    list_display = ('get_id', 'get_job_title', 'get_user', 'match_percentage_bar', 'created_at')
    list_filter = ('created_at', 'match_percentage')
    search_fields = ('job__title', 'resume__user__username')
    readonly_fields = ('id', 'created_at', 'updated_at')
    inlines = [ATSScoreInline, MissingSkillInline, RecommendationInline]
    fieldsets = (
        ('Analysis Information', {
            'fields': ('id', 'resume', 'job')
        }),
        ('Metrics', {
            'fields': ('match_percentage', 'matched_skills_count', 'missing_skills_count', 'total_required_skills')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_id(self, obj):
        return str(obj.id)[:8] + '...'
    get_id.short_description = 'ID'

    def get_job_title(self, obj):
        return obj.job.title
    get_job_title.short_description = 'Job Title'

    def get_user(self, obj):
        return obj.resume.user.username
    get_user.short_description = 'User'

    def match_percentage_bar(self, obj):
        """Display match percentage as a colored bar."""
        percentage = obj.match_percentage
        if percentage >= 80:
            color = '#28a745'  # Green
        elif percentage >= 60:
            color = '#ffc107'  # Yellow
        elif percentage >= 40:
            color = '#fd7e14'  # Orange
        else:
            color = '#dc3545'  # Red
        
        return format_html(
            '<div style="width: 100px; background-color: #e9ecef; border-radius: 5px; overflow: hidden;"'
            '><div style="width: {}%; background-color: {}; text-align: center; color: white; '
            'padding: 5px; border-radius: 5px;">{:.1f}%</div></div>',
            percentage, color, percentage
        )
    match_percentage_bar.short_description = 'Match %'


class ReportAdmin(admin.ModelAdmin):
    """Admin interface for Report model."""
    list_display = ('get_id', 'title', 'get_user', 'generated_at', 'downloaded_count')
    list_filter = ('generated_at', 'downloaded_count')
    search_fields = ('user__username', 'title')
    readonly_fields = ('id', 'generated_at', 'downloaded_count')
    fieldsets = (
        ('Report Information', {
            'fields': ('id', 'user', 'analysis', 'title')
        }),
        ('Content', {
            'fields': ('description', 'pdf_file'),
            'classes': ('collapse',)
        }),
        ('Statistics', {
            'fields': ('downloaded_count', 'generated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_id(self, obj):
        return str(obj.id)[:8] + '...'
    get_id.short_description = 'ID'

    def get_user(self, obj):
        return obj.user.username
    get_user.short_description = 'User'


# Register models
admin.site.register(UserProfile, UserProfileAdmin)
admin.site.register(Resume, ResumeAdmin)
admin.site.register(JobDescription, JobDescriptionAdmin)
admin.site.register(Analysis, AnalysisAdmin)
admin.site.register(Report, ReportAdmin)

# Register simple models
admin.site.register(ExtractedSkill)
admin.site.register(RequiredSkill)
admin.site.register(MissingSkill)
admin.site.register(ATSScore)
admin.site.register(Recommendation)

# Customize admin site
admin.site.site_header = "Skill Gap Analyzer Administration"
admin.site.site_title = "Admin Portal"
admin.site.index_title = "Welcome to Skill Gap Analyzer Admin"
