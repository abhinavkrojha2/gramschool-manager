import csv

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Max, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.models import SchoolProfile, User
from apps.core.permissions import role_required
from apps.fees.models import FeePayment

from .forms import StudentForm
from .models import SchoolClass, Student


def _generate_next_admission_number() -> str:
    """Generate a sequential admission number like USPS-2026-001."""
    count = Student.objects.count() + 1
    while Student.objects.filter(admission_number=f'USPS-2026-{count:03d}').exists():
        count += 1
    return f'USPS-2026-{count:03d}'


def _get_allowed_classes(user):
    if user.is_principal or user.is_office_staff or user.is_superuser:
        return SchoolClass.objects.all()
    teacher_profile = getattr(user, 'teacher_profile', None)
    if teacher_profile is not None:
        return teacher_profile.assigned_classes.all().order_by('number')
    return SchoolClass.objects.none()


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF, User.Role.TEACHER)
def student_list(request):
    """Display searchable, class-filterable student directory (scoped for Teachers)."""
    query = request.GET.get('q', '').strip()
    class_id = request.GET.get('class_id', '').strip()
    status = request.GET.get('status', 'active').strip()

    allowed_classes = _get_allowed_classes(request.user)
    students = Student.objects.select_related('school_class').filter(school_class__in=allowed_classes)

    if status == 'active':
        students = students.filter(is_active=True)
    elif status == 'inactive':
        students = students.filter(is_active=False)
    elif status in {c[0] for c in Student.Status.choices}:
        students = students.filter(status=status)

    if class_id.isdigit():
        if not allowed_classes.filter(id=int(class_id)).exists() and SchoolClass.objects.filter(id=int(class_id)).exists():
            raise PermissionDenied('You can only view students in your assigned classes.')
        students = students.filter(school_class_id=int(class_id))

    if query:
        students = students.filter(
            Q(full_name__icontains=query)
            | Q(admission_number__icontains=query)
            | Q(father_name__icontains=query)
            | Q(phone__icontains=query)
        )

    total_count = students.count()
    paginator = Paginator(students, 25)
    page_obj = paginator.get_page(request.GET.get('page'))

    classes = allowed_classes
    can_manage = request.user.is_principal or request.user.is_office_staff

    return render(
        request,
        'students/student_list.html',
        {
            'students': page_obj,
            'page_obj': page_obj,
            'classes': classes,
            'query': query,
            'selected_class': int(class_id) if class_id.isdigit() else None,
            'selected_status': status,
            'can_manage': can_manage,
            'total_count': total_count,
        },
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def student_admit(request):
    """Admit a new student (Principal & Office Staff only)."""
    profile = SchoolProfile.get_solo()
    initial = {
        'admission_number': _generate_next_admission_number(),
        'academic_year': profile.current_academic_year,
        'is_active': True,
    }
    form = StudentForm(request.POST or None, initial=initial)

    if request.method == 'POST' and form.is_valid():
        student = form.save()
        messages.success(
            request,
            f'Student admitted: {student.full_name} ({student.admission_number})',
        )
        return redirect('students:detail', pk=student.pk)

    return render(
        request,
        'students/student_form.html',
        {'form': form, 'is_edit': False},
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF, User.Role.TEACHER)
def student_detail(request, pk):
    """Show detailed student profile (object-level class check for Teachers)."""
    student = get_object_or_404(Student.objects.select_related('school_class'), pk=pk)
    allowed_classes = _get_allowed_classes(request.user)
    if not allowed_classes.filter(id=student.school_class_id).exists():
        raise PermissionDenied('You can only view students in your assigned classes.')
    can_manage = request.user.is_principal or request.user.is_office_staff
    fee_history = (
        FeePayment.objects.filter(student=student).order_by('-payment_date', '-id')
        if can_manage else None
    )
    return render(
        request,
        'students/student_detail.html',
        {'student': student, 'can_manage': can_manage, 'fee_history': fee_history},
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def student_edit(request, pk):
    """Update an existing student record (Principal & Office Staff only)."""
    student = get_object_or_404(Student, pk=pk)
    form = StudentForm(request.POST or None, instance=student)

    if request.method == 'POST' and form.is_valid():
        student = form.save()
        messages.success(request, f'Updated record for {student.full_name}.')
        return redirect('students:detail', pk=student.pk)

    return render(
        request,
        'students/student_form.html',
        {'form': form, 'student': student, 'is_edit': True},
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def student_export_csv(request):
    """Export active students list to UTF-8 BOM CSV for Excel."""

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="usps-students.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Admission No.', 'Class', 'Roll No.', 'Student Name',
        "Father's Name", "Mother's Name", 'Gender', 'Phone', 'Academic Year', 'Status',
    ])

    students = Student.objects.select_related('school_class').order_by('school_class__number', 'roll_number')
    for s in students:
        writer.writerow([
            s.admission_number,
            s.school_class.name_en,
            s.roll_number,
            s.full_name,
            s.father_name,
            s.mother_name,
            s.get_gender_display(),
            s.phone,
            s.academic_year,
            'Active' if s.is_active else 'Inactive',
        ])
    return response


@role_required(User.Role.PRINCIPAL)
def student_promote(request):
    """End-of-year bulk promotion from Class N to Class N+1 (or Graduate Class 8)."""
    classes = SchoolClass.objects.all()
    class_id = request.POST.get('from_class') or request.GET.get('from_class', '')
    from_class = classes.filter(id=int(class_id)).first() if str(class_id).isdigit() else classes.first()
    to_class = SchoolClass.objects.filter(number=from_class.number + 1).first() if from_class else None
    profile = SchoolProfile.get_solo()

    students = (
        Student.objects.filter(school_class=from_class, is_active=True).order_by('roll_number')
        if from_class else Student.objects.none()
    )

    if request.method == 'POST' and from_class:
        selected_ids = request.POST.getlist('student_ids')
        new_year = request.POST.get('new_academic_year', profile.current_academic_year).strip() or profile.current_academic_year
        promoted_count = 0

        if selected_ids:
            with transaction.atomic():
                if to_class:
                    max_roll = (
                        Student.objects.filter(
                            school_class=to_class,
                            academic_year=new_year,
                            is_active=True,
                        ).aggregate(m=Max('roll_number'))['m'] or 0
                    )
                    for s in Student.objects.filter(id__in=selected_ids, school_class=from_class, is_active=True).order_by('roll_number'):
                        max_roll += 1
                        s.school_class = to_class
                        s.academic_year = new_year
                        s.roll_number = max_roll
                        s.save(update_fields=['school_class', 'academic_year', 'roll_number', 'updated_at'])
                        promoted_count += 1
                else:
                    # Class 8 graduation
                    promoted_count = Student.objects.filter(
                        id__in=selected_ids, school_class=from_class, is_active=True
                    ).update(status=Student.Status.PASSED_OUT, is_active=False)

            messages.success(
                request,
                f'Promoted/Graduated {promoted_count} student(s) from {from_class.name_en}.',
            )
            return redirect(f"{request.path}?from_class={from_class.id}")

    return render(
        request,
        'students/student_promote.html',
        {
            'classes': classes,
            'from_class': from_class,
            'to_class': to_class,
            'students': students,
            'default_year': profile.current_academic_year,
        },
    )
