import os
from datetime import date, time, timedelta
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
from apps.website.models import AdmissionInquiry, GalleryItem, Notice, WebsiteSettings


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

        # Fill clean demo contact info only if currently blank
        profile_updated = False
        if not profile.phone:
            profile.phone = '+91 90000 00000 (Demo)'
            profile_updated = True
        if not profile.email:
            profile.email = 'demo@uspublicschool.example'
            profile_updated = True
        if not profile.office_hours:
            profile.office_hours = 'Mon – Sat, 8:00 AM – 2:00 PM (Demo)'
            profile_updated = True
        if profile_updated:
            profile.save()

        ws = WebsiteSettings.get_solo()
        ws_updated = False
        if not ws.about_history or ws.about_history.startswith('[Editable'):
            ws.about_history = (
                'Demo Overview: U S Public School serves families in Village Mangalpur Gudaria and Block Nautan '
                'with structured primary and middle school education for Classes 1 to 8.'
            )
            ws_updated = True
        if not ws.about_history_hi or ws.about_history_hi.startswith('['):
            ws.about_history_hi = (
                'डेमो परिचय: यू एस पब्लिक स्कूल ग्राम मंगलपुर गुदरिया एवं प्रखंड नौतन के छात्रों को '
                'कक्षा 1 से 8 तक सुव्यवस्थित प्रारंभिक एवं माध्यमिक शिक्षा प्रदान करता है।'
            )
            ws_updated = True
        if ws_updated:
            ws.save()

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

        # 3. 40 Fictional Students (5 per class across Classes 1 to 8)
        fictional_students = [
            ('Aarav Demo', 'Ramesh Demo', 'Sita Demo', 'M'),
            ('Ananya Demo', 'Mahesh Demo', 'Geeta Demo', 'F'),
            ('Rohan Demo', 'Suresh Demo', 'Kavita Demo', 'M'),
            ('Priya Demo', 'Dinesh Demo', 'Meena Demo', 'F'),
            ('Vivek Demo', 'Prakash Demo', 'Savita Demo', 'M'),
            ('Aditya Demo', 'Rajesh Demo', 'Sunita Demo', 'M'),
            ('Neha Demo', 'Vinod Demo', 'Rekha Demo', 'F'),
            ('Vikash Demo', 'Naresh Demo', 'Anita Demo', 'M'),
            ('Kajal Demo', 'Santosh Demo', 'Poonam Demo', 'F'),
            ('Gaurav Demo', 'Sudhir Demo', 'Rani Demo', 'M'),
            ('Aman Demo', 'Manoj Demo', 'Usha Demo', 'M'),
            ('Ritu Demo', 'Ashok Demo', 'Mamta Demo', 'F'),
            ('Saurabh Demo', 'Pramod Demo', 'Shobha Demo', 'M'),
            ('Komal Demo', 'Harish Demo', 'Babita Demo', 'F'),
            ('Tarun Demo', 'Chandan Demo', 'Radha Demo', 'M'),
            ('Nikhil Demo', 'Birendra Demo', 'Kiran Demo', 'M'),
            ('Pooja Demo', 'Mukesh Demo', 'Renu Demo', 'F'),
            ('Deepak Demo', 'Sanjay Demo', 'Sarita Demo', 'M'),
            ('Soni Demo', 'Kamlesh Demo', 'Lakshmi Demo', 'F'),
            ('Piyush Demo', 'Nitin Demo', 'Kanti Demo', 'M'),
            ('Harsh Demo', 'Rakesh Demo', 'Nitu Demo', 'M'),
            ('Muskan Demo', 'Iqbal Demo', 'Rukhsana Demo', 'F'),
            ('Ravi Demo', 'Dilip Demo', 'Savita Demo', 'M'),
            ('Khushi Demo', 'Ajay Demo', 'Priyanka Demo', 'F'),
            ('Ayush Demo', 'Girish Demo', 'Mala Demo', 'M'),
            ('Manish Demo', 'Umesh Demo', 'Kalyani Demo', 'M'),
            ('Shreya Demo', 'Pankaj Demo', 'Asha Demo', 'F'),
            ('Kunal Demo', 'Arvind Demo', 'Manju Demo', 'M'),
            ('Nandini Demo', 'Subhash Demo', 'Suman Demo', 'F'),
            ('Ritik Demo', 'Lalit Demo', 'Shilpa Demo', 'M'),
            ('Sahil Demo', 'Jitendra Demo', 'Meera Demo', 'M'),
            ('Aarti Demo', 'Babu Demo', 'Gita Demo', 'F'),
            ('Sumit Demo', 'Vimal Demo', 'Ragini Demo', 'M'),
            ('Payal Demo', 'Mohan Demo', 'Pushpa Demo', 'F'),
            ('Ankit Demo', 'Ranjit Demo', 'Sudha Demo', 'M'),
            ('Divya Demo', 'Harendra Demo', 'Kusum Demo', 'F'),
            ('Rahul Demo', 'Satish Demo', 'Indu Demo', 'M'),
            ('Swati Demo', 'Raghav Demo', 'Veena Demo', 'F'),
            ('Pankaj Demo', 'Shekhar Demo', 'Madhu Demo', 'M'),
            ('Tanu Demo', 'Devendra Demo', 'Nirmala Demo', 'F'),
        ]
        students = []
        idx = 0
        for cls in classes:
            for roll in range(1, 6):
                full_name, father, mother, gender = fictional_students[idx]
                idx += 1
                adm_no = f'DEMO-2026-{idx:03d}'
                student = Student.objects.filter(admission_number=adm_no).first()
                if student is None:
                    used_rolls = set(
                        Student.objects.filter(
                            school_class=cls,
                            academic_year=profile.current_academic_year,
                            is_active=True,
                        ).values_list('roll_number', flat=True)
                    )
                    free_roll = roll
                    while free_roll in used_rolls:
                        free_roll += 1
                    student = Student.objects.create(
                        admission_number=adm_no,
                        roll_number=free_roll,
                        full_name=full_name,
                        father_name=father,
                        mother_name=mother,
                        gender=gender,
                        date_of_birth=date(2020 - cls.number, (idx % 12) + 1, (idx % 25) + 1),
                        school_class=cls,
                        phone=f'900000{idx:04d}',
                        address='Demo Tola, Village Mangalpur Gudaria',
                        academic_year=profile.current_academic_year,
                        status=Student.Status.ACTIVE,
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
            elif t_idx == 1 and teacher.user is None and not hasattr(users_map['demo_teacher'], 'teacher_profile'):
                teacher.user = users_map['demo_teacher']
                teacher.save(update_fields=['user'])
            teachers.append(teacher)

        # 5. Sample Attendance Records (Today & previous 2 days across Classes 1-8)
        statuses = [
            AttendanceRecord.Status.PRESENT,
            AttendanceRecord.Status.PRESENT,
            AttendanceRecord.Status.PRESENT,
            AttendanceRecord.Status.ABSENT,
            AttendanceRecord.Status.LEAVE,
        ]
        for day_offset in range(3):
            att_date = today - timedelta(days=day_offset)
            for s_idx, student in enumerate(students):
                AttendanceRecord.objects.get_or_create(
                    student=student,
                    date=att_date,
                    defaults={
                        'school_class': student.school_class,
                        'status': statuses[(s_idx + day_offset) % len(statuses)],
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

        # 7. Sample Fee Payments across Classes (leaving remaining students with pending dues)
        sample_payments = [
            ('DEMO-REC-0001', students[0], FeePayment.FeeType.ADMISSION, None, Decimal('1200.00')),
            ('DEMO-REC-0002', students[0], FeePayment.FeeType.MONTHLY, today.month, Decimal('500.00')),
            ('DEMO-REC-0003', students[1], FeePayment.FeeType.MONTHLY, today.month, Decimal('500.00')),
            ('DEMO-REC-0004', students[5], FeePayment.FeeType.ADMISSION, None, Decimal('1300.00')),
            ('DEMO-REC-0005', students[5], FeePayment.FeeType.MONTHLY, today.month, Decimal('550.00')),
            ('DEMO-REC-0006', students[10], FeePayment.FeeType.MONTHLY, today.month, Decimal('600.00')),
            ('DEMO-REC-0007', students[15], FeePayment.FeeType.MONTHLY, today.month, Decimal('650.00')),
            ('DEMO-REC-0008', students[20], FeePayment.FeeType.ADMISSION, None, Decimal('1600.00')),
            ('DEMO-REC-0009', students[25], FeePayment.FeeType.MONTHLY, today.month, Decimal('750.00')),
            ('DEMO-REC-0010', students[35], FeePayment.FeeType.MONTHLY, today.month, Decimal('850.00')),
            ('DEMO-REC-0004', students[5], FeePayment.FeeType.ADMISSION, None, Decimal('1300.00')),
            ('DEMO-REC-0005', students[5], FeePayment.FeeType.MONTHLY, today.month, Decimal('550.00')),
            ('DEMO-REC-0006', students[10], FeePayment.FeeType.MONTHLY, today.month, Decimal('600.00')),
            ('DEMO-REC-0007', students[15], FeePayment.FeeType.MONTHLY, today.month, Decimal('650.00')),
            ('DEMO-REC-0008', students[20], FeePayment.FeeType.ADMISSION, None, Decimal('1600.00')),
            ('DEMO-REC-0009', students[25], FeePayment.FeeType.MONTHLY, today.month, Decimal('750.00')),
            ('DEMO-REC-0010', students[35], FeePayment.FeeType.MONTHLY, today.month, Decimal('850.00')),
        ]
        for rec_no, stu, f_type, b_month, amt in sample_payments:
            if FeePayment.objects.filter(receipt_number=rec_no).exists():
                continue
            if (
                f_type == FeePayment.FeeType.MONTHLY
                and FeePayment.objects.filter(
                    student=stu,
                    fee_type=FeePayment.FeeType.MONTHLY,
                    billing_month=b_month,
                    billing_year=today.year,
                ).exists()
            ):
                continue
            FeePayment.objects.create(
                receipt_number=rec_no,
                student=stu,
                fee_type=f_type,
                billing_month=b_month,
                billing_year=today.year,
                academic_year=profile.current_academic_year,
                amount_paid=amt,
                payment_mode=FeePayment.PaymentMode.CASH,
                payment_date=today,
                collected_by=users_map['demo_office'],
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
        exam2 = Exam.objects.get(exam_number=2, academic_year=profile.current_academic_year)
        for ex_idx, ex in enumerate((exam1, exam2)):
            for s_idx, stu in enumerate(students[:12]):
                for sub_idx, subj in enumerate(subjects):
                    ExamMark.objects.get_or_create(
                        exam=ex,
                        student=stu,
                        subject=subj,
                        defaults={
                            'marks_obtained': Decimal(58 + ((s_idx * 7 + sub_idx * 5 + ex_idx * 4) % 38)),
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

        # 10. Sample Bilingual School Notices
        demo_notices = [
            (
                'Admissions Open for Classes 1 to 8 (Demo)',
                'कक्षा 1 से 8 में प्रवेश प्रारंभ (डेमो)',
                Notice.Category.ADMISSION,
                'Parents may visit the school office between 8:00 AM and 2:00 PM or submit an online admission inquiry.',
                'अभिभावक सुबह 8:00 से दोपहर 2:00 बजे तक कार्यालय में संपर्क कर सकते हैं या ऑनलाइन पूछताछ फॉर्म भर सकते हैं।',
                True,
            ),
            (
                'First Unit Test Schedule Published (Demo)',
                'प्रथम इकाई परीक्षा समय-सारणी जारी (डेमो)',
                Notice.Category.EXAM,
                'All students in Classes 1 to 8 should check their class timetable and prepare for the upcoming First Unit Test.',
                'कक्षा 1 से 8 के सभी छात्र अपनी समय-सारणी देखें और आगामी प्रथम इकाई परीक्षा की तैयारी करें।',
                False,
            ),
            (
                'Parent-Teacher Meeting Notice (Demo)',
                'अभिभावक-शिक्षक बैठक सूचना (डेमो)',
                Notice.Category.GENERAL,
                'Parents are invited on Saturday at 10:30 AM to review student attendance and academic progress.',
                'छात्रों की उपस्थिति एवं शैक्षणिक प्रगति की समीक्षा हेतु शनिवार सुबह 10:30 बजे अभिभावक बैठक आयोजित है।',
                False,
            ),
            (
                'Annual Sports & Morning Assembly Week (Demo)',
                'वार्षिक खेलकूद एवं प्रार्थना सभा सप्ताह (डेमो)',
                Notice.Category.EVENT,
                'Outdoor games, relay activities, and student participation programs will be held this week.',
                'इस सप्ताह विद्यालय परिसर में खेलकूद एवं छात्र गतिविधियों का आयोजन किया जाएगा।',
                False,
            ),
        ]
        for title, title_hi, cat, content, content_hi, pinned in demo_notices:
            Notice.objects.get_or_create(
                title=title,
                defaults={
                    'title_hi': title_hi,
                    'category': cat,
                    'content': content,
                    'content_hi': content_hi,
                    'published_date': today,
                    'is_pinned': pinned,
                    'is_published': True,
                    'created_by': users_map['demo_director'],
                },
            )

        # 11. Demo Photo Gallery Items (stamped DEMO photos hosted reliably via static/)
        demo_gallery = [
            (
                'Morning Assembly & Prize Ceremony (Demo)',
                'प्रार्थना सभा एवं पुरस्कार वितरण (डेमो)',
                GalleryItem.Category.EVENTS,
                'images/website/demo/demo-events.jpg',
                'Demo photograph: Morning assembly and school ceremony.',
            ),
            (
                'Classroom Teaching Session (Demo)',
                'कक्षा शिक्षण सत्र (डेमो)',
                GalleryItem.Category.CLASSROOM,
                'images/website/demo/demo-classroom.jpg',
                'Demo photograph: Teacher guiding students in class.',
            ),
            (
                'Outdoor Playground & Sports (Demo)',
                'खेल मैदान एवं खेलकूद (डेमो)',
                GalleryItem.Category.SPORTS,
                'images/website/demo/demo-sports.jpg',
                'Demo photograph: Students participating in outdoor games.',
            ),
            (
                'School Reading & Library Corner (Demo)',
                'पुस्तकालय एवं पठन कक्ष (डेमो)',
                GalleryItem.Category.CAMPUS,
                'images/website/demo/demo-library.jpg',
                'Demo photograph: Students reading books and maps in reading corner.',
            ),
            (
                'Primary Class Group Learning (Demo)',
                'प्राथमिक कक्षा समूह अध्ययन (डेमो)',
                GalleryItem.Category.CLASSROOM,
                'images/website/demo/demo-learning.jpg',
                'Demo photograph: Interactive group learning session.',
            ),
            (
                'Student Study & Reading Hall (Demo)',
                'छात्र अध्ययन कक्ष (डेमो)',
                GalleryItem.Category.OTHER,
                'images/website/demo/demo-reading.jpg',
                'Demo photograph: Study hall and reading desks.',
            ),
            (
                'Clean Classroom Seating (Demo)',
                'सुव्यवस्थित कक्षा कक्ष (डेमो)',
                GalleryItem.Category.CLASSROOM,
                'images/website/demo/demo-desks.jpg',
                'Demo photograph: Classroom desks and chalkboard setup.',
            ),
            (
                'School Building & Courtyard (Demo)',
                'विद्यालय परिसर एवं भवन (डेमो)',
                GalleryItem.Category.CAMPUS,
                'images/website/demo/demo-campus.jpg',
                'Demo photograph: Campus exterior placeholder view.',
            ),
        ]
        for g_title, g_hi, g_cat, g_static, g_caption in demo_gallery:
            GalleryItem.objects.get_or_create(
                title=g_title,
                defaults={
                    'title_hi': g_hi,
                    'category': g_cat,
                    'static_image': g_static,
                    'caption': g_caption,
                    'is_published': True,
                    'created_by': users_map['demo_director'],
                },
            )

        # 12. Sample Admission Inquiries (fictional demo entries for Website CMS preview)
        for stu_name, par_name, phone, cls_num, msg in [
            ('Aryan Kumar (Demo)', 'Rajesh Kumar (Demo)', '9000011111', 1, 'Demo inquiry: Seeking admission for Class 1.'),
            ('Khushi Kumari (Demo)', 'Sunil Prasad (Demo)', '9000022222', 4, 'Demo inquiry: Want monthly fee and book details for Class 4.'),
        ]:
            AdmissionInquiry.objects.get_or_create(
                student_name=stu_name,
                parent_name=par_name,
                defaults={
                    'phone': phone,
                    'target_class': class_map.get(cls_num),
                    'message': msg,
                    'is_resolved': False,
                },
            )

        self.stdout.write(self.style.SUCCESS('Demo environment ready (idempotent).'))
        if created_passwords:
            self.stdout.write('Created demo accounts (save these local demo credentials):')
            for uname, pwd in created_passwords.items():
                self.stdout.write(f'  - {uname}: {pwd}')
