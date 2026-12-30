from django import forms

from apps.core.models import User
from apps.students.models import SchoolClass

from .models import Teacher


class TeacherForm(forms.ModelForm):
    """Form for Principal to add or update teacher profiles and class assignments."""

    assigned_classes = forms.ModelMultipleChoiceField(
        queryset=SchoolClass.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
    )

    class Meta:
        model = Teacher
        fields = [
            'employee_code',
            'full_name',
            'phone',
            'qualification',
            'subject_specialization',
            'assigned_classes',
            'user',
            'joining_date',
            'is_active',
        ]
        widgets = {
            'joining_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['user'].queryset = User.objects.filter(role=User.Role.TEACHER)
        for name, field in self.fields.items():
            if name == 'assigned_classes':
                continue
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select form-select-lg'
            else:
                field.widget.attrs['class'] = 'form-control form-control-lg'
