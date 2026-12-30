from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.models import User
from apps.core.permissions import role_required
from apps.students.models import SchoolClass, Student

from .models import Exam, ExamMark, Subject


def _get_allowed_classes(user):
    if user.is_principal or user.is_office_staff:
        return SchoolClass.objects.all()
    teacher_profile = getattr(user, 'teacher_profile', None)
    if teacher_profile is not None:
        return teacher_profile.assigned_classes.all().order_by('number')
    return SchoolClass.objects.none()


def _compute_grade(percentage: float) -> str:
    if percentage >= 90:
        return 'A+'
    if percentage >= 75:
        return 'A'
    if percentage >= 60:
        return 'B'
    if percentage >= 45:
        return 'C'
    if percentage >= 33:
        return 'D'
    return 'F'


@login_required
def exam_list(request):
    """List the 4 exams of the academic year with links to marks and results."""
    exams = Exam.objects.all()
    can_enter_marks = request.user.is_principal or request.user.is_teacher
    return render(
        request,
        'exams/exam_list.html',
        {
            'exams': exams,
            'can_enter_marks': can_enter_marks,
        },
    )


@role_required(User.Role.PRINCIPAL, User.Role.TEACHER)
def marks_entry(request):
    """Enter or update subject marks for a class in an exam (Principal & Teachers)."""
    exams = Exam.objects.all()
    subjects = Subject.objects.all()
    allowed_classes = _get_allowed_classes(request.user)

    exam_id = request.POST.get('exam_id') or request.GET.get('exam_id', '')
    class_id = request.POST.get('class_id') or request.GET.get('class_id', '')
    subject_id = request.POST.get('subject_id') or request.GET.get('subject_id', '')

    selected_exam = exams.filter(id=int(exam_id)).first() if str(exam_id).isdigit() else exams.first()
    selected_subject = subjects.filter(id=int(subject_id)).first() if str(subject_id).isdigit() else subjects.first()

    selected_class = None
    if str(class_id).isdigit():
        selected_class = allowed_classes.filter(id=int(class_id)).first()
        if selected_class is None and SchoolClass.objects.filter(id=int(class_id)).exists():
            raise PermissionDenied('You can only enter marks for your assigned classes.')
    elif allowed_classes.exists():
        selected_class = allowed_classes.first()

    students = Student.objects.none()
    existing_marks = {}
    if selected_exam and selected_class and selected_subject:
        students = Student.objects.filter(school_class=selected_class, is_active=True).order_by('roll_number', 'full_name')
        marks_qs = ExamMark.objects.filter(
            exam=selected_exam,
            subject=selected_subject,
            student__in=students,
        )
        existing_marks = {m.student_id: m.marks_obtained for m in marks_qs}

    if request.method == 'POST' and selected_exam and selected_class and selected_subject:
        saved_count = 0
        with transaction.atomic():
            for student in students:
                raw_val = request.POST.get(f'marks_{student.id}', '').strip()
                if raw_val == '':
                    continue
                try:
                    val = Decimal(raw_val)
                except InvalidOperation:
                    continue
                if val < 0:
                    val = Decimal('0')
                if val > selected_subject.max_marks:
                    val = Decimal(selected_subject.max_marks)
                ExamMark.objects.update_or_create(
                    exam=selected_exam,
                    student=student,
                    subject=selected_subject,
                    defaults={
                        'marks_obtained': val,
                        'entered_by': request.user,
                    },
                )
                saved_count += 1

        messages.success(
            request,
            f'Saved marks for {selected_class.name_en} — {selected_subject.name_en} ({saved_count} students).',
        )
        return redirect(
            f"{request.path}?exam_id={selected_exam.id}&class_id={selected_class.id}&subject_id={selected_subject.id}"
        )

    rows = [
        {'student': s, 'marks': existing_marks.get(s.id, '')}
        for s in students
    ]

    return render(
        request,
        'exams/marks_entry.html',
        {
            'exams': exams,
            'subjects': subjects,
            'allowed_classes': allowed_classes,
            'selected_exam': selected_exam,
            'selected_class': selected_class,
            'selected_subject': selected_subject,
            'rows': rows,
        },
    )


