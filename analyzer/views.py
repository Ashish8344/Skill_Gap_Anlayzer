"""
Enhanced Django views with comprehensive error handling and business logic.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views import View
from django.urls import reverse
import logging

from .forms import (
    CustomUserCreationForm, CustomUserChangeForm, UserProfileForm,
    ResumeUploadForm, JobDescriptionForm, AnalysisFilterForm
)
from .models import (
    Resume, JobDescription, ExtractedSkill, RequiredSkill, Analysis,
    MissingSkill, ATSScore, Recommendation, Report, UserProfile
)
from .nlp_utils import (
    read_file_text, preprocess_text, extract_skills,
    calculate_skill_match, calculate_ats_score, generate_report_pdf,
    COURSE_SUGGESTIONS
)

# Configure logging
logger = logging.getLogger(__name__)


def home(request):
    """
    Home page view.
    """
    context = {
        'page_title': 'Home',
    }
    return render(request, 'home.html', context)


@require_http_methods(["GET", "POST"])
@csrf_protect
def register_view(request):
    """
    User registration view.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    user = form.save(commit=False)
                    user.email = form.cleaned_data.get('email')
                    user.save()
                    
                    # Create user profile
                    UserProfile.objects.create(user=user)
                    
                    # Log the user in
                    login(request, user)
                    messages.success(request, 'Account created successfully! Welcome!')
                    logger.info(f"New user registered: {user.username}")
                    return redirect('dashboard')
            except Exception as e:
                messages.error(request, 'An error occurred during registration. Please try again.')
                logger.error(f"Registration error: {str(e)}")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = CustomUserCreationForm()

    context = {
        'form': form,
        'page_title': 'Register',
    }
    return render(request, 'register.html', context)


