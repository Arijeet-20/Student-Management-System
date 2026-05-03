# EduTrack — Enterprise Student Management System
## Complete End-to-End Documentation

---

## Table of Contents
1. [Project Overview](#1-project-overview)
2. [Project Structure](#2-project-structure)
3. [Setup & Installation](#3-setup--installation)
4. [Role-Based Access Control](#4-role-based-access-control)
5. [Database Schema](#5-database-schema)
6. [Features & Usage Guide](#6-features--usage-guide)
7. [API Routes Reference](#7-api-routes-reference)
8. [Default Credentials](#8-default-credentials)
9. [Extending the Project](#9-extending-the-project)

---

## 1. Project Overview

EduTrack is a full-featured, enterprise-grade Student Management System built with:

- **Backend**: Python 3.x + Flask
- **Database**: SQLite (zero-config, file-based)
- **Frontend**: Jinja2 templates + custom CSS (no external framework)
- **Auth**: Session-based with SHA-256 password hashing
- **Export**: CSV download (Excel-compatible)

### Core Capabilities
| Feature | Admin | Teacher | Student |
|---------|-------|---------|---------|
| View Dashboard | ✅ | ✅ | ❌ |
| View All Students | ✅ | ✅ | ❌ |
| Add Student | ✅ | ✅ | ❌ |
| Edit Student | ✅ | ✅ | ❌ |
| Delete Student | ✅ | ❌ | ❌ |
| Mark Attendance | ✅ | ✅ | ❌ |
| View Reports | ✅ | ✅ | ❌ |
| Download Reports | ✅ | ✅ | ❌ |
| Manage Users | ✅ | ❌ | ❌ |
| Student Portal | ✅ | ✅ | ✅ |

---

## 2. Project Structure

```
edutrack/
│
├── app.py                  ← Main Flask application (all routes + DB logic)
├── edutrack.db             ← SQLite database (auto-created on first run)
├── requirements.txt        ← Python dependencies
├── README.md               ← This documentation
│
├── static/
│   └── css/
│       └── main.css        ← All styles (design system, layout, components)
│
└── templates/
    ├── base.html           ← Sidebar layout, nav, flash messages
    ├── login.html          ← Login page (standalone, no sidebar)
    ├── dashboard.html      ← Admin/Teacher home with stats & charts
    ├── students.html       ← Student list with search & filter
    ├── add_student.html    ← Add new student form
    ├── edit_student.html   ← Edit existing student form
    ├── student_detail.html ← Full student profile (grades, attendance)
    ├── attendance.html     ← Mark attendance + download options
    ├── reports.html        ← Analytics: daily/weekly/monthly/yearly
    ├── student_portal.html ← Public self-service portal (standalone)
    ├── users.html          ← User management (admin only)
    └── add_user.html       ← Create new system user (admin only)
```

---

## 3. Setup & Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Step 1 — Clone / Download
Place all files in a folder, e.g.:
```
E:\PYTHON PROJECT\edutrack\
```

### Step 2 — Install Dependencies
Open a terminal in your project folder:
```bash
pip install flask
```

Or using the requirements file:
```bash
pip install -r requirements.txt
```

### Step 3 — Run the Application
```bash
python app.py
```

You will see:
```
  ✅  EduTrack is running!
  🌐  Open: http://localhost:5000

  Default Logins:
  Admin:   admin / admin123
  Teacher: teacher1 / teacher123
  Student: student1 / student123
```

### Step 4 — Open in Browser
Visit: **http://localhost:5000**

The database (`edutrack.db`) is auto-created in the same folder with sample data on first run.

---

## 4. Role-Based Access Control

EduTrack has 3 roles with strict permission enforcement via Python decorators.

### Admin
- Full CRUD on all students (create, read, update, **delete**)
- Mark and view attendance for all departments
- View all reports and download CSVs
- Manage system users (create/delete accounts)
- Access to all pages

### Teacher
- Add and edit students (**cannot delete**)
- Mark attendance for any department/subject
- View attendance reports and download CSVs
- Cannot access User Management

### Student
- Access to **Student Portal only** (`/portal`)
- Can search by their own name or roll number
- Views: personal info, CGPA, grades, attendance summary
- Cannot access dashboard, student list, or reports

### How It Works (Code)
```python
# Decorator enforcing role-based access
@app.route("/students/<int:sid>/delete", methods=["POST"])
@login_required          # must be logged in
@role_required("admin")  # only admin can delete
def delete_student(sid):
    ...

# Teacher AND admin can add students
@app.route("/students/add")
@role_required("admin", "teacher")
def add_student():
    ...
```

---

## 5. Database Schema

### Table: `users`
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment |
| username | TEXT UNIQUE | Login username |
| password | TEXT | SHA-256 hashed |
| role | TEXT | `admin`, `teacher`, or `student` |
| name | TEXT | Display name |
| created_at | TEXT | Timestamp |

### Table: `students`
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment |
| name | TEXT | Full name |
| roll_no | TEXT UNIQUE | e.g. CS2024001 |
| email | TEXT UNIQUE | Contact email |
| phone | TEXT | Mobile number |
| department | TEXT | e.g. Computer Science |
| year | INTEGER | 1–4 |
| cgpa | REAL | 0.0–10.0 |
| address | TEXT | City, State |
| dob | TEXT | Date of birth (YYYY-MM-DD) |
| user_id | INTEGER FK | Links to `users.id` (optional) |
| created_at | TEXT | Enrollment timestamp |

### Table: `attendance`
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment |
| student_id | INTEGER FK | References `students.id` |
| date | TEXT | YYYY-MM-DD |
| subject | TEXT | Subject name |
| status | TEXT | `Present`, `Absent`, or `Late` |
| marked_by | INTEGER FK | References `users.id` |
| created_at | TEXT | Timestamp |
| — | UNIQUE | (student_id, date, subject) — prevents duplicates |

### Table: `grades`
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment |
| student_id | INTEGER FK | References `students.id` |
| subject | TEXT | Subject name |
| marks | INTEGER | 0–100 |
| grade | TEXT | O, A+, A, B+, B, C, F |
| semester | INTEGER | Semester number |
| — | UNIQUE | (student_id, subject, semester) |

---

## 6. Features & Usage Guide

### Login
- Go to `http://localhost:5000`
- Enter credentials (see Section 8)
- Students land on the portal; admin/teacher land on dashboard

### Dashboard
- Overview stats: total students, departments, avg CGPA, present today
- Top 5 performers by CGPA
- Department distribution with visual bars
- Recently enrolled students table

### Students
**Search**: Type name, roll number, or email in the search bar
**Filter**: By department or year using dropdowns
**Add**: Click "+ Add Student" → fill form → submit
**Edit**: Click "✏️ Edit" on any row (admin + teacher)
**Delete**: Click "🗑" (admin only — teacher sees no delete button)
**Profile**: Click "👁 View" to see full profile with grades & attendance

### Attendance
1. Select **Department** → auto-submits to load students
2. Select **Subject** from the dropdown
3. Select **Date**
4. Click **Load Students**
5. For each student, click **Present / Absent / Late**
6. Use **"All Present"** or **"All Absent"** bulk buttons for speed
7. Click **💾 Save Attendance**

**Re-marking**: Attendance can be re-marked for the same date/subject — the system uses `ON CONFLICT DO UPDATE` to overwrite.

### Reports
**Period Buttons**: Daily / Weekly / Monthly / Yearly (top-left)
**Department Filter**: Filter by specific department (top-right dropdown)

Report sections:
- **Overview stats**: Total records, present, absent, late counts
- **14-day trend chart**: Color-coded bars (green ≥75%, amber 50–75%, red <50%)
- **Subject-wise**: Attendance % per subject with progress bars
- **Department table**: Per-department breakdown with status badges
- **Top Attendees**: Highest attendance % students
- **Low Attendance**: Students below 75% (at-risk list)

### Download Attendance (Excel)
From the **Attendance** page or **Reports** page, click any download button:
- **Today** — just today's records
- **This Week** — Monday to today
- **This Month** — 1st of month to today
- **This Year** — Jan 1st to today

The CSV opens directly in Microsoft Excel or Google Sheets.

### Student Portal
- Public URL: `http://localhost:5000/portal`
- No login required — just type name or roll number
- Displays: personal info, CGPA, attendance %, grade table, recent attendance log
- Students logged in with role=`student` auto-see their own data

### User Management (Admin Only)
- View all users with their roles
- Add new admin, teacher, or student accounts
- Delete any account except your own

---

## 7. API Routes Reference

| Method | URL | Role | Description |
|--------|-----|------|-------------|
| GET/POST | `/` or `/login` | Public | Login page |
| GET | `/logout` | Any | Clear session |
| GET | `/dashboard` | Admin, Teacher | Main dashboard |
| GET | `/students` | Admin, Teacher | Student list (search/filter) |
| GET/POST | `/students/add` | Admin, Teacher | Add student |
| GET | `/students/<id>` | Admin, Teacher | Student detail |
| GET/POST | `/students/<id>/edit` | Admin, Teacher | Edit student |
| POST | `/students/<id>/delete` | **Admin only** | Delete student |
| GET | `/attendance` | Admin, Teacher | Attendance marking page |
| POST | `/attendance/save` | Admin, Teacher | Save attendance |
| GET | `/attendance/download` | Admin, Teacher | Download CSV |
| GET | `/reports` | Admin, Teacher | Analytics reports |
| GET/POST | `/portal` | Public | Student self-service portal |
| GET | `/users` | **Admin only** | User management |
| GET/POST | `/users/add` | **Admin only** | Add new user |
| POST | `/users/<id>/delete` | **Admin only** | Delete user |

### Download URL Parameters
```
/attendance/download?period=monthly&dept=Computer+Science&subject=DBMS
```
- `period`: `daily`, `weekly`, `monthly`, `yearly`
- `dept`: Department name (optional, omit for all)
- `subject`: Subject name (optional, omit for all)

---

## 8. Default Credentials

| Username | Password | Role | Access |
|----------|----------|------|--------|
| `admin` | `admin123` | Admin | Everything |
| `teacher1` | `teacher123` | Teacher | Add/edit students, attendance, reports |
| `teacher2` | `teacher123` | Teacher | Same as teacher1 |
| `student1` | `student123` | Student | Portal only (Arjun Sharma) |
| `student2` | `student123` | Student | Portal only (Priya Patel) |

> **Change passwords** in production by modifying the `hash_pw()` call in `init_db()`.

---

## 9. Extending the Project

### Add a New Department
Edit `SUBJECTS_MAP` in `app.py`:
```python
SUBJECTS_MAP = {
    "Computer Science": ["Data Structures", "Algorithms", ...],
    "Your Department":  ["Subject 1", "Subject 2", ...],  # add here
}
```
Also add to the `<select>` options in `add_student.html` and `edit_student.html`.

### Add Grade Entry Form
Create a new route `/students/<id>/grades/add` with a form that inserts into the `grades` table.

### Add Email Notifications
Install: `pip install flask-mail`
Use to email parents/students when attendance falls below 75%.

### Add Profile Photos
Store images in `static/uploads/`, save filename in the `students` table, display with `<img>` tag in templates.

### Switch to PostgreSQL
Replace `sqlite3` with `psycopg2` and update the connection string. All SQL queries are compatible.

### Deploy to Production
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```
Use Nginx as a reverse proxy in front of Gunicorn.

---

*EduTrack v1.0 — Built with Flask + SQLite*
