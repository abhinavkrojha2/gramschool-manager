from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('school-profile/', views.school_profile_view, name='school_profile'),
    path('reports/', views.reports_view, name='reports'),
    path('backup-db/', views.backup_database_view, name='backup_db'),
    path('language/<str:lang>/', views.switch_language, name='switch_language'),
    path('demo-role/<str:username>/', views.switch_demo_role, name='switch_demo_role'),
]
