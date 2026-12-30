from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.core.models import User
from apps.fees.models import FeePayment, FeeStructure
from apps.students.models import SchoolClass, Student


class Command(BaseCommand):
    help = 'Seed class-wise fee structure (Classes 1-8) and dummy fee receipts.'

    def handle(self, *args, **options):
        for cls in SchoolClass.objects.order_by('number'):
            monthly = Decimal('500.00') + (cls.number - 1) * Decimal('50.00')
            admission = Decimal('1200.00') + (cls.number - 1) * Decimal('100.00')
            FeeStructure.objects.get_or_create(
                school_class=cls,
                defaults={
                    'monthly_tuition_fee': monthly,
                    'admission_fee': admission,
                },
            )
        self.stdout.write(self.style.SUCCESS('FeeStructure seeded for Classes 1 to 8.'))

        office_user = User.objects.filter(role=User.Role.OFFICE_STAFF).first()
        students = list(Student.objects.filter(is_active=True).select_related('school_class')[:3])
        today = timezone.localdate()

        sample_data = [
            ('USPS-REC-2026-0001', FeePayment.FeeType.ADMISSION, None, Decimal('1200.00'), 'CASH'),
            ('USPS-REC-2026-0002', FeePayment.FeeType.MONTHLY, today.month, Decimal('500.00'), 'CASH'),
            ('USPS-REC-2026-0003', FeePayment.FeeType.MONTHLY, today.month, Decimal('500.00'), 'UPI'),
        ]

        created_count = 0
        for idx, student in enumerate(students):
            rec_no, f_type, b_month, amt, mode = sample_data[idx]
            _, created = FeePayment.objects.get_or_create(
                receipt_number=rec_no,
                defaults={
                    'student': student,
                    'fee_type': f_type,
                    'billing_month': b_month,
                    'billing_year': today.year,
                    'amount_paid': amt,
                    'payment_mode': mode,
                    'payment_date': today,
                    'collected_by': office_user,
                },
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f'Dummy fee receipts seeded: {created_count} created (total {FeePayment.objects.count()}).')
        )
