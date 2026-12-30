from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.students.models import SchoolClass

from .validators import validate_image_file


class WebsiteSettings(models.Model):
    """Singleton-style CMS configuration for public website sections."""

    hero_title = models.CharField(max_length=200, default='Welcome to US Public School')
    hero_title_hi = models.CharField(max_length=200, default='यू एस पब्लिक स्कूल में आपका स्वागत है')
    hero_subtitle = models.TextField(
        default='Quality, disciplined, and accessible education for Classes 1 to 8 in Hindi & English medium.'
    )
    hero_subtitle_hi = models.TextField(
        default='कक्षा 1 से 8 तक हिन्दी एवं अंग्रेजी माध्यम में गुणवत्तापूर्ण, अनुशासित और सुलभ शिक्षा।'
    )
    hero_image = models.FileField(
        upload_to='website/', blank=True, null=True, validators=[validate_image_file]
    )

    welcome_title = models.CharField(max_length=200, default='Nurturing Young Minds in West Champaran')
    welcome_title_hi = models.CharField(max_length=200, default='पश्चिम चंपारण में बच्चों के उज्ज्वल भविष्य की नींव')
    welcome_text = models.TextField(
        default='Located in Village Mangalpur Gudaria, Block Nautan, US Public School focuses on strong foundational learning in Hindi and English for Classes 1 to 8.'
    )
    welcome_text_hi = models.TextField(
        default='ग्राम मंगलपुर गुदरिया, प्रखंड नौतन में स्थित यू एस पब्लिक स्कूल कक्षा 1 से 8 तक मजबूत शैक्षणिक आधार प्रदान करता है।'
    )

    about_intro = models.TextField(
        default='US Public School is a private school dedicated to Classes 1 to 8 with structured single-section classrooms and regular 4-exam annual evaluation.'
    )
    about_intro_hi = models.TextField(
        default='यू एस पब्लिक स्कूल कक्षा 1 से 8 तक का एक निजी विद्यालय है, जहाँ वर्ष में 4 परीक्षाओं के माध्यम से नियमित मूल्यांकन होता है।'
    )
    about_history = models.TextField(
        blank=True,
        default='[Editable school history and background — update in Website CMS.]',
    )
    about_history_hi = models.TextField(
        blank=True,
        default='[विद्यालय का इतिहास एवं परिचय — वेबसाइट CMS से संपादित करें।]',
    )
    about_image = models.FileField(
        upload_to='website/', blank=True, null=True, validators=[validate_image_file]
    )

    director_message = models.TextField(
        default='Our goal is to provide every child in our community with a strong academic foundation, disciplined habits, and supportive guidance.'
    )
    director_message_hi = models.TextField(
        default='हमारा लक्ष्य प्रत्येक छात्र को मजबूत शैक्षणिक आधार, अनुशासन और उत्तम मार्गदर्शन प्रदान करना है।'
    )

    why_choose_text = models.TextField(
        default='Structured Classes 1 to 8, bilingual Hindi & English medium, 15 dedicated teachers, and transparent marks-based progress tracking.'
    )
    why_choose_text_hi = models.TextField(
        default='कक्षा 1 से 8 की व्यवस्थित शिक्षा, हिन्दी एवं अंग्रेजी माध्यम, 15 समर्पित शिक्षक और पारदर्शी अंक-आधारित रिपोर्ट कार्ड।'
    )

    academics_intro = models.TextField(
        default='Comprehensive foundational curriculum for Classes 1 to 8 with 4 scheduled examinations every academic year.'
    )
    academics_intro_hi = models.TextField(
        default='कक्षा 1 से 8 तक का सुव्यवस्थित पाठ्यक्रम एवं प्रति शैक्षणिक वर्ष 4 नियमित परीक्षाएं।'
    )

    facilities_intro = models.TextField(
        blank=True,
        default='[Editable school facilities details — add confirmed facilities in Website CMS.]',
    )
    facilities_intro_hi = models.TextField(
        blank=True,
        default='[विद्यालय की सुविधाओं का विवरण — वेबसाइट CMS से जोड़ें।]',
    )

    activities_intro = models.TextField(
        default='Morning assembly, classroom activities, and annual school events supporting overall student development.'
    )
    activities_intro_hi = models.TextField(
        default='प्रार्थना सभा, कक्षा गतिविधियाँ एवं विद्यालय कार्यक्रम जो छात्रों के सर्वांगीण विकास में सहायक हैं।'
    )

    show_facilities_section = models.BooleanField(default=True)
    show_activities_section = models.BooleanField(default=True)
    show_gallery_section = models.BooleanField(default=True)
    show_notices_section = models.BooleanField(default=True)

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Website Settings'
        verbose_name_plural = 'Website Settings'

    def __str__(self) -> str:
        return 'US Public School Website Settings'

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create()
        return obj


class Notice(models.Model):
    """Public school notices and announcements."""

    class Category(models.TextChoices):
        GENERAL = 'GENERAL', 'General / सामान्य'
        EXAM = 'EXAM', 'Examination / परीक्षा'
        ADMISSION = 'ADMISSION', 'Admission / प्रवेश'
        HOLIDAY = 'HOLIDAY', 'Holiday / अवकाश'
        EVENT = 'EVENT', 'Event / कार्यक्रम'

    title = models.CharField(max_length=200)
    title_hi = models.CharField(max_length=200, blank=True)
    category = models.CharField(max_length=15, choices=Category.choices, default=Category.GENERAL)
    content = models.TextField()
    content_hi = models.TextField(blank=True)
    published_date = models.DateField(default=timezone.localdate)
    is_pinned = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_notices'
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='updated_notices'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_pinned', '-published_date', '-id']

    def __str__(self) -> str:
        return self.title


class GalleryItem(models.Model):
    """Public photo gallery items manageable in ERP CMS & Django admin."""

    class Category(models.TextChoices):
        CAMPUS = 'CAMPUS', 'Campus / परिसर'
        CLASSROOM = 'CLASSROOM', 'Classroom / कक्षा'
        EVENTS = 'EVENTS', 'Events / कार्यक्रम'
        SPORTS = 'SPORTS', 'Sports / खेलकूद'
        OTHER = 'OTHER', 'Other / अन्य'

    title = models.CharField(max_length=150)
    title_hi = models.CharField(max_length=150, blank=True)
    category = models.CharField(max_length=15, choices=Category.choices, default=Category.CAMPUS)
    image = models.FileField(
        upload_to='gallery/', blank=True, null=True, validators=[validate_image_file]
    )
    static_image = models.CharField(max_length=200, blank=True)
    caption = models.TextField(blank=True)
    is_published = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_gallery'
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='updated_gallery'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self) -> str:
        return self.title


class AdmissionInquiry(models.Model):
    """Public contact and admission inquiry submitted by parents."""

    student_name = models.CharField(max_length=150)
    parent_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15)
    target_class = models.ForeignKey(
        SchoolClass,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='inquiries',
    )
    message = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = 'Admission Inquiry'
        verbose_name_plural = 'Admission Inquiries'

    def __str__(self) -> str:
        return f"{self.student_name} (Parent: {self.parent_name})"


class WebsiteAuditLog(models.Model):
    """Audit trail for all Website CMS changes."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    action = models.CharField(max_length=20)
    model_name = models.CharField(max_length=50)
    object_id = models.CharField(max_length=30, blank=True)
    summary = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self) -> str:
        return f"{self.action} {self.model_name} ({self.summary})"
