import csv
import json

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.core.models import SchoolProfile, User
from apps.core.permissions import role_required
from apps.students.models import SchoolClass, Student

from .forms import FeePaymentForm
from .models import MONTH_CHOICES, FeePayment, FeeStructure


def _generate_next_receipt_number() -> str:
    count = FeePayment.objects.count() + 1
    while FeePayment.objects.filter(receipt_number=f'USPS-REC-2026-{count:04d}').exists():
        count += 1
    return f'USPS-REC-2026-{count:04d}'


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def fee_list(request):
    """Display fee payments, filters, and collection totals."""
    query = request.GET.get('q', '').strip()
    fee_type = request.GET.get('fee_type', '').strip()
    class_id = request.GET.get('class_id', '').strip()

    payments = FeePayment.objects.select_related('student', 'student__school_class', 'collected_by')

    if fee_type in {c[0] for c in FeePayment.FeeType.choices}:
        payments = payments.filter(fee_type=fee_type)

    if class_id.isdigit():
        payments = payments.filter(student__school_class_id=int(class_id))

    if query:
        payments = payments.filter(
            Q(receipt_number__icontains=query)
            | Q(student__full_name__icontains=query)
            | Q(student__admission_number__icontains=query)
        )

    totals = payments.aggregate(total_amount=Sum('amount_paid'))
    total_count = payments.count()
    paginator = Paginator(payments, 25)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'fees/fee_list.html',
        {
            'payments': page_obj,
            'page_obj': page_obj,
            'classes': SchoolClass.objects.all(),
            'fee_types': FeePayment.FeeType.choices,
            'query': query,
            'selected_fee_type': fee_type,
            'selected_class': int(class_id) if class_id.isdigit() else None,
            'total_amount': totals['total_amount'] or 0,
            'total_count': total_count,
        },
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def fee_collect(request):
    """Collect Monthly Tuition Fee or Separate Admission Fee and issue receipt."""
    today = timezone.localdate()
    profile = SchoolProfile.get_solo()
    initial = {
        'billing_month': today.month,
        'billing_year': today.year,
        'payment_date': today,
    }
    student_id = request.GET.get('student_id', '').strip()
    if student_id.isdigit():
        initial['student'] = int(student_id)

    form = FeePaymentForm(request.POST or None, initial=initial)

    if request.method == 'POST' and form.is_valid():
        payment = form.save(commit=False)
        payment.receipt_number = _generate_next_receipt_number()
        payment.academic_year = profile.current_academic_year
        payment.collected_by = request.user
        payment.save()
        messages.success(request, f'Fee collected. Receipt {payment.receipt_number} generated.')
        return redirect('fees:receipt', pk=payment.pk)

    # Map student_id -> class fee structure for auto-fill JS
    structures = {fs.school_class_id: fs for fs in FeeStructure.objects.all()}
    student_fee_map = {}
    for s in form.fields['student'].queryset:
        fs = structures.get(s.school_class_id)
        if fs:
            student_fee_map[str(s.id)] = {
                'MONTHLY': str(fs.monthly_tuition_fee),
                'ADMISSION': str(fs.admission_fee),
            }

    return render(
        request,
        'fees/fee_collect.html',
        {
            'form': form,
            'student_fee_map_json': json.dumps(student_fee_map),
        },
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def fee_receipt(request, pk):
    """Printable fee receipt for U S Public School."""
    payment = get_object_or_404(
        FeePayment.objects.select_related('student', 'student__school_class', 'collected_by'),
        pk=pk,
    )
    return render(request, 'fees/fee_receipt.html', {'payment': payment})


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def fee_structure_view(request):
    """View (Office Staff) or edit (Principal) class-wise Monthly & Admission fees."""
    classes = SchoolClass.objects.all()
    for cls in classes:
        FeeStructure.objects.get_or_create(school_class=cls)

    structures = FeeStructure.objects.select_related('school_class').order_by('school_class__number')

    if request.method == 'POST':
        if not request.user.is_principal:
            raise PermissionDenied('Only the Principal can update the fee structure.')
        for fs in structures:
            m_val = request.POST.get(f'monthly_{fs.id}')
            a_val = request.POST.get(f'admission_{fs.id}')
            if m_val is not None and a_val is not None:
                fs.monthly_tuition_fee = m_val
                fs.admission_fee = a_val
                fs.save()
        messages.success(request, 'Fee structure updated successfully.')
        return redirect('fees:structure')

    return render(
        request,
        'fees/fee_structure.html',
        {
            'structures': structures,
            'can_edit': request.user.is_principal,
            'months': MONTH_CHOICES,
        },
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def fee_due_report(request):
    """List active students who have not yet paid monthly tuition fee for the selected month/year."""
    today = timezone.localdate()
    month_raw = request.GET.get('month', str(today.month))
    year_raw = request.GET.get('year', str(today.year))
    class_id = request.GET.get('class_id', '').strip()

    month = int(month_raw) if month_raw.isdigit() and 1 <= int(month_raw) <= 12 else today.month
    year = int(year_raw) if year_raw.isdigit() else today.year

    paid_student_ids = FeePayment.objects.filter(
        fee_type=FeePayment.FeeType.MONTHLY,
        billing_month=month,
        billing_year=year,
    ).values_list('student_id', flat=True)

    due_students = (
        Student.objects.filter(is_active=True)
        .exclude(id__in=paid_student_ids)
        .select_related('school_class')
        .order_by('school_class__number', 'roll_number')
    )

    selected_class = None
    if class_id.isdigit():
        selected_class = int(class_id)
        due_students = due_students.filter(school_class_id=selected_class)

    structures = {fs.school_class_id: fs.monthly_tuition_fee for fs in FeeStructure.objects.all()}
    due_rows = [
        {
            'student': s,
            'expected_fee': structures.get(s.school_class_id, 500),
        }
        for s in due_students
    ]

    return render(
        request,
        'fees/fee_due.html',
        {
            'due_rows': due_rows,
            'classes': SchoolClass.objects.all(),
            'months': MONTH_CHOICES,
            'selected_month': month,
            'selected_year': year,
            'selected_class': selected_class,
            'total_due_count': len(due_rows),
        },
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def fee_export_csv(request):
    """Export all fee receipts to UTF-8 BOM CSV for Excel."""
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="usps-fee-receipts.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Receipt No.', 'Date', 'Admission No.', 'Student Name',
        'Class', 'Fee Type', 'Billing Month', 'Billing Year', 'Amount (INR)', 'Mode',
    ])

    payments = FeePayment.objects.select_related('student', 'student__school_class').order_by('-payment_date', '-id')
    for p in payments:
        writer.writerow([
            p.receipt_number,
            p.payment_date,
            p.student.admission_number,
            p.student.full_name,
            p.student.school_class.name_en,
            p.get_fee_type_display(),
            p.get_billing_month_display() if p.billing_month else '',
            p.billing_year,
            p.amount_paid,
            p.get_payment_mode_display(),
        ])
    return response