@require_http_methods(["GET", "POST"])
@csrf_protect
def login_view(request):
    """
    User login view.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                logger.info(f"User logged in: {username}")
                return redirect('dashboard')
        messages.error(request, 'Invalid username or password.')
    else:
        form = AuthenticationForm()

    context = {
        'form': form,
        'page_title': 'Login',
    }
    return render(request, 'login.html', context)


@login_required
def logout_view(request):
    """
    User logout view.
    """
    username = request.user.username
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    logger.info(f"User logged out: {username}")
    return redirect('home')


@login_required
def profile_view(request):
    """
    User profile view.
    """
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user_form = CustomUserChangeForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, instance=user_profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            try:
                with transaction.atomic():
                    user_form.save()
                    profile_form.save()
                    messages.success(request, 'Profile updated successfully!')
                    logger.info(f"Profile updated for user: {request.user.username}")
                    return redirect('profile')
            except Exception as e:
                messages.error(request, 'An error occurred while updating your profile.')
                logger.error(f"Profile update error: {str(e)}")
        else:
            for form in [user_form, profile_form]:
                for field, errors in form.errors.items():
                    for error in errors:
                        messages.error(request, f"{field}: {error}")
    else:
        user_form = CustomUserChangeForm(instance=request.user)
        profile_form = UserProfileForm(instance=user_profile)

    stats = {
        'total_analyses': Analysis.objects.filter(resume__user=request.user).count(),
        'total_resumes': Resume.objects.filter(user=request.user).count(),
        'total_reports': Report.objects.filter(user=request.user).count(),
    }

    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'stats': stats,
        'page_title': 'Profile',
    }
    return render(request, 'profile.html', context)


@login_required
@require_http_methods(["GET", "POST"])
def dashboard_view(request):
    """
    Main dashboard view for resume and job description upload.
    """
    if request.method == 'POST':
        resume_form = ResumeUploadForm(request.POST, request.FILES)
        job_form = JobDescriptionForm(request.POST)
        
        if resume_form.is_valid() and job_form.is_valid():
            try:
                with transaction.atomic():
                    # Extract resume text
                    resume_file = request.FILES['resume_file']
                    resume_text = read_file_text(resume_file)
                    
                    if not resume_text:
                        messages.error(request, 'Could not extract text from resume. Please check the file format.')
                        logger.warning(f"Failed to extract text from resume: {resume_file.name}")
                        return redirect('dashboard')
                    
                    # Clean resume text
                    cleaned_resume_text = preprocess_text(resume_text)
                    
                    # Save Resume
                    resume = Resume.objects.create(
                        user=request.user,
                        file=resume_file,
                        file_format=resume_file.name.split('.')[-1].lower(),
                        raw_text=resume_text,
                        cleaned_text=cleaned_resume_text,
                    )
                    logger.info(f"Resume created: {resume.id}")
                    
                    # Save Job Description
                    job_text = job_form.cleaned_data['job_description']
                    cleaned_job_text = preprocess_text(job_text)
                    job = JobDescription.objects.create(
                        user=request.user,
                        title=job_form.cleaned_data['job_title'],
                        company=job_form.cleaned_data.get('company_name', ''),
                        raw_text=job_text,
                        cleaned_text=cleaned_job_text,
                    )
                    logger.info(f"Job description created: {job.id}")
                    
                    # Extract skills
                    resume_skills = extract_skills(resume_text)
                    job_skills = extract_skills(job_text)
                    
                    logger.info(f"Resume skills: {len(resume_skills)}, Job skills: {len(job_skills)}")
                    
                    # Save extracted skills
                    for skill in resume_skills:
                        ExtractedSkill.objects.get_or_create(
                            resume=resume,
                            skill_name=skill,
                            defaults={'confidence_score': 1.0}
                        )
                    
                    for skill in job_skills:
                        RequiredSkill.objects.get_or_create(
                            job=job,
                            skill_name=skill,
                        )
                    
                    # Calculate match percentage
                    match_percentage, matched_count, missing_count = calculate_skill_match(
                        resume_skills, job_skills
                    )
                    
                    # Create Analysis
                    analysis = Analysis.objects.create(
                        resume=resume,
                        job=job,
                        match_percentage=match_percentage,
                        matched_skills_count=matched_count,
                        missing_skills_count=missing_count,
                        total_required_skills=len(job_skills),
                    )
                    logger.info(f"Analysis created: {analysis.id} with {match_percentage}% match")
                    
                    # Save missing skills
                    missing_skills = job_skills - resume_skills
                    for skill in missing_skills:
                        MissingSkill.objects.create(
                            analysis=analysis,
                            skill_name=skill,
                        )
                    
                    # Calculate ATS Score
                    ats_score, grade = calculate_ats_score(
                        match_percentage,
                        len(resume_skills),
                        resume.word_count,
                        job.word_count
                    )
                    ATSScore.objects.create(
                        analysis=analysis,
                        score=ats_score,
                        grade=grade,
                    )
                    logger.info(f"ATS Score: {ats_score} ({grade})")
                    
                    # Create recommendations
                    for skill in missing_skills:
                        if skill in COURSE_SUGGESTIONS:
                            course_data = COURSE_SUGGESTIONS[skill]
                            Recommendation.objects.create(
                                analysis=analysis,
                                skill_name=skill,
                                course_name=course_data[0],
                                course_link=course_data[1],
                                provider=course_data[2] if len(course_data) > 2 else 'other',
                                difficulty=course_data[3] if len(course_data) > 3 else 'beginner',
                                estimated_hours=course_data[4] if len(course_data) > 4 else 0,
                            )
                    
                    messages.success(request, 'Analysis completed successfully!')
                    return redirect('analysis_result', analysis_id=analysis.id)
                    
            except Exception as e:
                messages.error(request, 'An error occurred during analysis. Please try again.')
                logger.error(f"Analysis error: {str(e)}", exc_info=True)
                return redirect('dashboard')
        else:
            for form in [resume_form, job_form]:
                for field, errors in form.errors.items():
                    for error in errors:
                        messages.error(request, f"{field}: {error}")
    else:
        resume_form = ResumeUploadForm()
        job_form = JobDescriptionForm()
    
    # Get recent analyses for quick access
    recent_analyses = Analysis.objects.filter(
        resume__user=request.user
    ).select_related('resume', 'job').order_by('-created_at')[:5]
    
    context = {
        'resume_form': resume_form,
        'job_form': job_form,
        'recent_analyses': recent_analyses,
        'page_title': 'Dashboard',
    }
    return render(request, 'dashboard.html', context)


@login_required
def analysis_result_view(request, analysis_id):
    """
    Display analysis results.
    """
    analysis = get_object_or_404(
        Analysis.objects.select_related('resume', 'job'),
        id=analysis_id,
        resume__user=request.user
    )
    ats_score = get_object_or_404(ATSScore, analysis=analysis)
    missing_skills = MissingSkill.objects.filter(analysis=analysis).order_by('-skill_name')
    matched_skills = ExtractedSkill.objects.filter(resume=analysis.resume).order_by('-frequency')
    recommendations = Recommendation.objects.filter(analysis=analysis).order_by('difficulty', 'estimated_hours')
    
    context = {
        'analysis': analysis,
        'ats_score': ats_score,
        'missing_skills': missing_skills,
        'matched_skills': matched_skills,
        'recommendations': recommendations,
        'page_title': 'Analysis Results',
    }
    return render(request, 'result.html', context)


@login_required
def history_view(request):
    """
    Display user's analysis history with filtering.
    """
    filter_form = AnalysisFilterForm(request.GET or None)
    analyses = Analysis.objects.filter(
        resume__user=request.user
    ).select_related('resume', 'job', 'ats_score').order_by('-created_at')
    
    if filter_form.is_valid():
        search = filter_form.cleaned_data.get('search')
        min_match = filter_form.cleaned_data.get('min_match')
        sort_by = filter_form.cleaned_data.get('sort_by')
        
        if search:
            analyses = analyses.filter(job__title__icontains=search)
        if min_match is not None:
            analyses = analyses.filter(match_percentage__gte=min_match)
        if sort_by:
            analyses = analyses.order_by(sort_by)
    
    context = {
        'analyses': analyses,
        'filter_form': filter_form,
        'page_title': 'Analysis History',
    }
    return render(request, 'history.html', context)


@login_required
def download_report_view(request, analysis_id):
    """
    Generate and download PDF report.
    """
    analysis = get_object_or_404(
        Analysis.objects.select_related('resume', 'job'),
        id=analysis_id,
        resume__user=request.user
    )
    
    try:
        ats_score = ATSScore.objects.get(analysis=analysis)
        matched_skills = ExtractedSkill.objects.filter(resume=analysis.resume)
        missing_skills = MissingSkill.objects.filter(analysis=analysis)
        recommendations = Recommendation.objects.filter(analysis=analysis)
        
        # Generate PDF
        pdf_buffer = generate_report_pdf(
            analysis,
            ats_score,
            analysis.resume,
            analysis.job,
            matched_skills,
            missing_skills,
            recommendations
        )
        
        # Create or update Report record
        report, created = Report.objects.get_or_create(
            user=request.user,
            analysis=analysis,
            defaults={
                'title': f"Analysis Report - {analysis.job.title}",
                'description': f"Skill gap analysis for {analysis.job.title} at {analysis.job.company or 'Unknown Company'}",
            }
        )
        
        # Save PDF file
        from django.core.files.base import ContentFile
        report.pdf_file.save(
            f"report_{analysis.id}.pdf",
            ContentFile(pdf_buffer.getvalue()),
            save=True
        )
        
        report.increment_download_count()
        logger.info(f"Report downloaded: {report.id}")
        
        # Return PDF response
        response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="report_{analysis.id}.pdf"'
        return response
        
    except Exception as e:
        messages.error(request, 'Error generating report. Please try again.')
        logger.error(f"Report generation error: {str(e)}", exc_info=True)
        return redirect('analysis_result', analysis_id=analysis_id)


@login_required
def delete_analysis_view(request, analysis_id):
    """
    Delete an analysis (and related data).
    """
    analysis = get_object_or_404(
        Analysis.objects.select_related('resume', 'job'),
        id=analysis_id,
        resume__user=request.user
    )
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                resume_id = analysis.resume.id
                job_id = analysis.job.id
                
                # Delete analysis and related objects (cascade)
                analysis.delete()
                
                # Clean up resume and job if no other analyses reference them
                if not Resume.objects.filter(id=resume_id).exists():
                    logger.info(f"Resume deleted: {resume_id}")
                if not JobDescription.objects.filter(id=job_id).exists():
                    logger.info(f"Job description deleted: {job_id}")
                
                messages.success(request, 'Analysis deleted successfully.')
                logger.info(f"Analysis deleted: {analysis_id}")
        except Exception as e:
            messages.error(request, 'Error deleting analysis. Please try again.')
            logger.error(f"Delete error: {str(e)}")
        
        return redirect('history')
    
    context = {
        'analysis': analysis,
        'page_title': 'Delete Analysis',
    }
    return render(request, 'confirm_delete.html', context)


def api_analysis_stats(request):
    """
    API endpoint to get analysis statistics (JSON).
    """
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    try:
        analyses = Analysis.objects.filter(resume__user=request.user)
        total_analyses = analyses.count()
        avg_match = analyses.aggregate(
            avg=models.Avg('match_percentage')
        )['avg'] or 0
        
        stats = {
            'total_analyses': total_analyses,
            'average_match': round(avg_match, 2),
            'total_resumes': Resume.objects.filter(user=request.user).count(),
            'total_reports': Report.objects.filter(user=request.user).count(),
        }
        return JsonResponse(stats)
    except Exception as e:
        logger.error(f"API stats error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)
