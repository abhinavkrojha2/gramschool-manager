# US Public School — Role-Based User Guide (उपयोगकर्ता मार्गदर्शिका)

**School:** US Public School, Village Mangalpur Gudaria, Block Nautan, West Champaran, Bihar – 845438  
**ERP Login URL:** `/erp/login/` (Public Website: `/`)

---

## 1. Director (निदेशक)
- **Dashboard (`/erp/`):** View Total Students, Total Teachers, Today's Attendance, and the **Fee Collection Overview** (Monthly Expected vs. Collected vs. Pending).
- **School Administration (`/erp/school-profile/edit/`):** Update School Name, Address, Phone, Email, Office Hours, Director/Principal names, Academic Session, Passing Percentage (`%`), and School Logo.
- **Reports & Backup (`/erp/reports/`, `/erp/backup-db/`):** View Student Strength, Fee Collection, Teacher Allocation, and download a full SQLite Database Backup.

---

## 2. Principal (प्रधानाचार्य)
- **Student & Teacher Management (`/erp/students/`, `/erp/teachers/`):** Admit/edit/promote students across Classes 1–8, add teachers, and assign classes to each teacher.
- **Attendance (`/erp/attendance/`, `/erp/attendance/report/`):** Mark/update attendance for any class and resolve offline attendance conflicts.
- **Examinations (`/erp/exams/`):** Enter marks for any class/subject, view class results (total marks & percentage), and print Report Cards.
- **Reports (`/erp/reports/`):** Access all 6 school reports, CSV exports, and DB backup.

---

## 3. Teacher (शिक्षक)
- **Assigned Classes Only (`/erp/`):** Dashboard shows only your assigned classes (`कक्षा 1–8`), today's attendance status, and pending marks tasks.
- **Attendance Marking (`/erp/attendance/`):**
  - Select your assigned class and date, tap **Present (उपस्थित)**, **Absent (अनुपस्थित)**, or **Leave (अवकाश)**, or use **Mark All Present**.
  - **Offline Mode:** If internet is off, save attendance normally—it stays safely on your device (**Pending Sync** counter) and syncs automatically when internet returns (or click **Sync Now**).
- **Marks Entry (`/erp/exams/marks/`):** Select Exam, your assigned Class, and Subject, enter numeric marks, and click **Save Marks**.
- **Timetable (`/erp/timetable/`):** View the Monday–Saturday period schedule for your assigned classes.

---

## 4. Office Staff (कार्यालय कर्मचारी)
- **Admissions (`/erp/students/admit/`):** Register new students in Classes 1–8, update student details, and print student profiles or class lists.
- **Fee Collection (`/erp/fees/collect/`):** Select student, choose **Monthly Tuition Fee** or **Admission Fee**, verify auto-filled amount, and click **Save & View Receipt**.
- **Receipt Printing (`/erp/fees/receipt/<id>/`):** Click **Print Receipt** for a clean A4/A5 school receipt.
- **Pending Fee Reports (`/erp/fees/due/`):** Filter by Month, Year, and Class to see unpaid students and click **Collect Now**.
