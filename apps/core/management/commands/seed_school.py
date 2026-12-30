from django.core.management.base import BaseCommand

from apps.core.models import SchoolProfile, User


class Command(BaseCommand):
    help = 'Seed U S Public School profile and dummy role-based demo accounts.'

    def handle(self, *args, **options):
        profile = SchoolProfile.get_solo()
        self.stdout.write(self.style.SUCCESS(f'SchoolProfile ready: {profile.name}'))

        demo_users = [
            {
                'username': 'director',
                'first_name': 'Manmohan',
                'last_name': 'Ojha',
                'role': User.Role.DIRECTOR,
                'is_staff': True,
                'is_superuser': True,
                'password': 'Demo@1234',
            },
            {
                'username': 'principal',
                'first_name': 'Manmohan',
                'last_name': 'Ojha',
                'role': User.Role.PRINCIPAL,
                'is_staff': True,
                'is_superuser': True,
                'password': 'Demo@1234',
            },
            {
                'username': 'teacher1',
                'first_name': 'Sunita',
                'last_name': 'Devi',
                'role': User.Role.TEACHER,
                'is_staff': False,
                'is_superuser': False,
                'password': 'Demo@1234',
            },
            {
                'username': 'office1',
                'first_name': 'Amit',
                'last_name': 'Kumar',
                'role': User.Role.OFFICE_STAFF,
                'is_staff': False,
                'is_superuser': False,
                'password': 'Demo@1234',
            },
        ]

        for data in demo_users:
            password = data.pop('password')
            user, created = User.objects.get_or_create(
                username=data['username'],
                defaults=data,
            )
            if created:
                user.set_password(password)
                user.save()
                self.stdout.write(
                    self.style.SUCCESS(f"Created dummy user: {user.username} ({user.role})")
                )
            else:
                self.stdout.write(f"Dummy user already exists: {user.username}")
