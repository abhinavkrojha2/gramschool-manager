import re

from django import forms

from apps.core.models import SchoolProfile
from apps.students.models import SchoolClass

from .models import AdmissionInquiry, GalleryItem, Notice, WebsiteSettings


class AdmissionInquiryForm(forms.ModelForm):
    """Validated public contact & admission inquiry form."""

    class Meta:
        model = AdmissionInquiry
        fields = ['student_name', 'parent_name', 'phone', 'target_class', 'message']
        widgets = {'message': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['target_class'].queryset = SchoolClass.objects.order_by('number')
        self.fields['target_class'].empty_label = 'Select Class (1–8) / कक्षा चुनें'
        for field in self.fields.values():
            cls = 'form-select form-select-lg' if isinstance(field.widget, forms.Select) else 'form-control form-control-lg'
            field.widget.attrs['class'] = cls

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        digits = re.sub(r'\D', '', phone)
        if len(digits) < 10 or len(digits) > 13:
            raise forms.ValidationError('Please enter a valid 10-digit mobile number.')
        return phone


class WebsiteHomepageForm(forms.ModelForm):
    """CMS form for Homepage, About, Academics, Facilities, Activities, and section toggles."""

    class Meta:
        model = WebsiteSettings
        fields = [
            'hero_title', 'hero_title_hi', 'hero_subtitle', 'hero_subtitle_hi', 'hero_image',
            'welcome_title', 'welcome_title_hi', 'welcome_text', 'welcome_text_hi',
            'about_intro', 'about_intro_hi', 'about_history', 'about_history_hi', 'about_image',
            'director_message', 'director_message_hi',
            'why_choose_text', 'why_choose_text_hi',
            'academics_intro', 'academics_intro_hi',
            'facilities_intro', 'facilities_intro_hi',
            'activities_intro', 'activities_intro_hi',
            'show_facilities_section', 'show_activities_section', 'show_gallery_section', 'show_notices_section',
        ]
        widgets = {
            f: forms.Textarea(attrs={'rows': 2})
            for f in (
                'hero_subtitle', 'hero_subtitle_hi', 'welcome_text', 'welcome_text_hi',
                'about_intro', 'about_intro_hi', 'about_history', 'about_history_hi',
                'director_message', 'director_message_hi', 'why_choose_text', 'why_choose_text_hi',
                'academics_intro', 'academics_intro_hi', 'facilities_intro', 'facilities_intro_hi',
                'activities_intro', 'activities_intro_hi',
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            else:
                field.widget.attrs['class'] = 'form-control'


class WebsiteNoticeForm(forms.ModelForm):
    """CMS form for Notices (add/edit/publish)."""

    class Meta:
        model = Notice
        fields = ['title', 'title_hi', 'category', 'published_date', 'content', 'content_hi', 'is_pinned', 'is_published']
        widgets = {
            'published_date': forms.DateInput(attrs={'type': 'date'}),
            'content': forms.Textarea(attrs={'rows': 3}),
            'content_hi': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select form-select-lg'
            else:
                field.widget.attrs['class'] = 'form-control form-control-lg'


class GalleryItemForm(forms.ModelForm):
    """CMS form for Gallery photo uploads and metadata."""

    class Meta:
        model = GalleryItem
        fields = ['title', 'title_hi', 'category', 'image', 'caption', 'is_published']
        widgets = {'caption': forms.Textarea(attrs={'rows': 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select form-select-lg'
            else:
                field.widget.attrs['class'] = 'form-control form-control-lg'


class WebsiteContactForm(forms.ModelForm):
    """CMS form for Office Staff / Principal / Director to update public contact details."""

    class Meta:
        model = SchoolProfile
        fields = ['address', 'address_hi', 'pin_code', 'phone', 'email', 'office_hours']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 2}),
            'address_hi': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control form-control-lg'
