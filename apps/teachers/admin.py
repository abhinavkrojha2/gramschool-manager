from django.contrib import admin

from .models import Teacher


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('employee_code', 'full_name', 'subject_specialization', 'phone', 'is_active')
    list_filter = ('is_active', 'assigned_classes')
    search_fields = ('employee_code', 'full_name', 'subject_specialization', 'phone')
    filter_horizontal = ('assigned_classes',)
