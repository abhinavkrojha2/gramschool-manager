from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model supporting Principal, Teacher, and Office Staff roles."""

    class Role(models.TextChoices):
        DIRECTOR = 'DIRECTOR', 'Director / निदेशक'
        PRINCIPAL = 'PRINCIPAL', 'Principal / प्रधानाचार्य'
        TEACHER = 'TEACHER', 'Teacher / शिक्षक'
        OFFICE_STAFF = 'OFFICE_STAFF', 'Office Staff / कार्यालय कर्मचारी'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.TEACHER,
    )
    phone = models.CharField(max_length=15, blank=True)

    @property
    def is_director(self) -> bool:
        return self.role == self.Role.DIRECTOR or self.is_superuser

    @property
    def is_principal(self) -> bool:
        return self.role in (self.Role.PRINCIPAL, self.Role.DIRECTOR) or self.is_superuser

    @property
    def is_teacher(self) -> bool:
        return self.role == self.Role.TEACHER

    @property
    def is_office_staff(self) -> bool:
        return self.role == self.Role.OFFICE_STAFF

    def __str__(self) -> str:
        full_name = self.get_full_name() or self.username
        return f"{full_name} ({self.get_role_display()})"


class SchoolProfile(models.Model):
    """Singleton-style configuration for the school."""

    name = models.CharField(max_length=200, default='U S Public School')
    name_hi = models.CharField(max_length=200, default='यू एस पब्लिक स्कूल')
    director_name = models.CharField(max_length=150, default='Mr. Manmohan Ojha')
    director_name_hi = models.CharField(max_length=150, default='श्री मनमोहन ओझा')
    principal_name = models.CharField(max_length=150, default='Mr. Manmohan Ojha')
    principal_name_hi = models.CharField(max_length=150, default='श्री मनमोहन ओझा')
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    office_hours = models.CharField(max_length=100, blank=True)
    pass_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=33.00)
    address = models.TextField(
        default='Village Mangalpur Gudaria, Block Nautan, District West Champaran, Bihar, India'
    )
    address_hi = models.TextField(
        default='ग्राम मंगलपुर गुदरिया, प्रखंड नौतन, जिला पश्चिम चंपारण, बिहार, भारत'
    )
    pin_code = models.CharField(max_length=10, default='845438')
    school_type = models.CharField(max_length=50, default='Private')
    medium = models.CharField(max_length=100, default='Hindi and English')
    class_from = models.PositiveSmallIntegerField(default=1)
    class_to = models.PositiveSmallIntegerField(default=8)
    has_sections = models.BooleanField(default=False)
    approx_students = models.PositiveIntegerField(default=200)
    total_teachers = models.PositiveIntegerField(default=15)
    exams_per_year = models.PositiveSmallIntegerField(default=4)
    current_academic_year = models.CharField(max_length=20, default='2026-27')
    logo = models.FileField(upload_to='school/', blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'School Profile'
        verbose_name_plural = 'School Profile'

    def __str__(self) -> str:
        return self.name

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create()
        return obj
