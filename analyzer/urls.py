from django.urls import path
from . import views

app_name = 'analyzer'

urlpatterns = [
    # Home
    path('', views.home, name='home'),
    
    # Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # User Profile
    path('profile/', views.profile_view, name='profile'),
    
    # Main functionality
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('analysis/<uuid:analysis_id>/', views.analysis_result_view, name='analysis_result'),
    path('history/', views.history_view, name='history'),
    
    # Report generation
    path('report/<uuid:analysis_id>/', views.download_report_view, name='download_report'),
    
    # Delete analysis
    path('delete/<uuid:analysis_id>/', views.delete_analysis_view, name='delete_analysis'),
    
    # API endpoints
    path('api/stats/', views.api_analysis_stats, name='api_stats'),
]
