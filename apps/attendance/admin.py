from django.contrib import admin

from .models import AttendanceRecord


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ('date', 'school_class', 'student', 'status', 'marked_by')
    list_filter = ('date', 'school_class', 'status')
    search_fields = ('student__full_name', 'student__admission_number')