@login_required
def exam_results(request, exam_id):
    """Class-wise marks-based result sheet with percentage, grade, and rank."""
    exam = get_object_or_404(Exam, pk=exam_id)
    allowed_classes = _get_allowed_classes(request.user)
    class_id = request.GET.get('class_id', '')

    if class_id.isdigit():
        selected_class = allowed_classes.filter(id=int(class_id)).first()
        if selected_class is None and SchoolClass.objects.filter(id=int(class_id)).exists():
            raise PermissionDenied('You can only view results for your assigned classes.')
    else:
        selected_class = allowed_classes.first()

    subjects = list(Subject.objects.all())
    results = []

    if selected_class:
        students = Student.objects.filter(school_class=selected_class, is_active=True).order_by('roll_number', 'full_name')
        marks_qs = ExamMark.objects.filter(exam=exam, student__in=students).select_related('subject')
        marks_by_student = {}
        for m in marks_qs:
            marks_by_student.setdefault(m.student_id, {})[m.subject_id] = m

        for student in students:
            s_marks = marks_by_student.get(student.id, {})
            total_obtained = Decimal('0')
            total_max = 0
            passed_all = True
            subject_cells = []
            for subj in subjects:
                mark_obj = s_marks.get(subj.id)
                if mark_obj is not None:
                    total_obtained += mark_obj.marks_obtained
                    total_max += subj.max_marks
                    if mark_obj.marks_obtained < subj.pass_marks:
                        passed_all = False
                    subject_cells.append(mark_obj.marks_obtained)
                else:
                    subject_cells.append(None)

            pct = round((float(total_obtained) / total_max) * 100, 2) if total_max > 0 else 0.0
            status = 'PASS' if (total_max > 0 and passed_all) else ('FAIL' if total_max > 0 else 'PENDING')
            results.append({
                'student': student,
                'subject_cells': subject_cells,
                'total_obtained': total_obtained,
                'total_max': total_max,
                'percentage': pct,
                'grade': _compute_grade(pct) if total_max > 0 else '—',
                'status': status,
            })

        # Compute rank among students with marks
        ranked = sorted(
            [r for r in results if r['total_max'] > 0],
            key=lambda x: x['percentage'],
            reverse=True,
        )
        for idx, item in enumerate(ranked, start=1):
            item['rank'] = idx

    return render(
        request,
        'exams/exam_results.html',
        {
            'exam': exam,
            'allowed_classes': allowed_classes,
            'selected_class': selected_class,
            'subjects': subjects,
            'results': results,
        },
    )


@login_required
def report_card(request, exam_id, student_id):
    """Printable report card for an individual student."""
    exam = get_object_or_404(Exam, pk=exam_id)
    student = get_object_or_404(Student.objects.select_related('school_class'), pk=student_id)
    allowed_classes = _get_allowed_classes(request.user)
    if not allowed_classes.filter(id=student.school_class_id).exists():
        raise PermissionDenied('You can only view report cards for your assigned classes.')

    subjects = Subject.objects.all()
    marks_map = {
        m.subject_id: m.marks_obtained
        for m in ExamMark.objects.filter(exam=exam, student=student)
    }

    rows = []
    total_obtained = Decimal('0')
    total_max = 0
    passed_all = True

    for subj in subjects:
        obtained = marks_map.get(subj.id)
        if obtained is not None:
            total_obtained += obtained
            total_max += subj.max_marks
            is_pass = obtained >= subj.pass_marks
            if not is_pass:
                passed_all = False
        else:
            is_pass = None
        rows.append({
            'subject': subj,
            'obtained': obtained,
            'is_pass': is_pass,
        })

    pct = round((float(total_obtained) / total_max) * 100, 2) if total_max > 0 else 0.0
    grade = _compute_grade(pct) if total_max > 0 else '—'
    overall_status = 'PASS' if (total_max > 0 and passed_all) else ('FAIL' if total_max > 0 else 'PENDING')

    return render(
        request,
        'exams/report_card.html',
        {
            'exam': exam,
            'student': student,
            'rows': rows,
            'total_obtained': total_obtained,
            'total_max': total_max,
            'percentage': pct,
            'grade': grade,
            'overall_status': overall_status,
        },
    )
