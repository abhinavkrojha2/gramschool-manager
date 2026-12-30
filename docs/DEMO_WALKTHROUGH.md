# US Public School — 11-Step Client Demo Walkthrough

## Pre-Demo Local Setup (Run Once on Local PC)
```powershell
.\.venv\Scripts\python.exe manage.py setup_demo_environment --confirm-demo
.\.venv\Scripts\python.exe manage.py runserver
```
*(Save the generated passwords printed for `demo_director`, `demo_principal`, `demo_teacher`, and `demo_office`.)*

---

## Demonstration Sequence

1. **Open Public School Website (`http://127.0.0.1:8000/`):**
   - Show the Navy Blue & White homepage, Director's message (`Mr. Manmohan Ojha`), and bilingual `EN | हिन्दी` toggle.
2. **Show School Info & Notices:**
   - Visit **About Us** (`/about/`), **Fee Structure** (`/fees-info/`), **Notices** (`/notices/`), and **Contact Us** (`/contact/`).
3. **Open ERP Login (`/erp/login/`):**
   - Click **ERP Login** from the top bar and sign in as `demo_director`.
4. **Demonstrate Director Dashboard (`/erp/`):**
   - Highlight Total Students, Total Teachers, Today's Attendance, and **Fee Collection Overview** (Expected vs. Collected vs. Pending).
5. **Demonstrate Student Management (`/erp/students/`):**
   - Search by name/admission number, filter by class (1–8), open a student profile, and show **Print Profile** & **Fee History**.
6. **Demonstrate Online Attendance (`/erp/attendance/`):**
   - Sign in as `demo_teacher`, show that only assigned classes appear, use **Mark All Present**, and save.
7. **Demonstrate Offline Attendance:**
   - In Chrome DevTools (`F12 → Network → Offline`), reload `/erp/attendance/`, mark a student **Absent**, click **Save Attendance** (Pending Sync = `1`), reload to show persistence, then restore **Online** and click **Sync Now**.
8. **Demonstrate Fee Collection & Receipt (`/erp/fees/collect/`):**
   - Sign in as `demo_office`, collect a Monthly Fee, and click **Print Receipt** on the generated receipt. Also show **Due Fees Report** (`/erp/fees/due/`).
9. **Demonstrate Examination Marks & Percentage (`/erp/exams/marks/`):**
   - Enter subject marks and open **Results** (`/erp/exams/1/results/`) to show automatic Total Marks, Percentage (`%`), and Pass/Fail status (no letter grades).
10. **Print Sample Report Card (`/erp/exams/1/report-card/<student_id>/`):**
    - Show subject-wise marks, total, percentage, and click **Print Report Card**.
11. **Show Reports & Administration (`/erp/reports/`, `/erp/school-profile/edit/`):**
    - Sign in as `demo_director`, show all 6 reports, CSV exports, DB Backup, and School Administration settings.
