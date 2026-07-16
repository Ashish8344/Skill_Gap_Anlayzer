"""
Enhanced Django forms with comprehensive validation and error handling.
"""

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.core.exceptions import ValidationError
from .models import Resume, JobDescription, UserProfile
import mimetypes


class CustomUserCreationForm(UserCreationForm):
    """
    Enhanced user registration form with email and additional fields.
    """
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email Address',
            'aria-label': 'Email Address',
        }),
        help_text='Enter a valid email address'
    )
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username',
            'aria-label': 'Username',
        }),
        help_text='150 characters or fewer. Letters, digits and @/./+/-/_ only.'
    )
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password',
            'aria-label': 'Password',
        }),
        help_text='Your password must be at least 8 characters long.'
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm Password',
            'aria-label': 'Confirm Password',
        })
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def clean_email(self):
        """Validate email uniqueness"""
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError('This email address is already registered.')
        return email

    def clean_username(self):
        """Validate username"""
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError('This username is already taken.')
        return username

    def clean_password2(self):
        """Validate password confirmation"""
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise ValidationError('Passwords do not match.')
        return password2


class CustomUserChangeForm(UserChangeForm):
    """
    Enhanced user profile update form.
    """
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email Address',
        })
    )
    first_name = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'First Name',
        })
    )
    last_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Last Name',
        })
    )

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name')

    def clean_email(self):
        """Validate email uniqueness excluding current user"""
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError('This email address is already in use.')
        return email


class UserProfileForm(forms.ModelForm):
    """
    Form for user profile management.
    """
    class Meta:
        model = UserProfile
        fields = ('bio', 'phone', 'location')
        widgets = {
            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Tell us about yourself',
                'rows': 4,
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Phone Number',
                'type': 'tel',
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'City, Country',
            }),
        }

    def clean_phone(self):
        """Validate phone number format"""
        phone = self.cleaned_data.get('phone')
        if phone:
            # Remove common separators
            cleaned_phone = ''.join(c for c in phone if c.isdigit() or c == '+')
            if len(cleaned_phone) < 10:
                raise ValidationError('Please enter a valid phone number.')
        return phone


class ResumeUploadForm(forms.Form):
    """
    Enhanced resume upload form with validation.
    """
    ALLOWED_EXTENSIONS = ['pdf', 'docx', 'doc', 'txt']
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

    resume_file = forms.FileField(
        label='Upload Resume',
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,.docx,.doc,.txt',
            'aria-label': 'Resume File',
        }),
        help_text='Supported formats: PDF, DOCX, DOC, TXT (Max 10MB)'
    )
    resume_title = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Resume Title (Optional)',
            'aria-label': 'Resume Title',
        }),
        help_text='Give your resume a memorable title'
    )

    def clean_resume_file(self):
        """Validate resume file"""
        resume_file = self.cleaned_data.get('resume_file')
        if resume_file:
            # Check file size
            if resume_file.size > self.MAX_FILE_SIZE:
                raise ValidationError(f'File size exceeds maximum allowed size of 10MB.')
            
            # Check file extension
            filename = resume_file.name.lower()
            ext = filename.split('.')[-1]
            if ext not in self.ALLOWED_EXTENSIONS:
                raise ValidationError(
                    f'Invalid file format. Allowed formats: {', '.join(self.ALLOWED_EXTENSIONS).upper()}'
                )
        return resume_file


class JobDescriptionForm(forms.Form):
    """
    Enhanced job description form with validation.
    """
    MIN_LENGTH = 100
    MAX_LENGTH = 20000

    job_title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Job Title (e.g., Senior Python Developer)',
            'aria-label': 'Job Title',
        }),
        help_text='Enter the job title you are applying for'
    )
    company_name = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Company Name (Optional)',
            'aria-label': 'Company Name',
        })
    )
    job_description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Paste the complete job description here...',
            'rows': 10,
            'aria-label': 'Job Description',
        }),
        help_text=f'Minimum {MIN_LENGTH} characters required'
    )

    def clean_job_title(self):
        """Validate job title"""
        job_title = self.cleaned_data.get('job_title')
        if job_title and len(job_title.strip()) < 3:
            raise ValidationError('Job title must be at least 3 characters long.')
        return job_title

    def clean_job_description(self):
        """Validate job description"""
        job_description = self.cleaned_data.get('job_description')
        if job_description:
            desc_length = len(job_description.strip())
            if desc_length < self.MIN_LENGTH:
                raise ValidationError(
                    f'Job description must be at least {self.MIN_LENGTH} characters long. '
                    f'Current: {desc_length} characters.'
                )
            if desc_length > self.MAX_LENGTH:
                raise ValidationError(
                    f'Job description exceeds maximum length of {self.MAX_LENGTH} characters.'
                )
        return job_description


class AnalysisFilterForm(forms.Form):
    """
    Form for filtering analyses in history.
    """
    SORT_CHOICES = [
        ('-created_at', 'Newest First'),
        ('created_at', 'Oldest First'),
        ('-match_percentage', 'Best Match First'),
        ('match_percentage', 'Worst Match First'),
    ]

    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by job title...',
            'aria-label': 'Search',
        })
    )
    min_match = forms.IntegerField(
        required=False,
        min_value=0,
        max_value=100,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Minimum Match %',
            'aria-label': 'Minimum Match Percentage',
        })
    )
    sort_by = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        initial='-created_at',
        widget=forms.Select(attrs={
            'class': 'form-control',
            'aria-label': 'Sort By',
        })
    )
