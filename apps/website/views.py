from django.contrib import messages
from django.shortcuts import redirect, render

from apps.core.models import SchoolProfile
from apps.exams.models import Exam, Subject
from apps.fees.models import FeeStructure
from apps.students.models import SchoolClass

from .forms import AdmissionInquiryForm
from .models import GalleryItem, Notice, WebsiteSettings


def home(request):
    """Public homepage for US Public School (14 sections, CMS-driven)."""
    profile = SchoolProfile.get_solo()
    ws = WebsiteSettings.get_solo()
    classes = SchoolClass.objects.order_by('number')
    latest_notices = Notice.objects.filter(is_published=True, is_deleted=False)[:4]
    gallery_preview = GalleryItem.objects.filter(is_published=True, is_deleted=False)[:6]
    return render(
        request,
        'website/home.html',
        {
            'profile': profile,
            'ws': ws,
            'classes': classes,
            'latest_notices': latest_notices,
            'gallery_preview': gallery_preview,
        },
    )


def about(request):
    """Public About Us page."""
    profile = SchoolProfile.get_solo()
    ws = WebsiteSettings.get_solo()
    return render(request, 'website/about.html', {'profile': profile, 'ws': ws})


def academics(request):
    """Public Academics overview (Classes 1-8, subjects, 4 annual exams)."""
    profile = SchoolProfile.get_solo()
    ws = WebsiteSettings.get_solo()
    classes = SchoolClass.objects.order_by('number')
    subjects = Subject.objects.all()
    exams = Exam.objects.filter(academic_year=profile.current_academic_year).order_by('exam_number')
    return render(
        request,
        'website/academics.html',
        {
            'profile': profile,
            'ws': ws,
            'classes': classes,
            'subjects': subjects,
            'exams': exams,
        },
    )


def fees_info(request):
    """Public Fee Structure page (read-only FeeStructure, no private payment data)."""
    profile = SchoolProfile.get_solo()
    structures = FeeStructure.objects.select_related('school_class').order_by('school_class__number')
    return render(request, 'website/fees_info.html', {'profile': profile, 'structures': structures})


def notices(request):
    """Public Notice Board."""
    profile = SchoolProfile.get_solo()
    notice_list = Notice.objects.filter(is_published=True, is_deleted=False)
    return render(request, 'website/notices.html', {'profile': profile, 'notices': notice_list})


def gallery(request):
    """Public School Gallery."""
    profile = SchoolProfile.get_solo()
    category = request.GET.get('category', '').strip()
    items = GalleryItem.objects.filter(is_published=True, is_deleted=False)
    if category in {c[0] for c in GalleryItem.Category.choices}:
        items = items.filter(category=category)
    return render(
        request,
        'website/gallery.html',
        {
            'profile': profile,
            'items': items,
            'categories': GalleryItem.Category.choices,
            'selected_category': category,
        },
    )


def contact(request):
    """Public Contact Us & Admission Inquiry form."""
    profile = SchoolProfile.get_solo()
    form = AdmissionInquiryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request,
            'Thank you! Your admission inquiry has been submitted. / धन्यवाद! आपकी प्रवेश पूछताछ दर्ज कर ली गई है।',
        )
        return redirect('website:contact')

    return render(request, 'website/contact.html', {'profile': profile, 'form': form})
