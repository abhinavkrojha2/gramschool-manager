from django.urls import path

from . import views

app_name = 'exams'

urlpatterns = [
    path('', views.exam_list, name='list'),
    path('marks/', views.marks_entry, name='marks_entry'),
    path('<int:exam_id>/results/', views.exam_results, name='results'),
    path('<int:exam_id>/report-card/<int:student_id>/', views.report_card, name='report_card'),
]
