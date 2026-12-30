from django import forms

from .models import Student


class StudentForm(forms.ModelForm):
    """Large-field, staff-friendly form for student admissions and updates."""

    class Meta:
        model = Student
        fields = [
            'admission_number',
            'school_class',
            'roll_number',
            'full_name',
            'father_name',
            'mother_name',
            'gender',
            'date_of_birth',
            'phone',
            'address',
            'admission_date',
            'academic_year',
            'is_active',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'admission_date': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select form-select-lg'
            else:
                field.widget.attrs['class'] = 'form-control form-control-lg'
