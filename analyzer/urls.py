from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('result/<int:analysis_id>/', views.analysis_result_view, name='analysis_result'),
    path('history/', views.history_view, name='history'),
    path('report/<int:analysis_id>/', views.download_report_view, name='download_report'),
]