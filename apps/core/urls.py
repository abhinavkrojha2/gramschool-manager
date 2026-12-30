from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('demo-login/', views.demo_portal_login, name='demo_login'),
    path('logout/', views.logout_view, name='logout'),
    path('school-profile/', views.school_profile_view, name='school_profile'),
    path('school-profile/edit/', views.school_profile_edit, name='school_profile_edit'),
    path('notices/', views.notice_manage_list, name='notice_list'),
    path('notices/add/', views.notice_create, name='notice_add'),
    path('notices/<int:pk>/toggle/', views.notice_toggle_publish, name='notice_toggle'),
    path('reports/', views.reports_view, name='reports'),
    path('backup-db/', views.backup_database_view, name='backup_db'),
    path('language/<str:lang>/', views.switch_language, name='switch_language'),
    path('demo-role/', views.switch_demo_role, name='switch_demo_role'),
]
