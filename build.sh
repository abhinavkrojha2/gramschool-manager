#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
python manage.py seed_school
python manage.py seed_students
python manage.py seed_teachers
python manage.py seed_fees
python manage.py seed_exams
python manage.py seed_timetable
