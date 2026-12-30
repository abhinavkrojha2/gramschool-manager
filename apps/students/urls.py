from django.urls import path

from . import views

app_name = 'students'

urlpatterns = [
    path('', views.student_list, name='list'),
    path('admit/', views.student_admit, name='admit'),
    path('promote/', views.student_promote, name='promote'),
    path('export-csv/', views.student_export_csv, name='export_csv'),
    path('<int:pk>/', views.student_detail, name='detail'),
    path('<int:pk>/edit/', views.student_edit, name='edit'),
]
