from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings

from apps.core.models import SchoolProfile, User
from apps.fees.models import FeePayment, FeeStructure
from apps.students.models import SchoolClass, Student
from apps.website.models import AdmissionInquiry, GalleryItem, Notice, WebsiteAuditLog, WebsiteSettings


@override_settings(ALLOWED_HOSTS=['localhost', 'testserver'])
class PublicWebsiteTests(TestCase):
    """Verify all Stage 2 public website routes, models, privacy, and inquiry form."""

    def setUp(self):
        SchoolProfile.get_solo()
        self.cls1 = SchoolClass.objects.create(number=1, name_en='Class 1', name_hi='कक्षा १')
        FeeStructure.objects.create(
            school_class=self.cls1,
            monthly_tuition_fee=Decimal('500.00'),
            admission_fee=Decimal('1200.00'),
        )
        # Private student & fee payment that must NEVER appear on public pages
        self.private_student = Student.objects.create(
            admission_number='USPS-PRIV-999',
            roll_number=1,
            full_name='SecretPrivateStudent',
            father_name='SecretFather',
            school_class=self.cls1,
            phone='9800000000',
        )
        FeePayment.objects.create(
            receipt_number='USPS-REC-PRIV-999',
            student=self.private_student,
            fee_type=FeePayment.FeeType.ADMISSION,
            amount_paid=Decimal('1200.00'),
        )
        self.pub_notice = Notice.objects.create(
            title='Annual Sports Day',
            content='Sports day will be held next month.',
            is_published=True,
        )
        self.draft_notice = Notice.objects.create(
            title='Internal Draft Notice',
            content='Should not be visible publicly.',
            is_published=False,
        )
        GalleryItem.objects.create(
            title='Morning Assembly',
            category=GalleryItem.Category.CAMPUS,
            is_published=True,
        )

    def test_all_public_urls_load_without_auth_and_no_old_branding(self):
        client = Client()
        public_paths = ['/', '/about/', '/academics/', '/fees-info/', '/notices/', '/gallery/', '/contact/']
        for path in public_paths:
            res = client.get(path)
            self.assertEqual(res.status_code, 200, f'Failed on {path}')
            self.assertNotContains(res, 'GramSchool Manager')
            self.assertContains(res, '/erp/login/')
            self.assertContains(res, 'Abhinav Kumar Ojha')
            self.assertNotContains(res, 'SecretPrivateStudent')
            self.assertNotContains(res, 'USPS-REC-PRIV-999')

    def test_public_fees_and_notices_content(self):
        client = Client()
        fee_res = client.get('/fees-info/')
        self.assertContains(fee_res, '500.00')
        self.assertContains(fee_res, '1200.00')

        notice_res = client.get('/notices/')
        self.assertContains(notice_res, 'Annual Sports Day')
        self.assertNotContains(notice_res, 'Internal Draft Notice')

    def test_admission_inquiry_form_validation_and_submission(self):
        client = Client()
        # Invalid phone rejected
        bad_res = client.post('/contact/', {
            'student_name': 'Rohan Kumar',
            'parent_name': 'Suresh Kumar',
            'phone': '123',
            'target_class': self.cls1.id,
        })
        self.assertEqual(bad_res.status_code, 200)
        self.assertEqual(AdmissionInquiry.objects.count(), 0)

        # Valid submission saved
        ok_res = client.post('/contact/', {
            'student_name': 'Rohan Kumar',
            'parent_name': 'Suresh Kumar',
            'phone': '9876543210',
            'target_class': self.cls1.id,
            'message': 'Seeking admission in Class 1.',
        })
        self.assertEqual(ok_res.status_code, 302)
        self.assertEqual(AdmissionInquiry.objects.count(), 1)


