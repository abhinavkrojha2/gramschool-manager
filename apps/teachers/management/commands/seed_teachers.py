from datetime import date

from django.core.management.base import BaseCommand

from apps.core.models import User
from apps.students.models import SchoolClass
from apps.teachers.models import Teacher


class Command(BaseCommand):
    help = 'Seed 15 dummy teachers for U S Public School.'

    def handle(self, *args, **options):
        classes = list(SchoolClass.objects.order_by('number'))
        teacher1_user = User.objects.filter(username='teacher1').first()

        dummy_teachers = [
            ('Sunita Devi', 'M.A., B.Ed.', 'Hindi & Sanskrit', [1, 2, 3]),
            ('Rakesh Kumar Singh', 'B.Sc., B.Ed.', 'Mathematics', [4, 5, 6]),
            ('Anita Kumari', 'B.A., D.El.Ed.', 'English', [1, 2, 4]),
            ('Manoj Kumar Yadav', 'M.Sc., B.Ed.', 'Science', [6, 7, 8]),
            ('Priyanka Sharma', 'B.A., B.Ed.', 'Social Studies', [5, 6, 7]),
            ('Dinesh Prasad', 'B.Sc., D.El.Ed.', 'Mathematics', [1, 2, 3]),
            ('Kavita Mishra', 'M.A., B.Ed.', 'Hindi', [4, 5, 6]),
            ('Suresh Paswan', 'B.A., D.El.Ed.', 'Social Studies', [3, 4]),
            ('Rekha Verma', 'B.Sc., B.Ed.', 'Science', [3, 4, 5]),
            ('Md. Tariq Ansari', 'M.A., B.Ed.', 'English', [6, 7, 8]),
            ('Poonam Gupta', 'B.A., D.El.Ed.', 'General & EVS', [1, 2]),
            ('Ashok Kumar Tiwari', 'M.A., B.Ed.', 'Sanskrit & Hindi', [7, 8]),
            ('Neha Kumari', 'B.Sc., D.El.Ed.', 'Computer & Math', [5, 6, 7, 8]),
            ('Vinod Kumar Sah', 'B.A., B.Ed.', 'Physical Education', [1, 2, 3, 4]),
            ('Suman Jha', 'B.A., D.El.Ed.', 'English & Drawing', [3, 4, 5]),
        ]

        class_map = {c.number: c for c in classes}
        created_count = 0

        for idx, (name, qual, subj, class_nums) in enumerate(dummy_teachers, start=1):
            code = f'USPS-T-{idx:02d}'
            defaults = {
                'full_name': name,
                'phone': f'980200{idx:04d}',
                'qualification': qual,
                'subject_specialization': subj,
                'joining_date': date(2023 + (idx % 3), (idx % 12) + 1, 1),
                'is_active': True,
            }
            if idx == 1 and teacher1_user:
                defaults['user'] = teacher1_user

            teacher, created = Teacher.objects.get_or_create(
                employee_code=code,
                defaults=defaults,
            )
            if created:
                created_count += 1
                assigned = [class_map[n] for n in class_nums if n in class_map]
                if assigned:
                    teacher.assigned_classes.set(assigned)

        self.stdout.write(
            self.style.SUCCESS(
                f'Dummy teachers seeded: {created_count} created (total {Teacher.objects.count()}).'
            )
        )
