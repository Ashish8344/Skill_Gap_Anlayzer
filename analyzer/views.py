from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from .forms import RegisterForm, UploadForm
from .models import Resume, JobDescription, ExtractedSkill, RequiredSkill, Analysis, MissingSkill, ATSScore, Recommendation
from django.http import HttpResponse
from .nlp_utils import extract_skills, read_pdf_text, calculate_ats_score, COURSE_SUGGESTIONS, generate_report_pdf


def home(request):
    return render(request, 'home.html')


def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        for field in form.fields.values():
            field.widget.attrs['class'] = 'form-control'
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('dashboard')
    else:
        form = AuthenticationForm()
        for field in form.fields.values():
            field.widget.attrs['class'] = 'form-control'
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('home')


@login_required
def dashboard_view(request):
    if request.method == 'POST':
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = request.FILES['resume_file']

            # Step A: Extract text from resume PDF
            resume_text = read_pdf_text(uploaded_file)

            print("---- RESUME TEXT EXTRACTED ----")
            print(resume_text)
            print("--------------------------------")

            # Step B: Save Resume record
            resume = Resume.objects.create(
                user=request.user,
                file=uploaded_file,
                raw_text=resume_text
            )

            # Step C: Save JobDescription record
            job_text = form.cleaned_data['job_description']
            job = JobDescription.objects.create(
                user=request.user,
                title=form.cleaned_data['job_title'],
                raw_text=job_text
            )

            # Step D: Extract skills from both
            resume_skills = extract_skills(resume_text)
            job_skills = extract_skills(job_text)

            for skill in resume_skills:
                ExtractedSkill.objects.create(resume=resume, skill_name=skill)
            for skill in job_skills:
                RequiredSkill.objects.create(job=job, skill_name=skill)

            # Step E: Calculate missing skills and match percentage
            missing_skills = job_skills - resume_skills
            matched_skills = job_skills & resume_skills
            match_percentage = (len(matched_skills) / len(job_skills) * 100) if job_skills else 0

            # Step F: Save Analysis record
            analysis = Analysis.objects.create(
                resume=resume,
                job=job,
                match_percentage=round(match_percentage, 1)
            )

            for skill in missing_skills:
                MissingSkill.objects.create(analysis=analysis, skill_name=skill)

            # Step G: ATS Score
            score, grade = calculate_ats_score(match_percentage, len(resume_skills))
            ATSScore.objects.create(analysis=analysis, score=score, grade=grade)

            # Step H: Course recommendations
            for skill in missing_skills:
                if skill in COURSE_SUGGESTIONS:
                    course_name, course_link = COURSE_SUGGESTIONS[skill]
                    Recommendation.objects.create(
                        analysis=analysis,
                        skill_name=skill,
                        course_name=course_name,
                        course_link=course_link
                    )

            return redirect('analysis_result', analysis_id=analysis.id)
    else:
        form = UploadForm()

    return render(request, 'dashboard.html', {'form': form})


@login_required
def analysis_result_view(request, analysis_id):
    analysis = Analysis.objects.get(id=analysis_id, resume__user=request.user)
    ats = ATSScore.objects.get(analysis=analysis)
    missing = MissingSkill.objects.filter(analysis=analysis)
    recommendations = Recommendation.objects.filter(analysis=analysis)
    matched = ExtractedSkill.objects.filter(resume=analysis.resume)

    context = {
        'analysis': analysis,
        'ats': ats,
        'missing': missing,
        'recommendations': recommendations,
        'matched': matched,
    }
    return render(request, 'result.html', context)

@login_required
def history_view(request):
    analyses = Analysis.objects.filter(resume__user=request.user).order_by('-created_at')
    return render(request, 'history.html', {'analyses': analyses})


@login_required
def download_report_view(request, analysis_id):
    analysis = Analysis.objects.get(id=analysis_id, resume__user=request.user)
    ats = ATSScore.objects.get(analysis=analysis)
    missing = MissingSkill.objects.filter(analysis=analysis)
    recommendations = Recommendation.objects.filter(analysis=analysis)
    matched = ExtractedSkill.objects.filter(resume=analysis.resume)

    buffer = generate_report_pdf(analysis, ats, matched, missing, recommendations)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report_{analysis.id}.pdf"'
    return response