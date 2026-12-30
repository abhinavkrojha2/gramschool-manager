import os
import sqlite3
import tempfile

from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import NoticeForm, SchoolProfileForm
from .models import SchoolProfile, User
from .permissions import role_required
from apps.attendance.models import AttendanceRecord
from apps.exams.models import Exam, ExamMark, Subject
from apps.fees.models import FeePayment, FeeStructure
from apps.students.models import SchoolClass, Student
from apps.teachers.models import Teacher
from apps.website.models import Notice


def service_worker(request):
    """Serve the scoped PWA Service Worker (caches only static shell & attendance page)."""
    sw_js = """
const CACHE_NAME = 'usps-erp-v1';
const STATIC_ASSETS = [
  '/static/css/style.css',
  '/static/js/offline_attendance.js',
  '/static/images/school-logo-placeholder.svg',
  '/static/manifest.json'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Never cache sensitive ERP endpoints (fees, backups, auth, admin)
  if (
    url.pathname.startsWith('/erp/fees') ||
    url.pathname.startsWith('/erp/backup-db') ||
    url.pathname.startsWith('/erp/login') ||
    url.pathname.startsWith('/admin')
  ) {
    return;
  }

  if (STATIC_ASSETS.includes(url.pathname)) {
    event.respondWith(
      caches.match(req).then((cached) => cached || fetch(req))
    );
    return;
  }

  if (url.pathname === '/erp/attendance/') {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match(req))
    );
  }
});
""".strip()
    return HttpResponse(sw_js, content_type='application/javascript')


def login_view(request):
    """Authenticate Director, Principal, Teacher, or Office Staff (with 4-card Demo Portals when DEMO_MODE=True)."""
    if not getattr(settings, 'DEMO_MODE', False) and request.user.is_authenticated:
        return redirect('core:dashboard')

    portal = (request.POST.get('portal') or request.GET.get('portal', '')).strip().lower()
    portal_roles = {
        'director': (User.Role.DIRECTOR,),
        'principal': (User.Role.PRINCIPAL, User.Role.DIRECTOR),
        'teacher': (User.Role.TEACHER,),
        'office': (User.Role.OFFICE_STAFF,),
    }

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        if portal in portal_roles and not user.is_superuser and user.role not in portal_roles[portal]:
            messages.error(
                request,
                f'Your account ({user.get_role_display()}) cannot sign in through the {portal.title()} portal. Please use your own role portal.',
            )
            return render(request, 'core/login.html', {'form': form, 'selected_portal': portal})

        login(request, user)
        next_url = request.POST.get('next') or request.GET.get('next', '')
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect('core:dashboard')

    if request.method == 'POST' and form.errors:
        messages.error(request, 'Invalid username or password. / अमान्य उपयोगकर्ता नाम या पासवर्ड।')

    return render(request, 'core/login.html', {'form': form, 'selected_portal': portal})


