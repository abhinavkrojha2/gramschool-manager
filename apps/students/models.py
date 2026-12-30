from django.db import models
from django.utils import timezone


class SchoolClass(models.Model):
    """Classes 1 to 8 (no separate sections)."""

    number = models.PositiveSmallIntegerField(unique=True)
    name_en = models.CharField(max_length=30)
    name_hi = models.CharField(max_length=30)

    class Meta:
        ordering = ['number']
        verbose_name = 'Class'
        verbose_name_plural = 'Classes'

    def __str__(self) -> str:
        return self.name_en


class Student(models.Model):
    """Student admission and profile record."""

    class Gender(models.TextChoices):
        MALE = 'M', 'Boy / छात्र'
        FEMALE = 'F', 'Girl / छात्रा'
        OTHER = 'O', 'Other / अन्य'

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active / सक्रिय'
        TRANSFERRED = 'TRANSFERRED', 'Transferred / स्थानांतरित'
        PASSED_OUT = 'PASSED_OUT', 'Passed Out / उत्तीर्ण'

    admission_number = models.CharField(max_length=30, unique=True)
    roll_number = models.PositiveSmallIntegerField()
    full_name = models.CharField(max_length=150)
    father_name = models.CharField(max_length=150)
    mother_name = models.CharField(max_length=150, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, choices=Gender.choices, default=Gender.MALE)
    school_class = models.ForeignKey(
        SchoolClass,
        on_delete=models.PROTECT,
        related_name='students',
    )
    admission_date = models.DateField(default=timezone.localdate)
    academic_year = models.CharField(max_length=20, default='2026-27')
    phone = models.CharField(max_length=15)
    address = models.TextField(blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ACTIVE)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.is_active = self.status == self.Status.ACTIVE
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['school_class__number', 'roll_number', 'full_name']
        constraints = [
            models.UniqueConstraint(
                fields=['school_class', 'roll_number', 'academic_year'],
                condition=models.Q(is_active=True),
                name='unique_active_roll_per_class_year',
            )
        ]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.admission_number})"
