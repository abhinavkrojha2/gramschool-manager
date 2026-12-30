from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.students.models import SchoolClass, Student


class AttendanceRecord(models.Model):
    """Daily student attendance record (one entry per student per date)."""

    class Status(models.TextChoices):
        PRESENT = 'P', 'Present / उपस्थित'
        ABSENT = 'A', 'Absent / अनुपस्थित'
        LEAVE = 'L', 'Leave / अवकाश'

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='attendance_records',
    )
    school_class = models.ForeignKey(
        SchoolClass,
        on_delete=models.PROTECT,
        related_name='attendance_records',
    )
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=1, choices=Status.choices, default=Status.PRESENT)
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='marked_attendance',
    )
    remarks = models.CharField(max_length=150, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', 'school_class__number', 'student__roll_number']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'date'],
                name='unique_student_attendance_per_date',
            )
        ]

    def __str__(self) -> str:
        return f"{self.student.full_name} - {self.date} ({self.status})"
