from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.students.models import SchoolClass, Student


MONTH_CHOICES = [
    (1, 'January / जनवरी'),
    (2, 'February / फरवरी'),
    (3, 'March / मार्च'),
    (4, 'April / अप्रैल'),
    (5, 'May / मई'),
    (6, 'June / जून'),
    (7, 'July / जुलाई'),
    (8, 'August / अगस्त'),
    (9, 'September / सितंबर'),
    (10, 'October / अक्टूबर'),
    (11, 'November / नवंबर'),
    (12, 'December / दिसंबर'),
]


class FeeStructure(models.Model):
    """Class-wise monthly tuition fee and separate admission fee."""

    school_class = models.OneToOneField(
        SchoolClass,
        on_delete=models.CASCADE,
        related_name='fee_structure',
    )
    monthly_tuition_fee = models.DecimalField(max_digits=8, decimal_places=2, default=500)
    admission_fee = models.DecimalField(max_digits=8, decimal_places=2, default=1200)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['school_class__number']

    def __str__(self) -> str:
        return f"{self.school_class.name_en} (Monthly: ₹{self.monthly_tuition_fee}, Adm: ₹{self.admission_fee})"


class FeePayment(models.Model):
    """Fee payment and printable receipt record."""

    class FeeType(models.TextChoices):
        MONTHLY = 'MONTHLY', 'Monthly Tuition Fee / मासिक शुल्क'
        ADMISSION = 'ADMISSION', 'Admission Fee / प्रवेश शुल्क'
        OTHER = 'OTHER', 'Other Fee / अन्य शुल्क'

    class PaymentMode(models.TextChoices):
        CASH = 'CASH', 'Cash / नकद'
        UPI = 'UPI', 'UPI / ऑनलाइन'
        BANK = 'BANK', 'Bank / बैंक'

    receipt_number = models.CharField(max_length=30, unique=True)
    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name='fee_payments',
    )
    fee_type = models.CharField(max_length=15, choices=FeeType.choices, default=FeeType.MONTHLY)
    billing_month = models.PositiveSmallIntegerField(choices=MONTH_CHOICES, null=True, blank=True)
    billing_year = models.PositiveSmallIntegerField(default=2026)
    academic_year = models.CharField(max_length=20, default='2026-27')
    amount_paid = models.DecimalField(max_digits=8, decimal_places=2)
    payment_mode = models.CharField(max_length=10, choices=PaymentMode.choices, default=PaymentMode.CASH)
    payment_date = models.DateField(default=timezone.localdate)
    remarks = models.CharField(max_length=150, blank=True)
    collected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='collected_fees',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-payment_date', '-id']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'billing_month', 'billing_year'],
                condition=models.Q(fee_type='MONTHLY'),
                name='unique_monthly_fee_per_student_month',
            )
        ]

    def __str__(self) -> str:
        return f"{self.receipt_number} - {self.student.full_name} (₹{self.amount_paid})"
