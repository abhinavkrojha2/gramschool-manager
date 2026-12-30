from django.conf import settings
from django.contrib.auth import get_user_model, login


class DemoAutoLoginMiddleware:
    """Automatically sign in a demo user when DEMO_MODE is enabled."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(settings, 'DEMO_MODE', False) and not request.path.startswith('/admin/'):
            if not request.user.is_authenticated:
                User = get_user_model()
                demo_username = request.session.get('demo_username', 'principal')
                demo_user = (
                    User.objects.filter(username=demo_username, is_active=True).first()
                    or User.objects.filter(is_active=True).order_by('id').first()
                )
                if demo_user is not None:
                    login(request, demo_user, backend='django.contrib.auth.backends.ModelBackend')
        return self.get_response(request)
