from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.students.models import SchoolClass


class Teacher(models.Model):
    """Teacher directory and class assignment record."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='teacher_profile',
    )
    employee_code = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15)
    qualification = models.CharField(max_length=100, blank=True)
    subject_specialization = models.CharField(max_length=100)
    assigned_classes = models.ManyToManyField(
        SchoolClass,
        blank=True,
        related_name='teachers',
    )
    joining_date = models.DateField(default=timezone.localdate)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['employee_code', 'full_name']

    def __str__(self) -> str:
        return f"{self.full_name} ({self.employee_code})"
