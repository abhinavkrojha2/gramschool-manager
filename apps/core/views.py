import os
import sqlite3
import tempfile

from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import SchoolProfile, User
from .permissions import role_required
from apps.attendance.models import AttendanceRecord
from apps.fees.models import FeePayment, FeeStructure
from apps.students.models import SchoolClass, Student
from apps.teachers.models import Teacher


def login_view(request):
    """Authenticate Principal, Teacher, or Office Staff (bypassed in DEMO_MODE)."""
    if getattr(settings, 'DEMO_MODE', False):
        return redirect('core:dashboard')

    if request.user.is_authenticated:
        return redirect('core:dashboard')

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect(request.GET.get('next') or 'core:dashboard')

    if request.method == 'POST' and form.errors:
        messages.error(request, 'Invalid username or password. / अमान्य उपयोगकर्ता नाम या पासवर्ड।')

    return render(request, 'core/login.html', {'form': form})


@require_POST
def logout_view(request):
    """Log out the current user."""
    logout(request)
    return redirect('core:login')


def switch_language(request, lang):
    """Toggle UI language between English ('en') and Hindi ('hi')."""
    if lang in ('en', 'hi'):
        request.session['ui_lang'] = lang
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER') or '/'
    return redirect(next_url)


def switch_demo_role(request, username):
    """Switch active demo user role when DEMO_MODE is enabled."""
    if getattr(settings, 'DEMO_MODE', False) and username in ('director', 'principal', 'teacher1', 'office1'):
        demo_user = User.objects.filter(username=username, is_active=True).first()
        if demo_user is not None:
            request.session['demo_username'] = username
            login(request, demo_user, backend='django.contrib.auth.backends.ModelBackend')
    return redirect('core:dashboard')


@login_required
def dashboard(request):
    """Role-aware School Dashboard foundation."""
    profile = SchoolProfile.get_solo()
    user = request.user

    # Define planned modules with role visibility (no functional modules built yet)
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
            'desc_en': 'Class-wise daily attendance marking and register.',
            'desc_hi': 'कक्षा-वार दैनिक उपस्थिति और रजिस्टर।',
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
            'title_en': 'School Profile & Reports',
            'title_hi': 'विद्यालय प्रोफ़ाइल एवं रिपोर्ट',
            'desc_en': 'U S Public School configuration and summary reports.',
            'desc_hi': 'यू एस पब्लिक स्कूल विवरण और सारांश रिपोर्ट।',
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

    fee_overview = None
    if user.is_principal or user.is_director:
        today = timezone.localdate()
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

    return render(
        request,
        'core/dashboard.html',
        {
            'profile': profile,
            'modules': visible_modules,
            'active_students_count': Student.objects.filter(is_active=True).count(),
            'active_teachers_count': Teacher.objects.filter(is_active=True).count(),
            'fee_overview': fee_overview,
        },
    )


@login_required
def school_profile_view(request):
    """Display U S Public School profile and system configuration."""
    profile = SchoolProfile.get_solo()
    return render(request, 'core/school_profile.html', {'profile': profile})


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def reports_view(request):
    """School-wide summary reports (Principal & Office Staff)."""
    profile = SchoolProfile.get_solo()
    today = timezone.localdate()

    class_strength = SchoolClass.objects.annotate(
        student_count=Count('students', filter=Q(students__is_active=True))
    ).order_by('number')

    attendance_today = AttendanceRecord.objects.filter(date=today).aggregate(
        present=Count('id', filter=Q(status=AttendanceRecord.Status.PRESENT)),
        total=Count('id'),
    )

    fee_summary = FeePayment.objects.aggregate(
        total=Sum('amount_paid'),
        monthly=Sum('amount_paid', filter=Q(fee_type=FeePayment.FeeType.MONTHLY)),
        admission=Sum('amount_paid', filter=Q(fee_type=FeePayment.FeeType.ADMISSION)),
    )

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
