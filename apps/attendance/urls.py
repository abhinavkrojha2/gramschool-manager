from django.urls import path

from . import views

app_name = 'attendance'

urlpatterns = [
    path('', views.mark_attendance, name='mark'),
    path('sync/', views.sync_attendance, name='sync'),
    path('report/', views.attendance_report, name='report'),
]
