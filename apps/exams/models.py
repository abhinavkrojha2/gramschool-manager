from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.students.models import Student


class Subject(models.Model):
    """School subject taught across Classes 1–8."""

    code = models.CharField(max_length=15, unique=True)
    name_en = models.CharField(max_length=100)
    name_hi = models.CharField(max_length=100)
    max_marks = models.PositiveSmallIntegerField(default=100)
    pass_marks = models.PositiveSmallIntegerField(default=33)

    class Meta:
        ordering = ['id']

    def __str__(self) -> str:
        return f"{self.name_en} ({self.code})"


class Exam(models.Model):
    """4 exams per academic year."""

    exam_number = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(4)]
    )
    name_en = models.CharField(max_length=100)
    name_hi = models.CharField(max_length=100)
    academic_year = models.CharField(max_length=20, default='2026-27')
    start_date = models.DateField(null=True, blank=True)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['academic_year', 'exam_number']
        constraints = [
            models.UniqueConstraint(
                fields=['exam_number', 'academic_year'],
                name='unique_exam_number_per_year',
            )
        ]

    def __str__(self) -> str:
        return f"{self.name_en} ({self.academic_year})"


class ExamMark(models.Model):
    """Subject-wise marks for a student in an exam."""

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='marks')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='exam_marks')
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name='exam_marks')
    marks_obtained = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    entered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='entered_marks',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['student__roll_number', 'subject__id']
        constraints = [
            models.UniqueConstraint(
                fields=['exam', 'student', 'subject'],
                name='unique_mark_per_exam_student_subject',
            )
        ]

    def __str__(self) -> str:
        return f"{self.student.full_name} - {self.exam.name_en} - {self.subject.code}: {self.marks_obtained}"
