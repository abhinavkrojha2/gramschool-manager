import json

from django.test import Client, TestCase, override_settings

from apps.attendance.models import AttendanceRecord
from apps.core.models import User
from apps.students.models import SchoolClass, Student
from apps.teachers.models import Teacher


@override_settings(ALLOWED_HOSTS=['localhost', 'testserver'])
class OfflineAttendanceSyncAndPWATests(TestCase):
    """Verify Stage 4 offline attendance sync, idempotency, conflict handling, RBAC, and PWA assets."""

    def setUp(self):
        self.principal = User.objects.create_user(
            username='principal', password='Demo@1234', role=User.Role.PRINCIPAL, is_superuser=True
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

    def test_pwa_service_worker_and_attendance_ui(self):
        client = Client()
        sw_res = client.get('/sw.js')
        self.assertEqual(sw_res.status_code, 200)
        self.assertIn('usps-erp-v1', sw_res.content.decode())

        client.login(username='teacher1', password='Demo@1234')
        att_res = client.get(f'/erp/attendance/?class_id={self.cls1.id}')
        self.assertEqual(att_res.status_code, 200)
        self.assertContains(att_res, 'offline-banner')
        self.assertContains(att_res, 'pending-sync-count')
        self.assertContains(att_res, 'Aarav Kumar')

    def test_sync_idempotency_and_teacher_class_restriction(self):
        client = Client()
        # Anonymous sync blocked
        anon_res = client.post(
            '/erp/attendance/sync/',
            data=json.dumps({'class_id': self.cls1.id, 'date': '2026-12-30', 'records': [{'student_id': self.student1.id, 'status': 'P'}]}),
            content_type='application/json',
        )
        self.assertEqual(anon_res.status_code, 302)

        client.login(username='teacher1', password='Demo@1234')

        # Teacher blocked from syncing unassigned class 8
        forbidden_res = client.post(
            '/erp/attendance/sync/',
            data=json.dumps({'class_id': self.cls8.id, 'date': '2026-12-30', 'records': [{'student_id': self.student8.id, 'status': 'P'}]}),
            content_type='application/json',
        )
        self.assertEqual(forbidden_res.status_code, 403)

        # Idempotent sync twice for class 1 creates only 1 record
        payload = json.dumps({
            'class_id': self.cls1.id,
            'date': '2026-12-30',
            'records': [{'student_id': self.student1.id, 'status': 'P', 'remarks': 'On time'}],
        })
        r1 = client.post('/erp/attendance/sync/', data=payload, content_type='application/json')
        r2 = client.post('/erp/attendance/sync/', data=payload, content_type='application/json')
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(AttendanceRecord.objects.filter(student=self.student1, date='2026-12-30').count(), 1)

    def test_conflict_detection_and_authorized_resolution(self):
        # Office staff marks Present first
        AttendanceRecord.objects.create(
            student=self.student1,
            school_class=self.cls1,
            date='2026-12-30',
            status=AttendanceRecord.Status.PRESENT,
            marked_by=self.office,
        )

        # Teacher syncs Absent offline -> 409 Conflict, server record preserved
        client = Client()
        client.login(username='teacher1', password='Demo@1234')
        conflict_res = client.post(
            '/erp/attendance/sync/',
            data=json.dumps({
                'class_id': self.cls1.id,
                'date': '2026-12-30',
                'records': [{'student_id': self.student1.id, 'status': 'A'}],
            }),
            content_type='application/json',
        )
        self.assertEqual(conflict_res.status_code, 409)
        self.assertEqual(conflict_res.json()['status'], 'conflict')
        self.assertEqual(
            AttendanceRecord.objects.get(student=self.student1, date='2026-12-30').status,
            AttendanceRecord.Status.PRESENT,
        )

        # Teacher cannot force overwrite another staff member's conflict
        force_denied = client.post(
            '/erp/attendance/sync/',
            data=json.dumps({
                'class_id': self.cls1.id,
                'date': '2026-12-30',
                'force_overwrite': True,
                'records': [{'student_id': self.student1.id, 'status': 'A'}],
            }),
            content_type='application/json',
        )
        self.assertEqual(force_denied.status_code, 403)

        # Principal resolves conflict with force_overwrite=True
        client.login(username='principal', password='Demo@1234')
        resolved_res = client.post(
            '/erp/attendance/sync/',
            data=json.dumps({
                'class_id': self.cls1.id,
                'date': '2026-12-30',
                'force_overwrite': True,
                'records': [{'student_id': self.student1.id, 'status': 'A'}],
            }),
            content_type='application/json',
        )
        self.assertEqual(resolved_res.status_code, 200)
        self.assertEqual(
            AttendanceRecord.objects.get(student=self.student1, date='2026-12-30').status,
            AttendanceRecord.Status.ABSENT,
        )
