from django.contrib import admin

from .models import SchoolClass, Student


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ('number', 'name_en', 'name_hi')
    ordering = ('number',)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('admission_number', 'full_name', 'school_class', 'roll_number', 'phone', 'is_active')
    list_filter = ('school_class', 'gender', 'is_active', 'academic_year')
    search_fields = ('admission_number', 'full_name', 'father_name', 'phone')
