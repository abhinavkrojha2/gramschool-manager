from django.conf import settings

from .models import SchoolProfile


def school_context(request):
    """Expose school profile, demo_mode flag, and active UI language ('en' or 'hi')."""
    try:
        profile = SchoolProfile.objects.first()
    except Exception:
        profile = None

    ui_lang = request.session.get('ui_lang', 'en')
    if ui_lang not in ('en', 'hi'):
        ui_lang = 'en'

    demo_mode = getattr(settings, 'DEMO_MODE', False)
    return {
        'school_profile': profile,
        'ui_lang': ui_lang,
        'demo_mode': demo_mode,
        'demo_switcher_enabled': demo_mode and getattr(settings, 'DEBUG', False),
    }
