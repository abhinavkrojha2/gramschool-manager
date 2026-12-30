from django.contrib import admin

from .models import Exam, ExamMark, Subject


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('code', 'name_en', 'name_hi', 'max_marks', 'pass_marks')


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('exam_number', 'name_en', 'academic_year', 'start_date', 'is_published')
    list_filter = ('academic_year', 'is_published')


@admin.register(ExamMark)
class ExamMarkAdmin(admin.ModelAdmin):
    list_display = ('exam', 'student', 'subject', 'marks_obtained', 'entered_by')
    list_filter = ('exam', 'subject', 'student__school_class')
    search_fields = ('student__full_name', 'student__admission_number')