@require_POST
def demo_portal_login(request):
    """One-click CSRF-protected demo login using dedicated demo_* accounts (DEMO_MODE=True only)."""
    if not getattr(settings, 'DEMO_MODE', False):
        raise PermissionDenied('Demo login is disabled.')

    portal = request.POST.get('portal', '').strip().lower()
    demo_specs = {
        'director': ('demo_director', 'Manmohan', 'Ojha', User.Role.DIRECTOR, True, True),
        'principal': ('demo_principal', 'Manmohan', 'Ojha', User.Role.PRINCIPAL, True, True),
        'teacher': ('demo_teacher', 'Sunita', 'Devi', User.Role.TEACHER, False, False),
        'office': ('demo_office', 'Amit', 'Kumar', User.Role.OFFICE_STAFF, False, False),
    }
    if portal not in demo_specs:
        raise PermissionDenied('Invalid demo portal.')

    uname, fname, lname, role, is_staff, is_super = demo_specs[portal]
    demo_user, created = User.objects.get_or_create(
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
        demo_user.set_unusable_password()
        demo_user.save()

    request.session['demo_username'] = uname
    login(request, demo_user, backend='django.contrib.auth.backends.ModelBackend')
    return redirect('core:dashboard')


@require_POST
def logout_view(request):
    """Log out the current user."""
    logout(request)
    return redirect('core:login')


def switch_language(request, lang):
    """Toggle UI language between English ('en') and Hindi ('hi') safely."""
    if lang in ('en', 'hi'):
        request.session['ui_lang'] = lang
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER') or ''
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect(reverse('website:home'))


@require_POST
def switch_demo_role(request):
    """Switch active demo user role via CSRF-protected POST (local DEMO_MODE + DEBUG only)."""
    if not (getattr(settings, 'DEMO_MODE', False) and getattr(settings, 'DEBUG', False)):
        raise PermissionDenied('Demo role switching is disabled.')

    portal = request.POST.get('portal', '').strip().lower()
    demo_specs = {
        'director': ('demo_director', 'Manmohan', 'Ojha', User.Role.DIRECTOR, True, True),
        'principal': ('demo_principal', 'Manmohan', 'Ojha', User.Role.PRINCIPAL, True, True),
        'teacher': ('demo_teacher', 'Sunita', 'Devi', User.Role.TEACHER, False, False),
        'office': ('demo_office', 'Amit', 'Kumar', User.Role.OFFICE_STAFF, False, False),
    }
    if portal not in demo_specs:
        raise PermissionDenied('Invalid demo role.')

    # Never allow demo switching to elevate an existing non-demo staff account
    if request.user.is_authenticated and not request.user.username.startswith('demo_'):
        raise PermissionDenied('Demo switching is restricted to dedicated demo accounts.')

    uname, fname, lname, role, is_staff, is_super = demo_specs[portal]
    demo_user, created = User.objects.get_or_create(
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
        demo_user.set_unusable_password()
        demo_user.save()

    request.session['demo_username'] = uname
    login(request, demo_user, backend='django.contrib.auth.backends.ModelBackend')
    messages.success(request, f'Switched demo view to {demo_user.get_role_display()}.')
    return redirect('core:dashboard')


@login_required
def dashboard(request):
    """Role-specific School Dashboard powered by real database data."""
    profile = SchoolProfile.get_solo()
    user = request.user
    today = timezone.localdate()

    all_modules = [
        {
            'title_en': 'Students & Admissions',
            'title_hi': 'छात्र एवं प्रवेश',
            'desc_en': 'Admissions, student profiles (Classes 1–8), roll numbers.',
            'desc_hi': 'प्रवेश, छात्र विवरण (कक्षा 1–8), रोल नंबर।',
            'icon': 'bi-people-fill',
            'roles': (User.Role.PRINCIPAL, User.Role.TEACHER, User.Role.OFFICE_STAFF),
            'url_name': 'students:list',
            'phase': 'Active',
        },
        {
            'title_en': 'Daily Attendance',
            'title_hi': 'दैनिक उपस्थिति',
            'desc_en': 'Online & offline class-wise attendance marking and register.',
            'desc_hi': 'ऑनलाइन एवं ऑफलाइन दैनिक उपस्थिति और रजिस्टर।',
            'icon': 'bi-calendar-check-fill',
            'roles': (User.Role.PRINCIPAL, User.Role.TEACHER, User.Role.OFFICE_STAFF),
            'url_name': 'attendance:mark',
            'phase': 'Active',
        },
        {
            'title_en': 'Fees & Receipts',
            'title_hi': 'शुल्क एवं रसीद',
            'desc_en': 'Monthly tuition fee, separate admission fee, printable receipts.',
            'desc_hi': 'मासिक शुल्क, अलग प्रवेश शुल्क, प्रिंट करने योग्य रसीदें।',
            'icon': 'bi-cash-coin',
            'roles': (User.Role.PRINCIPAL, User.Role.OFFICE_STAFF),
            'url_name': 'fees:list',
            'phase': 'Active',
        },
        {
            'title_en': 'Exams & Report Cards',
            'title_hi': 'परीक्षा एवं रिपोर्ट कार्ड',
            'desc_en': '4 exams/year, marks entry, and printable report cards.',
            'desc_hi': 'वर्ष में 4 परीक्षाएं, अंक प्रविष्टि और रिपोर्ट कार्ड।',
            'icon': 'bi-journal-check',
            'roles': (User.Role.PRINCIPAL, User.Role.TEACHER, User.Role.OFFICE_STAFF),
            'url_name': 'exams:list',
            'phase': 'Active',
        },
        {
            'title_en': 'Teachers Directory',
            'title_hi': 'शिक्षक प्रबंधन',
            'desc_en': '15 teachers directory, subjects, and class assignments (1–8).',
            'desc_hi': '15 शिक्षकों की सूची, विषय और कक्षा आवंटन (1–8)।',
            'icon': 'bi-person-workspace',
            'roles': (User.Role.PRINCIPAL, User.Role.TEACHER, User.Role.OFFICE_STAFF),
            'url_name': 'teachers:list',
            'phase': 'Active',
        },
        {
            'title_en': 'Class-wise Timetable',
            'title_hi': 'कक्षा-वार समय-सारणी',
            'desc_en': 'Monday–Saturday weekly period timetable for Classes 1–8.',
            'desc_hi': 'कक्षा 1–8 के लिए सोमवार से शनिवार समय-सारणी।',
            'icon': 'bi-clock-history',
            'roles': (User.Role.PRINCIPAL, User.Role.TEACHER, User.Role.OFFICE_STAFF),
            'url_name': 'timetable:view',
            'phase': 'Active',
        },
        {
            'title_en': 'School Reports',
            'title_hi': 'विद्यालय रिपोर्ट',
            'desc_en': 'Class strength, today attendance, and fee collection summary.',
            'desc_hi': 'कक्षा संख्या, आज की उपस्थिति और शुल्क संग्रह सारांश।',
            'icon': 'bi-graph-up-arrow',
            'roles': (User.Role.PRINCIPAL, User.Role.OFFICE_STAFF),
            'url_name': 'core:reports',
            'phase': 'Active',
        },
        {
            'title_en': 'Notices & Announcements',
            'title_hi': 'सूचना एवं घोषणाएं',
            'desc_en': 'Publish notices to the public website and ERP dashboard.',
            'desc_hi': 'सार्वजनिक वेबसाइट और ERP पर सूचनाएं प्रकाशित करें।',
            'icon': 'bi-megaphone-fill',
            'roles': (User.Role.PRINCIPAL, User.Role.OFFICE_STAFF),
            'url_name': 'core:notice_list',
            'phase': 'Active',
        },
        {
            'title_en': 'School Profile & Settings',
            'title_hi': 'विद्यालय प्रोफ़ाइल एवं सेटिंग्स',
            'desc_en': 'US Public School configuration, logo, and academic year.',
            'desc_hi': 'यू एस पब्लिक स्कूल विवरण, लोगो और शैक्षणिक सत्र।',
            'icon': 'bi-building-check',
            'roles': (User.Role.PRINCIPAL, User.Role.TEACHER, User.Role.OFFICE_STAFF),
            'url_name': 'core:school_profile',
            'phase': 'Active',
        },
    ]

    visible_modules = [
        m for m in all_modules
        if user.is_superuser or user.is_director or user.role in m['roles']
    ]

    recent_notices = Notice.objects.filter(is_published=True)[:4]
    upcoming_exams = Exam.objects.filter(academic_year=profile.current_academic_year).order_by('exam_number')

    fee_overview = None
    today_attendance = None
    teacher_data = None
    office_data = None

    if user.is_principal or user.is_director:
        fee_map = {fs.school_class_id: fs.monthly_tuition_fee for fs in FeeStructure.objects.all()}
        active_students = Student.objects.filter(is_active=True).values('school_class_id')
        monthly_expected = sum((fee_map.get(s['school_class_id'], Decimal('0.00')) for s in active_students), Decimal('0.00'))
        monthly_collected = (
            FeePayment.objects.filter(
                fee_type=FeePayment.FeeType.MONTHLY,
                billing_month=today.month,
                billing_year=today.year,
            ).aggregate(total=Sum('amount_paid'))['total']
            or Decimal('0.00')
        )
        monthly_pending = max(Decimal('0.00'), monthly_expected - monthly_collected)
        total_collected_all = FeePayment.objects.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0.00')
        collection_pct = round((float(monthly_collected) / float(monthly_expected)) * 100, 1) if monthly_expected > 0 else 0
        fee_overview = {
            'month_label': today.strftime('%B %Y'),
            'monthly_expected': monthly_expected,
            'monthly_collected': monthly_collected,
            'monthly_pending': monthly_pending,
            'total_collected_all': total_collected_all,
            'collection_pct': collection_pct,
        }
        today_attendance = AttendanceRecord.objects.filter(date=today).aggregate(
            present=Count('id', filter=Q(status=AttendanceRecord.Status.PRESENT)),
            total=Count('id'),
        )
    elif user.is_teacher:
        teacher_profile = getattr(user, 'teacher_profile', None)
        assigned_classes = list(teacher_profile.assigned_classes.order_by('number')) if teacher_profile else []
        class_ids = [c.id for c in assigned_classes]

        student_counts = dict(
            Student.objects.filter(school_class_id__in=class_ids, is_active=True)
            .values_list('school_class_id')
            .annotate(c=Count('id'))
        )
        marked_counts = dict(
            AttendanceRecord.objects.filter(school_class_id__in=class_ids, date=today)
            .values_list('school_class_id')
            .annotate(c=Count('id'))
        )
        class_attendance = [
            {
                'cls': cls,
                'total': student_counts.get(cls.id, 0),
                'marked': marked_counts.get(cls.id, 0),
            }
            for cls in assigned_classes
        ]

        pending_marks_count = 0
        subject_count = Subject.objects.count()
        if class_ids and subject_count:
            exam_ids = list(upcoming_exams.values_list('id', flat=True))
            entered_map = {
                (row['exam_id'], row['student__school_class_id']): row['c']
                for row in ExamMark.objects.filter(
                    exam_id__in=exam_ids,
                    student__school_class_id__in=class_ids,
                    student__is_active=True,
                )
                .values('exam_id', 'student__school_class_id')
                .annotate(c=Count('id'))
            }
            for cls_id in class_ids:
                cls_students = student_counts.get(cls_id, 0)
                if cls_students:
                    for ex_id in exam_ids:
                        if entered_map.get((ex_id, cls_id), 0) < cls_students * subject_count:
                            pending_marks_count += 1

        teacher_data = {
            'assigned_classes': assigned_classes,
            'class_attendance': class_attendance,
            'pending_marks_tasks': pending_marks_count,
        }
    elif user.is_office_staff:
        recent_admissions = Student.objects.filter(is_active=True).select_related('school_class').order_by('-admission_date', '-id')[:5]
        recent_receipts = FeePayment.objects.select_related('student').order_by('-payment_date', '-id')[:5]
        paid_ids = FeePayment.objects.filter(
            fee_type=FeePayment.FeeType.MONTHLY,
            billing_month=today.month,
            billing_year=today.year,
        ).values_list('student_id', flat=True)
        pending_due_count = Student.objects.filter(is_active=True).exclude(id__in=paid_ids).count()
        total_collected = FeePayment.objects.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0.00')
        office_data = {
            'recent_admissions': recent_admissions,
            'recent_receipts': recent_receipts,
            'pending_due_count': pending_due_count,
            'total_collected': total_collected,
        }

    return render(
        request,
        'core/dashboard.html',
        {
            'profile': profile,
            'modules': visible_modules,
            'active_students_count': Student.objects.filter(is_active=True).count(),
            'active_teachers_count': Teacher.objects.filter(is_active=True).count(),
            'fee_overview': fee_overview,
            'today_attendance': today_attendance,
            'recent_notices': recent_notices,
            'upcoming_exams': upcoming_exams,
            'teacher_data': teacher_data,
            'office_data': office_data,
        },
    )


@login_required
def school_profile_view(request):
    """Display US Public School profile and system configuration."""
    profile = SchoolProfile.get_solo()
    return render(request, 'core/school_profile.html', {'profile': profile})


@role_required(User.Role.PRINCIPAL)
def school_profile_edit(request):
    """Edit school administration settings (Director & Principal only)."""
    profile = SchoolProfile.get_solo()
    form = SchoolProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'School settings updated successfully.')
        return redirect('core:school_profile')
    return render(request, 'core/school_profile_form.html', {'form': form})


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def notice_manage_list(request):
    """List and manage notices in ERP."""
    notices = Notice.objects.all()
    return render(request, 'core/notice_manage.html', {'notices': notices})


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def notice_create(request):
    """Create a new notice in ERP."""
    form = NoticeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Notice saved successfully.')
        return redirect('core:notice_list')
    return render(request, 'core/notice_form.html', {'form': form})


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
@require_POST
def notice_toggle_publish(request, pk):
    """Publish or unpublish a notice."""
    notice = Notice.objects.filter(pk=pk).first()
    if notice:
        notice.is_published = not notice.is_published
        notice.save(update_fields=['is_published'])
        messages.success(request, f'Notice "{notice.title}" updated.')
    return redirect('core:notice_list')


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def reports_view(request):
    """Central Reports Centre (Principal, Director & Office Staff)."""
    profile = SchoolProfile.get_solo()
    today = timezone.localdate()

    class_strength = SchoolClass.objects.annotate(
        student_count=Count('students', filter=Q(students__is_active=True))
    ).order_by('number')

    attendance_today = AttendanceRecord.objects.filter(date=today).aggregate(
        present=Count('id', filter=Q(status=AttendanceRecord.Status.PRESENT)),
        absent=Count('id', filter=Q(status=AttendanceRecord.Status.ABSENT)),
        leave=Count('id', filter=Q(status=AttendanceRecord.Status.LEAVE)),
        total=Count('id'),
    )

    fee_summary = FeePayment.objects.aggregate(
        total=Sum('amount_paid'),
        monthly=Sum('amount_paid', filter=Q(fee_type=FeePayment.FeeType.MONTHLY)),
        admission=Sum('amount_paid', filter=Q(fee_type=FeePayment.FeeType.ADMISSION)),
    )

    class_fee_summary = (
        FeePayment.objects.values('student__school_class__name_en')
        .annotate(total=Sum('amount_paid'), count=Count('id'))
        .order_by('student__school_class__number')
    )
    date_fee_summary = (
        FeePayment.objects.values('payment_date')
        .annotate(total=Sum('amount_paid'), count=Count('id'))
        .order_by('-payment_date')[:10]
    )

    teacher_allocations = Teacher.objects.filter(is_active=True).prefetch_related('assigned_classes')
    exams = Exam.objects.filter(academic_year=profile.current_academic_year).order_by('exam_number')

    return render(
        request,
        'core/reports.html',
        {
            'profile': profile,
            'today': today,
            'total_students': Student.objects.filter(is_active=True).count(),
            'total_teachers': Teacher.objects.filter(is_active=True).count(),
            'class_strength': class_strength,
            'attendance_today': attendance_today,
            'fee_summary': fee_summary,
            'class_fee_summary': class_fee_summary,
            'date_fee_summary': date_fee_summary,
            'teacher_allocations': teacher_allocations,
            'exams': exams,
        },
    )


@role_required(User.Role.PRINCIPAL)
def backup_database_view(request):
    """Download a consistent snapshot of the local SQLite database (Principal only)."""
    db_path = settings.DATABASES['default']['NAME']
    today_str = timezone.localdate().isoformat()
    fd, tmp_path = tempfile.mkstemp(suffix='.sqlite3')
    os.close(fd)
    try:
        src = sqlite3.connect(db_path)
        dst = sqlite3.connect(tmp_path)
        src.backup(dst)
        dst.close()
        src.close()
        with open(tmp_path, 'rb') as f:
            data = f.read()
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    response = HttpResponse(data, content_type='application/x-sqlite3')
    response['Content-Disposition'] = f'attachment; filename="gramschool-backup-{today_str}.sqlite3"'
    return response