@override_settings(ALLOWED_HOSTS=['localhost', 'testserver'])
class Stage9WebsiteCMSAndPortalsTests(TestCase):
    """Verify Stage 9 redesigned homepage, 4-portal login enforcement, CMS RBAC, image validation & soft delete."""

    def setUp(self):
        SchoolProfile.get_solo()
        WebsiteSettings.get_solo()
        self.director = User.objects.create_user(
            username='director', password='Demo@1234', role=User.Role.DIRECTOR, is_superuser=True
        )
        self.principal = User.objects.create_user(
            username='principal', password='Demo@1234', role=User.Role.PRINCIPAL
        )
        self.teacher = User.objects.create_user(
            username='teacher1', password='Demo@1234', role=User.Role.TEACHER
        )
        self.office = User.objects.create_user(
            username='office1', password='Demo@1234', role=User.Role.OFFICE_STAFF
        )
        self.notice = Notice.objects.create(title='Stage 9 Notice', content='Details', is_published=True)

    def test_four_portal_login_server_side_role_check(self):
        c = Client()
        login_page = c.get('/erp/login/')
        self.assertContains(login_page, 'Staff Management Portal')
        self.assertContains(login_page, 'id_username')
        self.assertContains(login_page, 'id_password')

        # Teacher cannot sign in through Director portal
        bad = c.post('/erp/login/', {'portal': 'director', 'username': 'teacher1', 'password': 'Demo@1234'})
        self.assertEqual(bad.status_code, 200)
        self.assertFalse(bad.wsgi_request.user.is_authenticated)

        # Teacher can sign in normally and is restricted to Teacher permissions
        ok = c.post('/erp/login/', {'username': 'teacher1', 'password': 'Demo@1234'})
        self.assertRedirects(ok, '/erp/')
        self.assertEqual(c.get('/erp/fees/').status_code, 403)

    def test_website_cms_role_permissions_and_soft_delete(self):
        c = Client()

        # Teacher blocked from all CMS routes
        c.login(username='teacher1', password='Demo@1234')
        self.assertEqual(c.get('/erp/website/').status_code, 403)
        self.assertEqual(c.get('/erp/website/notices/').status_code, 403)

        # Office staff allowed inquiries & notices, blocked from homepage CMS & delete
        c.login(username='office1', password='Demo@1234')
        self.assertEqual(c.get('/erp/website/').status_code, 200)
        self.assertEqual(c.get('/erp/website/inquiries/').status_code, 200)
        self.assertEqual(c.get('/erp/website/homepage/').status_code, 403)
        self.assertEqual(c.get('/erp/website/audit-log/').status_code, 403)
        self.assertEqual(c.post(f'/erp/website/notices/{self.notice.pk}/delete/').status_code, 403)

        # Principal allowed homepage CMS & audit log, blocked from delete
        c.login(username='principal', password='Demo@1234')
        self.assertEqual(c.get('/erp/website/homepage/').status_code, 200)
        self.assertEqual(c.get('/erp/website/audit-log/').status_code, 200)
        self.assertEqual(c.post(f'/erp/website/notices/{self.notice.pk}/delete/').status_code, 403)

        # Director can soft-delete notice & records audit log
        c.login(username='director', password='Demo@1234')
        del_res = c.post(f'/erp/website/notices/{self.notice.pk}/delete/')
        self.assertEqual(del_res.status_code, 302)
        self.notice.refresh_from_db()
        self.assertTrue(self.notice.is_deleted)
        self.assertFalse(self.notice.is_published)
        self.assertTrue(WebsiteAuditLog.objects.filter(action='DELETE', model_name='Notice').exists())

    def test_gallery_image_validation(self):
        c = Client()
        c.login(username='office1', password='Demo@1234')

        # Reject invalid extension
        bad_file = SimpleUploadedFile('malware.txt', b'not an image', content_type='text/plain')
        res_bad = c.post('/erp/website/gallery/add/', {
            'title': 'Invalid Upload',
            'category': GalleryItem.Category.CAMPUS,
            'image': bad_file,
            'is_published': True,
        })
        self.assertEqual(res_bad.status_code, 200)
        self.assertEqual(GalleryItem.objects.count(), 0)

        # Accept valid PNG
        png_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde'
        good_file = SimpleUploadedFile('campus.png', png_bytes, content_type='image/png')
        res_ok = c.post('/erp/website/gallery/add/', {
            'title': 'Campus Gate',
            'category': GalleryItem.Category.CAMPUS,
            'image': good_file,
            'is_published': True,
        })
        self.assertEqual(res_ok.status_code, 302)
        self.assertEqual(GalleryItem.objects.count(), 1)
