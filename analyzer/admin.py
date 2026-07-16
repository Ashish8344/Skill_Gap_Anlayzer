from django.contrib import admin
from .models import (
    Resume, JobDescription, ExtractedSkill, RequiredSkill,
    Analysis, MissingSkill, ATSScore, Recommendation, Report
)

admin.site.register(Resume)
admin.site.register(JobDescription)
admin.site.register(ExtractedSkill)
admin.site.register(RequiredSkill)
admin.site.register(Analysis)
admin.site.register(MissingSkill)
admin.site.register(ATSScore)
admin.site.register(Recommendation)
admin.site.register(Report)