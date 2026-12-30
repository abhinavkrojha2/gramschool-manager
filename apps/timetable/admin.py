from django.contrib import admin

from .models import TimetableSlot


@admin.register(TimetableSlot)
class TimetableSlotAdmin(admin.ModelAdmin):
    list_display = ('school_class', 'day_of_week', 'period_number', 'subject', 'teacher')
    list_filter = ('school_class', 'day_of_week')
