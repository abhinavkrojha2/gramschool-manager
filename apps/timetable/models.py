from django.db import models

from apps.exams.models import Subject
from apps.students.models import SchoolClass
from apps.teachers.models import Teacher


class TimetableSlot(models.Model):
    """Class-wise timetable period slot (Monday to Saturday)."""

    class DayOfWeek(models.TextChoices):
        MON = 'MON', 'Monday / सोमवार'
        TUE = 'TUE', 'Tuesday / मंगलवार'
        WED = 'WED', 'Wednesday / बुधवार'
        THU = 'THU', 'Thursday / गुरुवार'
        FRI = 'FRI', 'Friday / शुक्रवार'
        SAT = 'SAT', 'Saturday / शनिवार'

    school_class = models.ForeignKey(
        SchoolClass,
        on_delete=models.CASCADE,
        related_name='timetable_slots',
    )
    day_of_week = models.CharField(max_length=3, choices=DayOfWeek.choices)
    period_number = models.PositiveSmallIntegerField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT)
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['school_class__number', 'period_number', 'day_of_week']
        constraints = [
            models.UniqueConstraint(
                fields=['school_class', 'day_of_week', 'period_number'],
                name='unique_class_day_period',
            )
        ]

    def __str__(self) -> str:
        return f"{self.school_class.name_en} - {self.day_of_week} P{self.period_number}: {self.subject.code}"
