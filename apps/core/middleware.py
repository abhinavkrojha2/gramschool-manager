from django.conf import settings
from django.contrib.auth import get_user_model, login


class DemoAutoLoginMiddleware:
    """Automatically sign in a demo user when DEMO_MODE is enabled."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            getattr(settings, 'DEMO_MODE', False)
            and request.path.startswith('/erp/')
            and not request.path.startswith('/erp/login')
            and not request.path.startswith('/erp/demo-login')
        ):
            if not request.user.is_authenticated:
                User = get_user_model()
                demo_username = request.session.get('demo_username', 'demo_principal')
                demo_user = User.objects.filter(username=demo_username, is_active=True).first()
                if demo_user is None and demo_username == 'demo_principal':
                    demo_user, created = User.objects.get_or_create(
                        username='demo_principal',
                        defaults={
                            'first_name': 'Manmohan',
                            'last_name': 'Ojha',
                            'role': 'PRINCIPAL',
                            'is_staff': True,
                            'is_superuser': True,
                        },
                    )
                    if created:
                        demo_user.set_unusable_password()
                        demo_user.save()
                if demo_user is not None:
                    login(request, demo_user, backend='django.contrib.auth.backends.ModelBackend')
        return self.get_response(request)
