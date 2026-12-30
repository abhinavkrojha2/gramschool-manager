from datetime import date

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.core.models import User
from apps.core.permissions import role_required
from apps.students.models import SchoolClass, Student

from .models import AttendanceRecord


def _get_allowed_classes(user):
    """Return SchoolClass queryset accessible to the current user."""
    if user.is_principal or user.is_office_staff:
        return SchoolClass.objects.all()
    teacher_profile = getattr(user, 'teacher_profile', None)
    if teacher_profile is not None:
        return teacher_profile.assigned_classes.all().order_by('number')
    return SchoolClass.objects.none()


def _parse_date(value: str) -> date:
    if value:
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    return timezone.localdate()


@role_required(User.Role.PRINCIPAL, User.Role.TEACHER, User.Role.OFFICE_STAFF)
def mark_attendance(request):
    """Mark or update daily attendance for a class (1–8) and date."""
    allowed_classes = _get_allowed_classes(request.user)
    selected_date = _parse_date(request.GET.get('date') or request.POST.get('date', ''))

    class_id_raw = request.POST.get('class_id') or request.GET.get('class_id', '')
    selected_class = None
    if str(class_id_raw).isdigit():
        selected_class = allowed_classes.filter(id=int(class_id_raw)).first()
        if selected_class is None and SchoolClass.objects.filter(id=int(class_id_raw)).exists():
            raise PermissionDenied('You can only mark attendance for your assigned classes.')
    elif allowed_classes.exists():
        selected_class = allowed_classes.first()

    students = Student.objects.none()
    existing_map = {}

    if selected_class is not None:
        students = Student.objects.filter(school_class=selected_class, is_active=True).order_by('roll_number', 'full_name')
        existing_records = AttendanceRecord.objects.filter(
            school_class=selected_class,
            date=selected_date,
        )
        existing_map = {rec.student_id: rec for rec in existing_records}

    if request.method == 'POST' and selected_class is not None:
        valid_statuses = {c[0] for c in AttendanceRecord.Status.choices}
        saved_count = 0
        with transaction.atomic():
            for student in students:
                status_val = request.POST.get(f'status_{student.id}', AttendanceRecord.Status.PRESENT)
                if status_val not in valid_statuses:
                    status_val = AttendanceRecord.Status.PRESENT
                remarks_val = request.POST.get(f'remarks_{student.id}', '').strip()[:150]
                AttendanceRecord.objects.update_or_create(
                    student=student,
                    date=selected_date,
                    defaults={
                        'school_class': selected_class,
                        'status': status_val,
                        'marked_by': request.user,
                        'remarks': remarks_val,
                    },
                )
                saved_count += 1

        messages.success(
            request,
            f'Saved attendance for {selected_class.name_en} on {selected_date} ({saved_count} students).',
        )
        return redirect(f"{request.path}?class_id={selected_class.id}&date={selected_date.isoformat()}")

    student_rows = [
        {
            'student': s,
            'status': existing_map[s.id].status if s.id in existing_map else AttendanceRecord.Status.PRESENT,
            'remarks': existing_map[s.id].remarks if s.id in existing_map else '',
            'already_marked': s.id in existing_map,
        }
        for s in students
    ]

    return render(
        request,
        'attendance/mark_attendance.html',
        {
            'allowed_classes': allowed_classes,
            'selected_class': selected_class,
            'selected_date': selected_date,
            'student_rows': student_rows,
            'already_marked_count': len(existing_map),
        },
    )


@role_required(User.Role.PRINCIPAL, User.Role.TEACHER, User.Role.OFFICE_STAFF)
def attendance_report(request):
    """View daily attendance summary and register."""
    allowed_classes = _get_allowed_classes(request.user)
    selected_date = _parse_date(request.GET.get('date', ''))
    class_id_raw = request.GET.get('class_id', '')

    records = AttendanceRecord.objects.select_related('student', 'school_class', 'marked_by').filter(
        date=selected_date,
        school_class__in=allowed_classes,
    )

    selected_class = None
    if class_id_raw.isdigit():
        selected_class = allowed_classes.filter(id=int(class_id_raw)).first()
        if selected_class is not None:
            records = records.filter(school_class=selected_class)

    summary = records.aggregate(
        present=Count('id', filter=Q(status=AttendanceRecord.Status.PRESENT)),
        absent=Count('id', filter=Q(status=AttendanceRecord.Status.ABSENT)),
        leave=Count('id', filter=Q(status=AttendanceRecord.Status.LEAVE)),
        total=Count('id'),
    )

    return render(
        request,
        'attendance/attendance_report.html',
        {
            'allowed_classes': allowed_classes,
            'selected_class': selected_class,
            'selected_date': selected_date,
            'records': records,
            'summary': summary,
        },
    )
