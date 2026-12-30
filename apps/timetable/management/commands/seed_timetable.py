from datetime import time

from django.core.management.base import BaseCommand

from apps.exams.models import Subject
from apps.students.models import SchoolClass
from apps.teachers.models import Teacher
from apps.timetable.models import TimetableSlot


class Command(BaseCommand):
    help = 'Seed weekly class-wise timetable for Classes 1 to 8.'

    def handle(self, *args, **options):
        classes = list(SchoolClass.objects.order_by('number'))
        subjects = list(Subject.objects.order_by('id'))
        teachers = list(Teacher.objects.filter(is_active=True).order_by('id'))

        if not classes or not subjects:
            self.stdout.write(self.style.WARNING('Classes or Subjects missing; skipping timetable seed.'))
            return

        period_times = [
            (1, time(9, 0), time(9, 45)),
            (2, time(9, 45), time(10, 30)),
            (3, time(10, 30), time(11, 15)),
            (4, time(11, 30), time(12, 15)),
            (5, time(12, 15), time(13, 0)),
            (6, time(13, 0), time(13, 45)),
        ]
        days = [d[0] for d in TimetableSlot.DayOfWeek.choices]

        created_count = 0
        for c_idx, cls in enumerate(classes):
            for d_idx, day in enumerate(days):
                for p_num, s_time, e_time in period_times:
                    subj = subjects[(c_idx + d_idx + p_num) % len(subjects)]
                    teacher = teachers[(c_idx + p_num) % len(teachers)] if teachers else None
                    _, created = TimetableSlot.objects.get_or_create(
                        school_class=cls,
                        day_of_week=day,
                        period_number=p_num,
                        defaults={
                            'start_time': s_time,
                            'end_time': e_time,
                            'subject': subj,
                            'teacher': teacher,
                        },
                    )
                    if created:
                        created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f'Timetable seeded: {created_count} slots created (total {TimetableSlot.objects.count()}).')
        )
