from datetime import date, time
from decimal import Decimal

from django.test import Client, TestCase, override_settings

from apps.attendance.models import AttendanceRecord
from apps.core.models import SchoolProfile, User
from apps.exams.models import Exam, ExamMark, Subject
from apps.fees.models import FeePayment, FeeStructure
from apps.students.models import SchoolClass, Student
from apps.teachers.models import Teacher
from apps.timetable.models import TimetableSlot


@override_settings(ALLOWED_HOSTS=['localhost', 'testserver'])
class GramSchoolEndToEndTests(TestCase):
    """Verify core workflows and role-based access across all GramSchool Manager modules."""

    def setUp(self):
        self.profile = SchoolProfile.get_solo()
        self.principal = User.objects.create_user(
            username='principal', password='Demo@1234', role=User.Role.PRINCIPAL, is_superuser=True, is_staff=True
        )
        self.teacher_user = User.objects.create_user(
            username='teacher1', password='Demo@1234', role=User.Role.TEACHER
        )
        self.office = User.objects.create_user(
            username='office1', password='Demo@1234', role=User.Role.OFFICE_STAFF
        )

        self.cls1 = SchoolClass.objects.create(number=1, name_en='Class 1', name_hi='कक्षा १')
        self.cls8 = SchoolClass.objects.create(number=8, name_en='Class 8', name_hi='कक्षा ८')

        self.teacher = Teacher.objects.create(
            user=self.teacher_user,
            employee_code='USPS-T-01',
            full_name='Sunita Devi',
            phone='9802000001',
            subject_specialization='Hindi',
        )
        self.teacher.assigned_classes.add(self.cls1)

        self.student1 = Student.objects.create(
            admission_number='USPS-2026-001',
            roll_number=1,
            full_name='Aarav Kumar',
            father_name='Ramesh Yadav',
            school_class=self.cls1,
            phone='9801000001',
        )
        self.student8 = Student.objects.create(
            admission_number='USPS-2026-002',
            roll_number=1,
            full_name='Nandini Kumari',
            father_name='Subhash Mandal',
            school_class=self.cls8,
            phone='9801000002',
        )

        FeeStructure.objects.create(school_class=self.cls1, monthly_tuition_fee=Decimal('500.00'), admission_fee=Decimal('1200.00'))
        self.subject = Subject.objects.create(code='HIN', name_en='Hindi', name_hi='हिन्दी', max_marks=100, pass_marks=33)
        self.exam = Exam.objects.create(exam_number=1, name_en='First Unit Test', name_hi='प्रथम इकाई परीक्षा', academic_year='2026-27')
        TimetableSlot.objects.create(
            school_class=self.cls1,
            day_of_week='MON',
            period_number=1,
            start_time=time(9, 0),
            end_time=time(9, 45),
            subject=self.subject,
            teacher=self.teacher,
        )

    def test_demo_mode_auto_login_and_director_visible(self):
        client = Client()
        res = client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'U S Public School')
        self.assertContains(res, 'Mr. Manmohan Ojha')
        self.assertContains(res, 'Fee Collection Overview')

        # Director role has full access and sees Fee Collection Overview
        User.objects.create_user(
            username='director', first_name='Manmohan', last_name='Ojha',
            password='Demo@1234', role=User.Role.DIRECTOR, is_superuser=True, is_staff=True
        )
        client.get('/demo-role/director/')
        dir_res = client.get('/')
        self.assertContains(dir_res, 'Fee Collection Overview')
        self.assertEqual(client.get('/fees/structure/').status_code, 200)
        self.assertEqual(client.get('/reports/').status_code, 200)

        # Teacher does not see the Director & Principal Fee Collection Overview
        client.get('/demo-role/teacher1/')
        t_res = client.get('/')
        self.assertNotContains(t_res, 'Fee Collection Overview')

    def test_student_admission_and_teacher_restriction(self):
        client = Client()
        client.get('/demo-role/teacher1/')
        self.assertEqual(client.get('/students/').status_code, 200)
        self.assertEqual(client.get('/students/admit/').status_code, 403)

        client.get('/demo-role/office1/')
        self.assertEqual(client.get('/students/admit/').status_code, 200)

    def test_attendance_assigned_class_enforcement(self):
        client = Client()
        client.get('/demo-role/teacher1/')
        self.assertEqual(client.get(f'/attendance/?class_id={self.cls1.id}').status_code, 200)
        self.assertEqual(client.get(f'/attendance/?class_id={self.cls8.id}').status_code, 403)

        res = client.post('/attendance/', {
            'class_id': self.cls1.id,
            'date': '2026-12-30',
            f'status_{self.student1.id}': 'P',
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(AttendanceRecord.objects.filter(student=self.student1).count(), 1)

    def test_fees_collection_due_report_and_receipt(self):
        client = Client()
        client.get('/demo-role/teacher1/')
        self.assertEqual(client.get('/fees/').status_code, 403)

        client.get('/demo-role/office1/')
        res = client.post('/fees/collect/', {
            'student': self.student1.id,
            'fee_type': FeePayment.FeeType.MONTHLY,
            'billing_month': 12,
            'billing_year': 2026,
            'amount_paid': '500.00',
            'payment_mode': FeePayment.PaymentMode.CASH,
            'payment_date': '2026-12-30',
        })
        self.assertEqual(res.status_code, 302)
        payment = FeePayment.objects.get(student=self.student1)
        self.assertEqual(client.get(f'/fees/receipt/{payment.id}/').status_code, 200)

        # Student 1 paid Dec 2026, Student 8 is still due
        due_res = client.get('/fees/due/?month=12&year=2026')
        self.assertEqual(due_res.status_code, 200)
        self.assertNotContains(due_res, self.student1.full_name)
        self.assertContains(due_res, self.student8.full_name)

    def test_exams_marks_results_and_report_card(self):
        client = Client()
        client.get('/demo-role/teacher1/')
        res = client.post('/exams/marks/', {
            'exam_id': self.exam.id,
            'class_id': self.cls1.id,
            'subject_id': self.subject.id,
            f'marks_{self.student1.id}': '85',
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(ExamMark.objects.get(exam=self.exam, student=self.student1, subject=self.subject).marks_obtained, Decimal('85.00'))

        rc = client.get(f'/exams/{self.exam.id}/report-card/{self.student1.id}/')
        self.assertEqual(rc.status_code, 200)
        self.assertContains(rc, 'Mr. Manmohan Ojha')
        self.assertContains(rc, 'PASS')

    def test_timetable_and_reports(self):
        client = Client()
        client.get('/demo-role/principal/')
        self.assertEqual(client.get(f'/timetable/?class_id={self.cls1.id}').status_code, 200)
        self.assertEqual(client.get('/reports/').status_code, 200)

    def test_promotion_csv_exports_and_db_backup(self):
        cls2 = SchoolClass.objects.create(number=2, name_en='Class 2', name_hi='कक्षा २')
        client = Client()

        # Office staff cannot promote or download DB backup, but can export CSV
        client.get('/demo-role/office1/')
        self.assertEqual(client.get('/students/promote/').status_code, 403)
        self.assertEqual(client.get('/backup-db/').status_code, 403)
        csv_s = client.get('/students/export-csv/')
        self.assertEqual(csv_s.status_code, 200)
        self.assertIn('Aarav Kumar', csv_s.content.decode('utf-8-sig'))
        self.assertEqual(client.get('/fees/export-csv/').status_code, 200)

        # Principal can promote student1 from Class 1 to Class 2
        client.get('/demo-role/principal/')
        res = client.post('/students/promote/', {
            'from_class': self.cls1.id,
            'new_academic_year': '2027-28',
            'student_ids': [self.student1.id],
        })
        self.assertEqual(res.status_code, 302)
        self.student1.refresh_from_db()
        self.assertEqual(self.student1.school_class, cls2)
        self.assertEqual(self.student1.academic_year, '2027-28')
