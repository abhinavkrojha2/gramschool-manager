# GramSchool Manager — U S Public School

A simple, bilingual (English & हिन्दी), role-based School Management System built with Django and Bootstrap 5 for **U S Public School**.

## School Profile
- **School Name:** U S Public School (यू एस पब्लिक स्कूल)
- **Director:** Mr. Manmohan Ojha (श्री मनमोहन ओझा)
- **Address:** Village Mangalpur Gudaria, Block Nautan, District West Champaran, Bihar, India — 845438
- **Classes:** 1 to 8 (No separate sections)
- **Medium:** Hindi and English

## Modules Implemented
1. **Student Management & Admissions (`apps/students`)**: Searchable directory, admissions, profile view/edit, CSV export, and end-of-year class promotion.
2. **Teacher Management (`apps/teachers`)**: 15-teacher directory, subjects, and class assignments (Classes 1–8).
3. **Daily Attendance (`apps/attendance`)**: Class-wise daily attendance marking (`Present` / `Absent` / `Leave`), "Mark All Present", and daily reports.
4. **Fee Management (`apps/fees`)**: Class-wise Monthly Tuition & separate Admission Fee structure, fee collection, duplicate-month prevention, printable receipts, Monthly Due Fee report, and CSV export.
5. **Examinations & Report Cards (`apps/exams`)**: 4 exams per academic year, marks entry, class-wise results with percentage/grade/rank, and printable report cards.
6. **Class-wise Timetable (`apps/timetable`)**: Monday–Saturday weekly timetable grid (Periods 1–6).
7. **School Dashboard & Reports (`apps/core`)**: Role-filtered dashboard, school summary reports, bilingual `EN | हिन्दी` toggle, and local SQLite database backup.

## Running Locally (Windows PowerShell)

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

### Demo Mode vs. Login Mode
- Currently `DEMO_MODE = True` in `config/settings.py` so the app opens directly on the Dashboard without a login screen, with a `Principal | Teacher | Office` switcher in the top bar.
- To enable the staff login page, set `DEMO_MODE = False` in `config/settings.py` (dummy demo accounts: `principal`, `teacher1`, `office1` with password `Demo@1234`).

## Running Automated Tests

```powershell
.\.venv\Scripts\python.exe manage.py test
```
