from datetime import time
from decimal import Decimal

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase, override_settings

from apps.attendance.models import AttendanceRecord
from apps.core.models import SchoolProfile, User
from apps.exams.models import Exam, ExamMark, Subject
from apps.fees.models import FeePayment, FeeStructure
from apps.students.models import SchoolClass, Student
from apps.teachers.models import Teacher
from apps.timetable.models import TimetableSlot


@override_settings(ALLOWED_HOSTS=['localhost', 'testserver'])
class GramSchoolStage1SecurityAndERPTests(TestCase):
    """Verify real authentication, DEMO_MODE=False default, /erp/ namespace, and role permissions."""

    def setUp(self):
        self.profile = SchoolProfile.get_solo()
        self.director = User.objects.create_user(
            username='director', first_name='Manmohan', last_name='Ojha',
            password='Demo@1234', role=User.Role.DIRECTOR, is_superuser=True, is_staff=True
        )
        self.principal = User.objects.create_user(
            username='principal', first_name='Manmohan', last_name='Ojha',
            password='Demo@1234', role=User.Role.PRINCIPAL, is_superuser=True, is_staff=True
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

        self.other_teacher = Teacher.objects.create(
            employee_code='USPS-T-02',
            full_name='Rakesh Kumar Singh',
            phone='9802000002',
            subject_specialization='Mathematics',
        )
        self.other_teacher.assigned_classes.add(self.cls8)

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

        FeeStructure.objects.create(
            school_class=self.cls1,
            monthly_tuition_fee=Decimal('500.00'),
            admission_fee=Decimal('1200.00'),
        )
        self.subject = Subject.objects.create(
            code='HIN', name_en='Hindi', name_hi='हिन्दी', max_marks=100, pass_marks=33
        )
        self.exam = Exam.objects.create(
            exam_number=1, name_en='First Unit Test', name_hi='प्रथम इकाई परीक्षा', academic_year='2026-27'
        )
        TimetableSlot.objects.create(
            school_class=self.cls1,
            day_of_week='MON',
            period_number=1,
            start_time=time(9, 0),
            end_time=time(9, 45),
            subject=self.subject,
            teacher=self.teacher,
        )

    def test_demo_mode_defaults_to_false_and_blocks_anonymous_erp(self):
        self.assertFalse(settings.DEMO_MODE)
        client = Client()

        # Root URL serves public website
        root_res = client.get('/')
        self.assertEqual(root_res.status_code, 200)
        self.assertContains(root_res, 'US Public School')

        # All ERP routes require authentication
        erp_paths = [
            '/erp/',
            '/erp/school-profile/',
            '/erp/reports/',
            '/erp/backup-db/',
            '/erp/students/',
            '/erp/students/admit/',
            '/erp/students/export-csv/',
            '/erp/students/promote/',
            '/erp/teachers/',
            '/erp/attendance/',
            '/erp/fees/',
            '/erp/exams/',
            '/erp/timetable/',
        ]
        for path in erp_paths:
            res = client.get(path)
            self.assertEqual(res.status_code, 302, f'Expected redirect to login for {path}')
            self.assertIn('/erp/login/', res.url)

        # Demo role switcher is disabled when DEMO_MODE=False
        self.assertEqual(client.post('/erp/demo-role/', {'portal': 'principal'}).status_code, 403)

    def test_real_login_and_logout_flow(self):
        client = Client()
        # Invalid login stays on login page
        bad_res = client.post('/erp/login/', {'username': 'principal', 'password': 'wrong'})
        self.assertEqual(bad_res.status_code, 200)

        # Valid login redirects to /erp/
        ok_res = client.post('/erp/login/', {'username': 'principal', 'password': 'Demo@1234'})
        self.assertRedirects(ok_res, '/erp/')

        dash_res = client.get('/erp/')
        self.assertEqual(dash_res.status_code, 200)
        self.assertContains(dash_res, 'Fee Collection Overview')
        self.assertContains(dash_res, 'Mr. Manmohan Ojha')

        # Logout blocks subsequent ERP access
        logout_res = client.post('/erp/logout/')
        self.assertRedirects(logout_res, '/erp/login/')
        self.assertEqual(client.get('/erp/').status_code, 302)

    @override_settings(DEMO_MODE=True, DEBUG=True)
    def test_explicit_demo_mode_auto_login_for_local_demo(self):
        client = Client()
        res = client.get('/erp/')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Fee Collection Overview')

        client.post('/erp/demo-role/', {'portal': 'teacher'})
        self.assertNotContains(client.get('/erp/'), 'Fee Collection Overview')

    def test_student_permissions_and_csv_export(self):
        client = Client()
        client.login(username='teacher1', password='Demo@1234')
        # Teacher sees only assigned class students (cls1), blocked from cls8 & student8
        s_list = client.get('/erp/students/')
        self.assertEqual(s_list.status_code, 200)
        self.assertContains(s_list, self.student1.full_name)
        self.assertNotContains(s_list, self.student8.full_name)
        self.assertEqual(client.get(f'/erp/students/{self.student1.id}/').status_code, 200)
        self.assertEqual(client.get(f'/erp/students/{self.student8.id}/').status_code, 403)
        self.assertEqual(client.get(f'/erp/students/?class_id={self.cls8.id}').status_code, 403)

        # Teacher cannot view other teachers' restricted info or manage students
        self.assertEqual(client.get(f'/erp/teachers/{self.teacher.id}/').status_code, 200)
        self.assertEqual(client.get(f'/erp/teachers/{self.other_teacher.id}/').status_code, 403)
        self.assertEqual(client.get('/erp/students/admit/').status_code, 403)
        self.assertEqual(client.get('/erp/students/export-csv/').status_code, 403)
        self.assertEqual(client.get('/erp/students/promote/').status_code, 403)
        self.assertEqual(client.get('/erp/backup-db/').status_code, 403)
        self.assertEqual(client.get(f'/erp/timetable/?class_id={self.cls8.id}').status_code, 403)

        # Office Staff permissions & restrictions
        client.login(username='office1', password='Demo@1234')
        self.assertEqual(client.get('/erp/students/admit/').status_code, 200)
        self.assertEqual(client.get('/erp/students/promote/').status_code, 403)
        self.assertEqual(client.get('/erp/backup-db/').status_code, 403)
        self.assertEqual(client.get('/erp/teachers/add/').status_code, 403)
        self.assertEqual(client.get('/erp/exams/marks/').status_code, 403)
        self.assertEqual(client.post('/erp/fees/structure/', {}).status_code, 403)
        csv_res = client.get('/erp/students/export-csv/')
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn('Aarav Kumar', csv_res.content.decode('utf-8-sig'))

        # Open redirect protection on language switch
        lang_res = client.get('/erp/language/hi/?next=https://evil.example.com')
        self.assertEqual(lang_res.status_code, 302)
        self.assertEqual(lang_res.url, '/')

    def test_attendance_assigned_class_enforcement(self):
        client = Client()
        client.login(username='teacher1', password='Demo@1234')
        self.assertEqual(client.get(f'/erp/attendance/?class_id={self.cls1.id}').status_code, 200)
        self.assertEqual(client.get(f'/erp/attendance/?class_id={self.cls8.id}').status_code, 403)

        res = client.post('/erp/attendance/', {
            'class_id': self.cls1.id,
            'date': '2026-12-30',
            f'status_{self.student1.id}': 'P',
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(AttendanceRecord.objects.filter(student=self.student1).count(), 1)

    def test_fees_collection_due_report_and_receipt(self):
        client = Client()
        client.login(username='teacher1', password='Demo@1234')
        self.assertEqual(client.get('/erp/fees/').status_code, 403)

        client.login(username='office1', password='Demo@1234')
        res = client.post('/erp/fees/collect/', {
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
        self.assertEqual(client.get(f'/erp/fees/receipt/{payment.id}/').status_code, 200)

        due_res = client.get('/erp/fees/due/?month=12&year=2026')
        self.assertEqual(due_res.status_code, 200)
        self.assertNotContains(due_res, self.student1.full_name)
        self.assertContains(due_res, self.student8.full_name)

    def test_exams_marks_results_and_report_card(self):
        client = Client()
        client.login(username='teacher1', password='Demo@1234')
        res = client.post('/erp/exams/marks/', {
            'exam_id': self.exam.id,
            'class_id': self.cls1.id,
            'subject_id': self.subject.id,
            f'marks_{self.student1.id}': '85',
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(
            ExamMark.objects.get(exam=self.exam, student=self.student1, subject=self.subject).marks_obtained,
            Decimal('85.00'),
        )

        rc = client.get(f'/erp/exams/{self.exam.id}/report-card/{self.student1.id}/')
        self.assertEqual(rc.status_code, 200)
        self.assertContains(rc, 'Mr. Manmohan Ojha')
        self.assertContains(rc, '85.00 / 100')
        self.assertContains(rc, '85.0%')
        self.assertContains(rc, 'PASS')
        self.assertNotContains(rc, 'Grade:')

    def test_stage5_admin_settings_notices_and_role_dashboards(self):
        client = Client()

        # Teacher & Office Staff cannot edit school settings
        client.login(username='teacher1', password='Demo@1234')
        self.assertEqual(client.get('/erp/school-profile/edit/').status_code, 403)
        self.assertEqual(client.get('/erp/notices/').status_code, 403)
        t_dash = client.get('/erp/')
        self.assertContains(t_dash, 'My Assigned Classes')

        client.login(username='office1', password='Demo@1234')
        self.assertEqual(client.get('/erp/school-profile/edit/').status_code, 403)
        o_dash = client.get('/erp/')
        self.assertContains(o_dash, 'Recent Admissions')

        # Office Staff can create & toggle notices
        n_res = client.post('/erp/notices/add/', {
            'title': 'Holiday Notice',
            'category': 'HOLIDAY',
            'published_date': '2026-12-30',
            'content': 'School closed tomorrow.',
            'is_published': True,
        })
        self.assertEqual(n_res.status_code, 302)
        self.assertContains(client.get('/notices/'), 'Holiday Notice')

        # Principal can edit school settings including configurable pass_percentage
        client.login(username='principal', password='Demo@1234')
        s_res = client.post('/erp/school-profile/edit/', {
            'name': 'US Public School',
            'name_hi': 'यू एस पब्लिक स्कूल',
            'address': 'Village Mangalpur Gudaria',
            'address_hi': 'ग्राम मंगलपुर गुदरिया',
            'pin_code': '845438',
            'director_name': 'Mr. Manmohan Ojha',
            'director_name_hi': 'श्री मनमोहन ओझा',
            'principal_name': 'Mr. Manmohan Ojha',
            'principal_name_hi': 'श्री मनमोहन ओझा',
            'medium': 'Hindi and English',
            'current_academic_year': '2026-27',
            'pass_percentage': '40.00',
        })
        self.assertEqual(s_res.status_code, 302)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.pass_percentage, Decimal('40.00'))

    def test_stage6_print_layouts_and_academic_year_filter(self):
        client = Client()
        client.login(username='principal', password='Demo@1234')

        # All print-enabled pages include US Public School branding & print controls
        print_paths = [
            '/erp/students/',
            f'/erp/students/{self.student1.id}/',
            '/erp/attendance/report/',
            '/erp/reports/',
        ]
        for path in print_paths:
            res = client.get(path)
            self.assertEqual(res.status_code, 200, f'Failed print page {path}')
            self.assertContains(res, 'window.print()')
            self.assertContains(res, 'US Public School')

        # Academic year filter on exams preserves previous years
        prev_exam = Exam.objects.create(
            exam_number=1, name_en='Prev Year Unit Test', name_hi='पिछला सत्र', academic_year='2025-26'
        )
        res_2025 = client.get('/erp/exams/?academic_year=2025-26')
        self.assertContains(res_2025, prev_exam.name_en)
        self.assertNotContains(res_2025, self.exam.name_en)

    def test_timetable_promotion_and_reports(self):
        cls2 = SchoolClass.objects.create(number=2, name_en='Class 2', name_hi='कक्षा २')
        client = Client()
        client.login(username='director', password='Demo@1234')

        self.assertEqual(client.get(f'/erp/timetable/?class_id={self.cls1.id}').status_code, 200)
        self.assertEqual(client.get('/erp/reports/').status_code, 200)
        self.assertEqual(client.get('/erp/backup-db/').status_code, 200)

        res = client.post('/erp/students/promote/', {
            'from_class': self.cls1.id,
            'new_academic_year': '2027-28',
            'student_ids': [self.student1.id],
        })
        self.assertEqual(res.status_code, 302)
        self.student1.refresh_from_db()
        self.assertEqual(self.student1.school_class, cls2)
        self.assertEqual(self.student1.academic_year, '2027-28')


@override_settings(ALLOWED_HOSTS=['localhost', 'testserver'])
class Stage7DemoEnvironmentTests(TestCase):
    """Verify repeatable, opt-in demo setup command and role isolation."""

    def test_requires_confirm_demo_flag(self):
        with self.assertRaises(CommandError):
            call_command('setup_demo_environment')

    def test_idempotent_demo_setup_and_role_restrictions(self):
        call_command(
            'setup_demo_environment',
            '--confirm-demo',
            '--director-pass=DirPass!1',
            '--principal-pass=PrinPass!2',
            '--teacher-pass=TeachPass!3',
            '--office-pass=OffPass!4',
        )
        # Running a second time creates zero duplicates
        call_command('setup_demo_environment', '--confirm-demo')

        self.assertEqual(SchoolClass.objects.count(), 8)
        self.assertEqual(Student.objects.count(), 40)
        self.assertEqual(Teacher.objects.count(), 15)
        self.assertEqual(Exam.objects.count(), 4)
        self.assertEqual(FeeStructure.objects.count(), 8)
        self.assertGreaterEqual(FeePayment.objects.count(), 8)
        self.assertGreater(AttendanceRecord.objects.count(), 0)
        self.assertGreater(ExamMark.objects.count(), 0)
        self.assertGreater(TimetableSlot.objects.count(), 0)
        from apps.website.models import AdmissionInquiry, GalleryItem, Notice
        self.assertGreaterEqual(Notice.objects.count(), 4)
        self.assertGreaterEqual(GalleryItem.objects.count(), 8)
        self.assertGreaterEqual(AdmissionInquiry.objects.count(), 2)

        # Verify separate demo accounts & permissions
        c = Client()
        self.assertTrue(c.login(username='demo_teacher', password='TeachPass!3'))
        self.assertEqual(c.get('/erp/fees/').status_code, 403)
        self.assertEqual(c.get('/erp/attendance/').status_code, 200)

        self.assertTrue(c.login(username='demo_office', password='OffPass!4'))
        self.assertEqual(c.get('/erp/fees/due/').status_code, 200)
        self.assertEqual(c.get('/erp/backup-db/').status_code, 403)

        self.assertTrue(c.login(username='demo_director', password='DirPass!1'))
        self.assertEqual(c.get('/erp/reports/').status_code, 200)
        self.assertEqual(c.get('/erp/backup-db/').status_code, 200)


@override_settings(ALLOWED_HOSTS=['localhost', 'testserver'])
class Stage10LoginAndDemoSwitcherTests(TestCase):
    """Verify minimal Staff Management Portal login & secure POST Demo User Switcher."""

    def setUp(self):
        SchoolProfile.get_solo()
        self.real_teacher = User.objects.create_user(
            username='real_teacher', password='RealPass!99', role=User.Role.TEACHER
        )

    def test_minimal_login_page_and_switcher_hidden_when_demo_false(self):
        c = Client()
        self.assertEqual(c.post('/erp/demo-login/', {'portal': 'director'}).status_code, 403)
        self.assertEqual(c.post('/erp/demo-role/', {'portal': 'director'}).status_code, 403)

        login_res = c.get('/erp/login/')
        self.assertEqual(login_res.status_code, 200)
        self.assertContains(login_res, 'Staff Management Portal')
        self.assertContains(login_res, 'id_username')
        self.assertContains(login_res, 'id_password')
        self.assertContains(login_res, 'toggle-password-btn')
        self.assertNotContains(login_res, 'Demo User Switcher')

    @override_settings(DEMO_MODE=True, DEBUG=True)
    def test_demo_switcher_post_and_real_staff_isolation(self):
        c = Client()
        login_res = c.get('/erp/login/')
        self.assertEqual(login_res.status_code, 200)
        self.assertContains(login_res, 'Demo Environment')
        self.assertContains(login_res, 'Staff Management Portal')
        self.assertContains(login_res, 'id_password')

        # 1. Enter via demo_login as teacher, then switch via POST switcher
        self.assertRedirects(c.post('/erp/demo-login/', {'portal': 'teacher'}), '/erp/')
        self.assertContains(c.get('/erp/'), 'Demo User Switcher')
        self.assertEqual(c.get('/erp/fees/').status_code, 403)

        # Switch to Office
        self.assertRedirects(c.post('/erp/demo-role/', {'portal': 'office'}), '/erp/')
        self.assertEqual(c.get('/erp/fees/').status_code, 200)
        self.assertEqual(c.get('/erp/backup-db/').status_code, 403)

        # Switch to Principal & Director
        self.assertRedirects(c.post('/erp/demo-role/', {'portal': 'principal'}), '/erp/')
        self.assertEqual(c.get('/erp/reports/').status_code, 200)

        self.assertRedirects(c.post('/erp/demo-role/', {'portal': 'director'}), '/erp/')
        self.assertEqual(c.get('/erp/backup-db/').status_code, 200)

        # Real staff account cannot use demo switcher to elevate privileges
        c.logout()
        c.login(username='real_teacher', password='RealPass!99')
        self.assertEqual(c.post('/erp/demo-role/', {'portal': 'director'}).status_code, 403)

    @override_settings(DEMO_MODE=True, DEBUG=False)
    def test_demo_login_and_switcher_work_with_demo_mode_true_and_debug_false(self):
        c = Client()
        # Public website links straight to /erp/ for bypass login when DEMO_MODE=True
        home_res = c.get('/')
        self.assertContains(home_res, 'href="/erp/"')

        # Visiting /erp/ directly bypasses login via DemoAutoLoginMiddleware
        erp_res = c.get('/erp/')
        self.assertEqual(erp_res.status_code, 200)
        self.assertContains(erp_res, 'Demo User Switcher')

        # Clean login interface remains accessible with Quick Demo Access buttons
        login_res = c.get('/erp/login/')
        self.assertEqual(login_res.status_code, 200)
        self.assertContains(login_res, 'Quick Demo Access')
        self.assertRedirects(c.post('/erp/demo-login/', {'portal': 'director'}), '/erp/')
        self.assertRedirects(c.post('/erp/demo-role/', {'portal': 'teacher'}), '/erp/')
        self.assertEqual(c.get('/erp/fees/').status_code, 403)
