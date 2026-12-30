from django import forms

from apps.students.models import Student

from .models import FeePayment


class FeePaymentForm(forms.ModelForm):
    """Staff-friendly form to collect Monthly or Admission fees."""

    class Meta:
        model = FeePayment
        fields = [
            'student',
            'fee_type',
            'billing_month',
            'billing_year',
            'amount_paid',
            'payment_mode',
            'payment_date',
            'remarks',
        ]
        widgets = {
            'payment_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['student'].queryset = (
            Student.objects.filter(is_active=True)
            .select_related('school_class')
            .order_by('school_class__number', 'roll_number')
        )
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select form-select-lg'
            else:
                field.widget.attrs['class'] = 'form-control form-control-lg'

    def clean(self):
        cleaned = super().clean()
        fee_type = cleaned.get('fee_type')
        student = cleaned.get('student')
        month = cleaned.get('billing_month')
        year = cleaned.get('billing_year')

        if fee_type == FeePayment.FeeType.MONTHLY:
            if not month:
                self.add_error('billing_month', 'Please select a billing month for Monthly Tuition Fee.')
            elif student and year and FeePayment.objects.filter(
                student=student,
                fee_type=FeePayment.FeeType.MONTHLY,
                billing_month=month,
                billing_year=year,
            ).exists():
                raise forms.ValidationError(
                    f'Monthly fee for {student.full_name} for {month}/{year} has already been collected.'
                )
        else:
            cleaned['billing_month'] = None

        return cleaned
