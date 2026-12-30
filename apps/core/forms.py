from django import forms

from apps.website.models import Notice

from .models import SchoolProfile


class SchoolProfileForm(forms.ModelForm):
    """Form for Director & Principal to manage school settings."""

    class Meta:
        model = SchoolProfile
        fields = [
            'name',
            'name_hi',
            'address',
            'address_hi',
            'pin_code',
            'phone',
            'email',
            'office_hours',
            'director_name',
            'director_name_hi',
            'principal_name',
            'principal_name_hi',
            'medium',
            'current_academic_year',
            'pass_percentage',
            'logo',
        ]
        widgets = {
            'address': forms.Textarea(attrs={'rows': 2}),
            'address_hi': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control form-control-lg'


class NoticeForm(forms.ModelForm):
    """ERP form to publish school notices (bilingual)."""

    class Meta:
        model = Notice
        fields = [
            'title',
            'title_hi',
            'category',
            'published_date',
            'content',
            'content_hi',
            'is_pinned',
            'is_published',
        ]
        widgets = {
            'published_date': forms.DateInput(attrs={'type': 'date'}),
            'content': forms.Textarea(attrs={'rows': 3}),
            'content_hi': forms.Textarea(attrs={'rows': 3}),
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
