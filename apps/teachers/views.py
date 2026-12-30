from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.models import User
from apps.core.permissions import role_required
from apps.students.models import SchoolClass

from .forms import TeacherForm
from .models import Teacher


def _generate_next_employee_code() -> str:
    count = Teacher.objects.count() + 1
    while Teacher.objects.filter(employee_code=f'USPS-T-{count:02d}').exists():
        count += 1
    return f'USPS-T-{count:02d}'


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF, User.Role.TEACHER)
def teacher_list(request):
    """Display searchable teacher directory (Teachers only see their own profile)."""
    query = request.GET.get('q', '').strip()
    class_id = request.GET.get('class_id', '').strip()
    status = request.GET.get('status', 'active').strip()

    teachers = Teacher.objects.prefetch_related('assigned_classes')
    if request.user.is_teacher and not (request.user.is_principal or request.user.is_office_staff):
        teachers = teachers.filter(user=request.user)

    if status == 'active':
        teachers = teachers.filter(is_active=True)
    elif status == 'inactive':
        teachers = teachers.filter(is_active=False)

    if class_id.isdigit():
        teachers = teachers.filter(assigned_classes__id=int(class_id)).distinct()

    if query:
        teachers = teachers.filter(
            Q(full_name__icontains=query)
            | Q(employee_code__icontains=query)
            | Q(subject_specialization__icontains=query)
            | Q(phone__icontains=query)
        )

    return render(
        request,
        'teachers/teacher_list.html',
        {
            'teachers': teachers,
            'classes': SchoolClass.objects.all(),
            'query': query,
            'selected_class': int(class_id) if class_id.isdigit() else None,
            'selected_status': status,
            'can_manage': request.user.is_principal,
            'total_count': teachers.count(),
        },
    )


@role_required(User.Role.PRINCIPAL)
def teacher_add(request):
    """Add a new teacher (Principal only)."""
    form = TeacherForm(
        request.POST or None,
        initial={'employee_code': _generate_next_employee_code(), 'is_active': True},
    )
    if request.method == 'POST' and form.is_valid():
        teacher = form.save()
        messages.success(request, f'Teacher added: {teacher.full_name} ({teacher.employee_code})')
        return redirect('teachers:detail', pk=teacher.pk)

    return render(request, 'teachers/teacher_form.html', {'form': form, 'is_edit': False})


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF, User.Role.TEACHER)
def teacher_detail(request, pk):
    """Display teacher profile (Teachers cannot view other teachers' restricted info)."""
    teacher = get_object_or_404(Teacher.objects.prefetch_related('assigned_classes'), pk=pk)
    if request.user.is_teacher and not (request.user.is_principal or request.user.is_office_staff):
        if teacher.user_id != request.user.id:
            raise PermissionDenied('You can only view your own teacher profile.')
    return render(
        request,
        'teachers/teacher_detail.html',
        {'teacher': teacher, 'can_manage': request.user.is_principal},
    )


@role_required(User.Role.PRINCIPAL)
def teacher_edit(request, pk):
    """Edit teacher details and class assignments (Principal only)."""
    teacher = get_object_or_404(Teacher, pk=pk)
    form = TeacherForm(request.POST or None, instance=teacher)
    if request.method == 'POST' and form.is_valid():
        teacher = form.save()
        messages.success(request, f'Updated teacher: {teacher.full_name}.')
        return redirect('teachers:detail', pk=teacher.pk)

    return render(
        request,
        'teachers/teacher_form.html',
        {'form': form, 'teacher': teacher, 'is_edit': True},
    )
