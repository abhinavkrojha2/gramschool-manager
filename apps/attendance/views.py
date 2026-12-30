import json
from datetime import date

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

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

    roster_payload = {
        'class_id': selected_class.id if selected_class else None,
        'class_name': selected_class.name_en if selected_class else '',
        'class_name_hi': selected_class.name_hi if selected_class else '',
        'date': selected_date.isoformat(),
        'students': [
            {
                'id': r['student'].id,
                'roll_number': r['student'].roll_number,
                'full_name': r['student'].full_name,
                'admission_number': r['student'].admission_number,
                'status': r['status'],
                'remarks': r['remarks'],
            }
            for r in student_rows
        ],
    }

    return render(
        request,
        'attendance/mark_attendance.html',
        {
            'allowed_classes': allowed_classes,
            'selected_class': selected_class,
            'selected_date': selected_date,
            'student_rows': student_rows,
            'already_marked_count': len(existing_map),
            'roster_payload_json': json.dumps(roster_payload),
            'can_resolve_conflicts': request.user.is_principal or request.user.is_office_staff,
        },
    )


@role_required(User.Role.PRINCIPAL, User.Role.TEACHER, User.Role.OFFICE_STAFF)
@require_POST
def sync_attendance(request):
    """Idempotent JSON endpoint to synchronize offline attendance with conflict detection."""
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON payload.'}, status=400)

    class_id = payload.get('class_id')
    date_str = str(payload.get('date', ''))
    records_in = payload.get('records', [])
    force_overwrite = bool(payload.get('force_overwrite', False))

    if not str(class_id).isdigit() or not isinstance(records_in, list) or not records_in:
        return JsonResponse({'status': 'error', 'message': 'class_id and records are required.'}, status=400)

    try:
        target_date = date.fromisoformat(date_str)
    except ValueError:
        return JsonResponse({'status': 'error', 'message': 'Invalid date format (YYYY-MM-DD).'}, status=400)

    allowed_classes = _get_allowed_classes(request.user)
    selected_class = allowed_classes.filter(id=int(class_id)).first()
    if selected_class is None:
        return JsonResponse(
            {'status': 'error', 'message': 'Permission denied for this class.'},
            status=403,
        )

    active_students = {
        s.id: s
        for s in Student.objects.filter(school_class=selected_class, is_active=True)
    }
    valid_statuses = {c[0] for c in AttendanceRecord.Status.choices}

    existing_map = {
        rec.student_id: rec
        for rec in AttendanceRecord.objects.filter(
            school_class=selected_class,
            date=target_date,
        ).select_related('marked_by', 'student')
    }

    conflicts = []
    sanitized = []
    for item in records_in:
        sid = item.get('student_id')
        if not str(sid).isdigit() or int(sid) not in active_students:
            continue
        sid = int(sid)
        status_val = item.get('status', AttendanceRecord.Status.PRESENT)
        if status_val not in valid_statuses:
            status_val = AttendanceRecord.Status.PRESENT
        remarks_val = str(item.get('remarks', '')).strip()[:150]
        sanitized.append((active_students[sid], status_val, remarks_val))

        existing = existing_map.get(sid)
        if existing is not None:
            different_user = existing.marked_by_id is not None and existing.marked_by_id != request.user.id
            different_data = existing.status != status_val or (existing.remarks or '') != remarks_val
            if different_user and different_data:
                conflicts.append({
                    'student_id': sid,
                    'student_name': active_students[sid].full_name,
                    'existing_status': existing.status,
                    'existing_by': existing.marked_by.get_full_name() or existing.marked_by.username,
                    'incoming_status': status_val,
                })

    if conflicts and not force_overwrite:
        return JsonResponse(
            {
                'status': 'conflict',
                'message': 'Attendance was already marked by another staff member. Resolution required.',
                'conflicts': conflicts,
            },
            status=409,
        )

    if conflicts and force_overwrite:
        if not (request.user.is_principal or request.user.is_office_staff):
            return JsonResponse(
                {
                    'status': 'error',
                    'message': 'Only Principal, Director, or Office Staff can overwrite conflicting attendance.',
                },
                status=403,
            )

    with transaction.atomic():
        for student, status_val, remarks_val in sanitized:
            AttendanceRecord.objects.update_or_create(
                student=student,
                date=target_date,
                defaults={
                    'school_class': selected_class,
                    'status': status_val,
                    'marked_by': request.user,
                    'remarks': remarks_val,
                },
            )

    return JsonResponse({
        'status': 'ok',
        'saved': len(sanitized),
        'class_id': selected_class.id,
        'date': target_date.isoformat(),
    })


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
