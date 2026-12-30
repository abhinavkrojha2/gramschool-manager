import os
from datetime import date, time
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.crypto import get_random_string

from apps.attendance.models import AttendanceRecord
from apps.core.models import SchoolProfile, User
from apps.exams.models import Exam, ExamMark, Subject
from apps.fees.models import FeePayment, FeeStructure
from apps.students.models import SchoolClass, Student
from apps.teachers.models import Teacher
from apps.timetable.models import TimetableSlot
from apps.website.models import Notice


class Command(BaseCommand):
    help = 'Safely and idempotently populate fictional demo data & separate demo accounts (requires --confirm-demo).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm-demo',
            action='store_true',
            help='Explicitly confirm populating fictional demo data into the current database.',
        )
        parser.add_argument('--director-pass', default='', help='Optional password for demo_director')
        parser.add_argument('--principal-pass', default='', help='Optional password for demo_principal')
        parser.add_argument('--teacher-pass', default='', help='Optional password for demo_teacher')
        parser.add_argument('--office-pass', default='', help='Optional password for demo_office')

    def handle(self, *args, **options):
        if not options['confirm_demo']:
            raise CommandError(
                'Refusing to seed demo data without --confirm-demo. '
                'Run: python manage.py setup_demo_environment --confirm-demo'
            )

        profile = SchoolProfile.get_solo()
        today = timezone.localdate()

        # 1. Separate demo accounts with unique, non-shared passwords
        account_specs = [
            ('demo_director', 'Manmohan', 'Ojha', User.Role.DIRECTOR, True, True,
             options['director_pass'] or os.environ.get('DEMO_DIRECTOR_PASS') or get_random_string(12)),
            ('demo_principal', 'Manmohan', 'Ojha', User.Role.PRINCIPAL, True, True,
             options['principal_pass'] or os.environ.get('DEMO_PRINCIPAL_PASS') or get_random_string(12)),
            ('demo_teacher', 'Sunita', 'Devi', User.Role.TEACHER, False, False,
             options['teacher_pass'] or os.environ.get('DEMO_TEACHER_PASS') or get_random_string(12)),
            ('demo_office', 'Amit', 'Kumar', User.Role.OFFICE_STAFF, False, False,
             options['office_pass'] or os.environ.get('DEMO_OFFICE_PASS') or get_random_string(12)),
        ]

        created_passwords = {}
        users_map = {}
        for uname, fname, lname, role, is_staff, is_super, pwd in account_specs:
            user, created = User.objects.get_or_create(
                username=uname,
                defaults={
                    'first_name': fname,
                    'last_name': lname,
                    'role': role,
                    'is_staff': is_staff,
                    'is_superuser': is_super,
                },
            )
            if created:
                user.set_password(pwd)
                user.save()
                created_passwords[uname] = pwd
            users_map[uname] = user

        # 2. 8 Classes (1-8)
        hindi_numerals = ['१', '२', '३', '४', '५', '६', '७', '८']
        classes = []
        for num in range(1, 9):
            cls, _ = SchoolClass.objects.get_or_create(
                number=num,
                defaults={'name_en': f'Class {num}', 'name_hi': f'कक्षा {hindi_numerals[num - 1]}'},
            )
            classes.append(cls)
        class_map = {c.number: c for c in classes}

        # 3. 24 Fictional Students (3 per class)
        fictional_students = [
            ('Aarav Demo', 'Ramesh Demo', 'Sita Demo', 'M'),
            ('Ananya Demo', 'Mahesh Demo', 'Geeta Demo', 'F'),
            ('Rohan Demo', 'Suresh Demo', 'Kavita Demo', 'M'),
            ('Priya Demo', 'Dinesh Demo', 'Meena Demo', 'F'),
            ('Aditya Demo', 'Rajesh Demo', 'Sunita Demo', 'M'),
            ('Neha Demo', 'Vinod Demo', 'Rekha Demo', 'F'),
            ('Vikash Demo', 'Naresh Demo', 'Anita Demo', 'M'),
            ('Kajal Demo', 'Santosh Demo', 'Poonam Demo', 'F'),
            ('Aman Demo', 'Manoj Demo', 'Usha Demo', 'M'),
            ('Ritu Demo', 'Ashok Demo', 'Mamta Demo', 'F'),
            ('Saurabh Demo', 'Pramod Demo', 'Shobha Demo', 'M'),
            ('Komal Demo', 'Harish Demo', 'Babita Demo', 'F'),
            ('Nikhil Demo', 'Birendra Demo', 'Kiran Demo', 'M'),
            ('Pooja Demo', 'Mukesh Demo', 'Renu Demo', 'F'),
            ('Deepak Demo', 'Sanjay Demo', 'Sarita Demo', 'M'),
            ('Soni Demo', 'Kamlesh Demo', 'Lakshmi Demo', 'F'),
            ('Harsh Demo', 'Rakesh Demo', 'Nitu Demo', 'M'),
            ('Muskan Demo', 'Iqbal Demo', 'Rukhsana Demo', 'F'),
            ('Ravi Demo', 'Dilip Demo', 'Savita Demo', 'M'),
            ('Khushi Demo', 'Ajay Demo', 'Priyanka Demo', 'F'),
            ('Manish Demo', 'Umesh Demo', 'Kalyani Demo', 'M'),
            ('Shreya Demo', 'Pankaj Demo', 'Asha Demo', 'F'),
            ('Kunal Demo', 'Arvind Demo', 'Manju Demo', 'M'),
            ('Nandini Demo', 'Subhash Demo', 'Suman Demo', 'F'),
        ]
        students = []
        idx = 0
        for cls in classes:
            for roll in range(1, 4):
                full_name, father, mother, gender = fictional_students[idx]
                idx += 1
                adm_no = f'DEMO-2026-{idx:03d}'
                student, _ = Student.objects.get_or_create(
                    admission_number=adm_no,
                    defaults={
                        'roll_number': roll,
                        'full_name': full_name,
                        'father_name': father,
                        'mother_name': mother,
                        'gender': gender,
                        'date_of_birth': date(2020 - cls.number, (idx % 12) + 1, (idx % 25) + 1),
                        'school_class': cls,
                        'phone': f'900000{idx:04d}',
                        'address': 'Demo Tola, Village Mangalpur Gudaria',
                        'academic_year': profile.current_academic_year,
                        'status': Student.Status.ACTIVE,
                    },
                )
                students.append(student)

        # 4. 15 Fictional Teachers & Class Assignments
        fictional_teachers = [
            ('Sunita Devi (Demo)', 'M.A., B.Ed.', 'Hindi & Sanskrit', [1, 2, 3]),
            ('Rakesh Kumar (Demo)', 'B.Sc., B.Ed.', 'Mathematics', [4, 5, 6]),
            ('Anita Kumari (Demo)', 'B.A., D.El.Ed.', 'English', [1, 2, 4]),
            ('Manoj Yadav (Demo)', 'M.Sc., B.Ed.', 'Science', [6, 7, 8]),
            ('Priyanka Sharma (Demo)', 'B.A., B.Ed.', 'Social Studies', [5, 6, 7]),
            ('Dinesh Prasad (Demo)', 'B.Sc., D.El.Ed.', 'Mathematics', [1, 2, 3]),
            ('Kavita Mishra (Demo)', 'M.A., B.Ed.', 'Hindi', [4, 5, 6]),
            ('Suresh Paswan (Demo)', 'B.A., D.El.Ed.', 'Social Studies', [3, 4]),
            ('Rekha Verma (Demo)', 'B.Sc., B.Ed.', 'Science', [3, 4, 5]),
            ('Tariq Ansari (Demo)', 'M.A., B.Ed.', 'English', [6, 7, 8]),
            ('Poonam Gupta (Demo)', 'B.A., D.El.Ed.', 'General & EVS', [1, 2]),
            ('Ashok Tiwari (Demo)', 'M.A., B.Ed.', 'Sanskrit & Hindi', [7, 8]),
            ('Neha Kumari (Demo)', 'B.Sc., D.El.Ed.', 'Computer & Math', [5, 6, 7, 8]),
            ('Vinod Sah (Demo)', 'B.A., B.Ed.', 'Physical Education', [1, 2, 3, 4]),
            ('Suman Jha (Demo)', 'B.A., D.El.Ed.', 'English & Drawing', [3, 4, 5]),
        ]
        teachers = []
        for t_idx, (t_name, qual, subj, cls_nums) in enumerate(fictional_teachers, start=1):
            code = f'DEMO-T-{t_idx:02d}'
            defaults = {
                'full_name': t_name,
                'phone': f'900100{t_idx:04d}',
                'qualification': qual,
                'subject_specialization': subj,
                'joining_date': date(2023 + (t_idx % 3), (t_idx % 12) + 1, 1),
            }
            if t_idx == 1 and not hasattr(users_map['demo_teacher'], 'teacher_profile'):
                defaults['user'] = users_map['demo_teacher']
            teacher, created = Teacher.objects.get_or_create(employee_code=code, defaults=defaults)
            if created:
                teacher.assigned_classes.set([class_map[n] for n in cls_nums if n in class_map])
            teachers.append(teacher)

        # 5. Sample Attendance Records (Today, Classes 1-2)
        statuses = [AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.ABSENT]
        for s_idx, student in enumerate(students[:6]):
            AttendanceRecord.objects.get_or_create(
                student=student,
                date=today,
                defaults={
                    'school_class': student.school_class,
                    'status': statuses[s_idx % 3],
                    'marked_by': users_map['demo_teacher'],
                },
            )

        # 6. Sample Fee Structures (Classes 1-8)
        for cls in classes:
            FeeStructure.objects.get_or_create(
                school_class=cls,
                defaults={
                    'monthly_tuition_fee': Decimal('500.00') + (cls.number - 1) * Decimal('50.00'),
                    'admission_fee': Decimal('1200.00') + (cls.number - 1) * Decimal('100.00'),
                },
            )

        # 7. Sample Fee Payments (first 3 students paid, remaining students stay pending)
        sample_payments = [
            ('DEMO-REC-0001', students[0], FeePayment.FeeType.ADMISSION, None, Decimal('1200.00')),
            ('DEMO-REC-0002', students[0], FeePayment.FeeType.MONTHLY, today.month, Decimal('500.00')),
            ('DEMO-REC-0003', students[1], FeePayment.FeeType.MONTHLY, today.month, Decimal('500.00')),
        ]
        for rec_no, stu, f_type, b_month, amt in sample_payments:
            FeePayment.objects.get_or_create(
                receipt_number=rec_no,
                defaults={
                    'student': stu,
                    'fee_type': f_type,
                    'billing_month': b_month,
                    'billing_year': today.year,
                    'academic_year': profile.current_academic_year,
                    'amount_paid': amt,
                    'payment_mode': FeePayment.PaymentMode.CASH,
                    'payment_date': today,
                    'collected_by': users_map['demo_office'],
                },
            )

        # 8. 4 Examinations, Subjects & Sample Marks
        subjects = []
        for code, en, hi in [
            ('HIN', 'Hindi', 'हिन्दी'),
            ('ENG', 'English', 'अंग्रेजी'),
            ('MAT', 'Mathematics', 'गणित'),
            ('SCI', 'Science', 'विज्ञान'),
            ('SST', 'Social Studies', 'सामाजिक विज्ञान'),
            ('SAN', 'Sanskrit / GK', 'संस्कृत / सामान्य ज्ञान'),
        ]:
            subj, _ = Subject.objects.get_or_create(
                code=code, defaults={'name_en': en, 'name_hi': hi, 'max_marks': 100, 'pass_marks': 33}
            )
            subjects.append(subj)

        for num, en, hi, dt in [
            (1, 'First Unit Test', 'प्रथम इकाई परीक्षा', date(2026, 7, 15)),
            (2, 'Half-Yearly Examination', 'अर्धवार्षिक परीक्षा', date(2026, 10, 10)),
            (3, 'Second Unit Test', 'द्वितीय इकाई परीक्षा', date(2026, 12, 18)),
            (4, 'Annual Examination', 'वार्षिक परीक्षा', date(2027, 3, 10)),
        ]:
            Exam.objects.get_or_create(
                exam_number=num,
                academic_year=profile.current_academic_year,
                defaults={'name_en': en, 'name_hi': hi, 'start_date': dt, 'is_published': True},
            )

        exam1 = Exam.objects.get(exam_number=1, academic_year=profile.current_academic_year)
        for s_idx, stu in enumerate(students[:6]):
            for sub_idx, subj in enumerate(subjects):
                ExamMark.objects.get_or_create(
                    exam=exam1,
                    student=stu,
                    subject=subj,
                    defaults={
                        'marks_obtained': Decimal(60 + ((s_idx * 7 + sub_idx * 5) % 36)),
                        'entered_by': users_map['demo_teacher'],
                    },
                )

        # 9. Sample Timetable (Mon-Sat, Periods 1-6)
        period_times = [
            (1, time(9, 0), time(9, 45)),
            (2, time(9, 45), time(10, 30)),
            (3, time(10, 30), time(11, 15)),
            (4, time(11, 30), time(12, 15)),
            (5, time(12, 15), time(13, 0)),
            (6, time(13, 0), time(13, 45)),
        ]
        for c_idx, cls in enumerate(classes):
            for d_idx, (day_code, _) in enumerate(TimetableSlot.DayOfWeek.choices):
                for p_num, s_t, e_t in period_times:
                    TimetableSlot.objects.get_or_create(
                        school_class=cls,
                        day_of_week=day_code,
                        period_number=p_num,
                        defaults={
                            'start_time': s_t,
                            'end_time': e_t,
                            'subject': subjects[(c_idx + d_idx + p_num) % len(subjects)],
                            'teacher': teachers[(c_idx + p_num) % len(teachers)],
                        },
                    )

        # 10. Sample School Notices
        for title, title_hi, cat, content, pinned in [
            (
                'Admissions Open for Classes 1 to 8',
                'कक्षा 1 से 8 में प्रवेश प्रारंभ',
                Notice.Category.ADMISSION,
                'Parents may visit the school office or submit an online inquiry.',
                True,
            ),
            (
                'First Unit Test Schedule Published',
                'प्रथम इकाई परीक्षा समय-सारणी जारी',
                Notice.Category.EXAM,
                'All students must check their class timetable and prepare accordingly.',
                False,
            ),
            (
                'Parent-Teacher Meeting Notice',
                'अभिभावक-शिक्षक बैठक सूचना',
                Notice.Category.GENERAL,
                'Parents are invited to review attendance and academic progress.',
                False,
            ),
        ]:
            Notice.objects.get_or_create(
                title=title,
                defaults={
                    'title_hi': title_hi,
                    'category': cat,
                    'content': content,
                    'published_date': today,
                    'is_pinned': pinned,
                    'is_published': True,
                },
            )

        self.stdout.write(self.style.SUCCESS('Demo environment ready (idempotent).'))
        if created_passwords:
            self.stdout.write('Created demo accounts (save these local demo credentials):')
            for uname, pwd in created_passwords.items():
                self.stdout.write(f'  - {uname}: {pwd}')
