from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.core.models import User
from apps.exams.models import Exam, ExamMark, Subject
from apps.students.models import Student


class Command(BaseCommand):
    help = 'Seed subjects, 4 annual exams, and sample marks for Exam 1.'

    def handle(self, *args, **options):
        subjects_data = [
            ('HIN', 'Hindi', 'हिन्दी'),
            ('ENG', 'English', 'अंग्रेजी'),
            ('MAT', 'Mathematics', 'गणित'),
            ('SCI', 'Science', 'विज्ञान'),
            ('SST', 'Social Studies', 'सामाजिक विज्ञान'),
            ('SAN', 'Sanskrit / GK', 'संस्कृत / सामान्य ज्ञान'),
        ]
        subjects = []
        for code, en, hi in subjects_data:
            subj, _ = Subject.objects.get_or_create(
                code=code,
                defaults={'name_en': en, 'name_hi': hi, 'max_marks': 100, 'pass_marks': 33},
            )
            subjects.append(subj)

        exams_data = [
            (1, 'First Unit Test', 'प्रथम इकाई परीक्षा', date(2026, 7, 15)),
            (2, 'Half-Yearly Examination', 'अर्धवार्षिक परीक्षा', date(2026, 10, 10)),
            (3, 'Second Unit Test', 'द्वितीय इकाई परीक्षा', date(2026, 12, 18)),
            (4, 'Annual Examination', 'वार्षिक परीक्षा', date(2027, 3, 10)),
        ]
        for num, en, hi, dt in exams_data:
            Exam.objects.get_or_create(
                exam_number=num,
                academic_year='2026-27',
                defaults={'name_en': en, 'name_hi': hi, 'start_date': dt, 'is_published': True},
            )

        exam1 = Exam.objects.get(exam_number=1, academic_year='2026-27')
        principal = User.objects.filter(role=User.Role.PRINCIPAL).first()
        students = Student.objects.filter(is_active=True)[:6]

        created_marks = 0
        for s_idx, student in enumerate(students):
            for subj_idx, subj in enumerate(subjects):
                score = Decimal(62 + ((s_idx * 7 + subj_idx * 5) % 34))
                _, created = ExamMark.objects.get_or_create(
                    exam=exam1,
                    student=student,
                    subject=subj,
                    defaults={'marks_obtained': score, 'entered_by': principal},
                )
                if created:
                    created_marks += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Exams seeded: {Exam.objects.count()} exams, {Subject.objects.count()} subjects, {created_marks} sample marks.'
            )
        )
