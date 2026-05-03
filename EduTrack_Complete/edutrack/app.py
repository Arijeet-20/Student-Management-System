"""
EduTrack — Enterprise Student Management System
Flask + SQLite | Role-Based Access Control
Run: python app.py | Open: http://localhost:5000
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
import sqlite3, os, hashlib, io, csv
from datetime import datetime, date, timedelta
from functools import wraps

app = Flask(__name__)
app.secret_key = "edutrack_enterprise_2024_secret"
BASE = os.path.dirname(os.path.abspath(__file__))
DB   = os.path.join(BASE, "edutrack.db")

# ══════════════════════════════════════════════
#  DB HELPERS
# ══════════════════════════════════════════════
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        username   TEXT UNIQUE NOT NULL,
        password   TEXT NOT NULL,
        role       TEXT NOT NULL CHECK(role IN ('admin','teacher','student')),
        name       TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS students (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        name       TEXT NOT NULL,
        roll_no    TEXT UNIQUE NOT NULL,
        email      TEXT UNIQUE NOT NULL,
        phone      TEXT,
        department TEXT NOT NULL,
        year       INTEGER NOT NULL,
        cgpa       REAL DEFAULT 0.0,
        address    TEXT,
        dob        TEXT,
        user_id    INTEGER REFERENCES users(id),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
        date       TEXT NOT NULL,
        subject    TEXT NOT NULL,
        status     TEXT NOT NULL CHECK(status IN ('Present','Absent','Late')),
        marked_by  INTEGER REFERENCES users(id),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(student_id, date, subject)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS grades (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
        subject    TEXT NOT NULL,
        marks      INTEGER NOT NULL,
        grade      TEXT NOT NULL,
        semester   INTEGER NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(student_id, subject, semester)
    )""")

    conn.commit()

    # Seed users
    users = [
        ("admin",   hash_pw("admin123"),   "admin",   "Administrator"),
        ("teacher1",hash_pw("teacher123"), "teacher", "Prof. Ramesh Kumar"),
        ("teacher2",hash_pw("teacher123"), "teacher", "Prof. Sunita Nayak"),
        ("student1",hash_pw("student123"), "student", "Arjun Sharma"),
        ("student2",hash_pw("student123"), "student", "Priya Patel"),
    ]
    for u in users:
        try:
            c.execute("INSERT INTO users (username,password,role,name) VALUES (?,?,?,?)", u)
        except: pass

    conn.commit()

    # Seed students
    uid = lambda u: conn.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()
    students = [
        ("Arjun Sharma",  "CS2024001","arjun@college.edu", "9876543210","Computer Science",       2,8.5,"Bhubaneswar","2003-05-15", uid("student1")["id"] if uid("student1") else None),
        ("Priya Patel",   "CS2024002","priya@college.edu", "9876543211","Computer Science",       2,9.1,"Cuttack",    "2003-08-22", uid("student2")["id"] if uid("student2") else None),
        ("Rahul Das",     "EC2024001","rahul@college.edu", "9876543212","Electronics",            3,7.8,"Puri",       "2002-11-10", None),
        ("Sneha Mishra",  "ME2024001","sneha@college.edu", "9876543213","Mechanical",             1,8.2,"Rourkela",   "2004-01-30", None),
        ("Vikram Singh",  "CS2024003","vikram@college.edu","9876543214","Computer Science",       4,7.5,"Sambalpur",  "2001-07-05", None),
        ("Ananya Roy",    "IT2024001","ananya@college.edu","9876543215","Information Technology", 3,9.3,"Berhampur",  "2002-03-18", None),
        ("Deepak Mohanty","EC2024002","deepak@college.edu","9876543216","Electronics",            2,8.0,"Bhubaneswar","2003-09-12", None),
        ("Kavya Reddy",   "CS2024004","kavya@college.edu", "9876543217","Computer Science",       1,8.8,"Cuttack",    "2004-06-25", None),
    ]
    for s in students:
        try:
            c.execute("INSERT INTO students (name,roll_no,email,phone,department,year,cgpa,address,dob,user_id) VALUES (?,?,?,?,?,?,?,?,?,?)", s)
        except: pass

    conn.commit()

    # Seed grades
    grades_data = [
        (1,"Data Structures",88,"A+",1),(1,"Mathematics",75,"B+",1),(1,"Physics",82,"A",1),
        (2,"Data Structures",95,"O",1),(2,"Mathematics",90,"O",1),(2,"Physics",87,"A+",1),
        (3,"Circuit Theory",78,"B+",2),(3,"Mathematics",70,"B",2),
        (4,"Engineering Drawing",85,"A",1),(4,"Physics",80,"A",1),
    ]
    for g in grades_data:
        try:
            c.execute("INSERT INTO grades (student_id,subject,marks,grade,semester) VALUES (?,?,?,?,?)", g)
        except: pass

    conn.commit()

    # Seed attendance (last 30 days)
    subjects_map = {
        "Computer Science":       ["Data Structures","Algorithms","DBMS","OS","Networks"],
        "Electronics":            ["Circuit Theory","Signals","Microprocessors","VLSI","EMT"],
        "Mechanical":             ["Thermodynamics","Fluid Mechanics","SOM","Manufacturing","CAD"],
        "Information Technology": ["Web Tech","Data Structures","Networking","Software Engg","Cloud"],
        "Civil":                  ["Structural Analysis","Surveying","Fluid Mechanics","Soil Mech","Transportation"],
    }
    statuses = ["Present","Present","Present","Present","Absent","Present","Present","Late"]
    import random; random.seed(42)
    today = date.today()
    all_students = conn.execute("SELECT id, department FROM students").fetchall()
    for sid, dept in [(s["id"], s["department"]) for s in all_students]:
        subjs = subjects_map.get(dept, ["General Studies"])[:3]
        for day_offset in range(30):
            d = today - timedelta(days=day_offset)
            if d.weekday() >= 5: continue
            for subj in subjs:
                try:
                    c.execute("INSERT INTO attendance (student_id,date,subject,status,marked_by) VALUES (?,?,?,?,1)",
                              (sid, d.isoformat(), subj, random.choice(statuses)))
                except: pass

    conn.commit()
    conn.close()

# ══════════════════════════════════════════════
#  AUTH DECORATORS
# ══════════════════════════════════════════════
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                flash("Access denied. You don't have permission for this action.", "error")
                return redirect(url_for("dashboard"))
            return f(*args, **kwargs)
        return decorated
    return decorator

# ══════════════════════════════════════════════
#  AUTH ROUTES
# ══════════════════════════════════════════════
@app.route("/", methods=["GET","POST"])
@app.route("/login", methods=["GET","POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    error = None
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","").strip()
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=?",
                            (username, hash_pw(password))).fetchone()
        conn.close()
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"]     = user["role"]
            session["name"]     = user["name"]
            return redirect(url_for("dashboard"))
        error = "Invalid username or password."
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ══════════════════════════════════════════════
#  DASHBOARD
# ══════════════════════════════════════════════
@app.route("/dashboard")
@login_required
def dashboard():
    if session["role"] == "student":
        return redirect(url_for("student_portal"))
    conn = get_db()
    total   = conn.execute("SELECT COUNT(*) as c FROM students").fetchone()["c"]
    depts   = conn.execute("SELECT department, COUNT(*) as c FROM students GROUP BY department ORDER BY c DESC").fetchall()
    top     = conn.execute("SELECT * FROM students ORDER BY cgpa DESC LIMIT 5").fetchall()
    avg_cgpa= conn.execute("SELECT ROUND(AVG(cgpa),2) as a FROM students").fetchone()["a"] or 0
    today_str = date.today().isoformat()
    present_today = conn.execute(
        "SELECT COUNT(DISTINCT student_id) as c FROM attendance WHERE date=? AND status='Present'", (today_str,)
    ).fetchone()["c"]
    recent  = conn.execute("SELECT * FROM students ORDER BY created_at DESC LIMIT 6").fetchall()
    year_dist = conn.execute("SELECT year, COUNT(*) as c FROM students GROUP BY year ORDER BY year").fetchall()
    conn.close()
    return render_template("dashboard.html", total=total, depts=depts, top=top,
                           avg_cgpa=avg_cgpa, present_today=present_today,
                           recent=recent, year_dist=year_dist)

# ══════════════════════════════════════════════
#  STUDENTS CRUD
# ══════════════════════════════════════════════
@app.route("/students")
@login_required
@role_required("admin","teacher")
def students():
    search = request.args.get("search","")
    dept   = request.args.get("dept","")
    year   = request.args.get("year","")
    conn   = get_db()
    q, p   = "SELECT * FROM students WHERE 1=1", []
    if search:
        q += " AND (name LIKE ? OR roll_no LIKE ? OR email LIKE ?)"; p += [f"%{search}%"]*3
    if dept:
        q += " AND department=?"; p.append(dept)
    if year:
        q += " AND year=?"; p.append(year)
    rows      = conn.execute(q + " ORDER BY name", p).fetchall()
    all_depts = conn.execute("SELECT DISTINCT department FROM students ORDER BY department").fetchall()
    conn.close()
    return render_template("students.html", students=rows, all_depts=all_depts,
                           search=search, dept=dept, year=year)

@app.route("/students/add", methods=["GET","POST"])
@login_required
@role_required("admin","teacher")
def add_student():
    if request.method == "POST":
        d = request.form
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO students (name,roll_no,email,phone,department,year,cgpa,address,dob) VALUES (?,?,?,?,?,?,?,?,?)",
                (d["name"],d["roll_no"],d["email"],d["phone"],d["department"],d["year"],d.get("cgpa",0),d["address"],d["dob"])
            )
            conn.commit(); conn.close()
            flash(f"Student {d['name']} added successfully!", "success")
            return redirect(url_for("students"))
        except sqlite3.IntegrityError:
            conn.close()
            flash("Roll No or Email already exists!", "error")
    return render_template("add_student.html")

@app.route("/students/<int:sid>")
@login_required
@role_required("admin","teacher")
def student_detail(sid):
    conn = get_db()
    s       = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    grades  = conn.execute("SELECT * FROM grades WHERE student_id=? ORDER BY semester,subject", (sid,)).fetchall()
    att_sum = conn.execute(
        "SELECT status, COUNT(*) as c FROM attendance WHERE student_id=? GROUP BY status", (sid,)
    ).fetchall()
    recent_att = conn.execute(
        "SELECT * FROM attendance WHERE student_id=? ORDER BY date DESC, subject LIMIT 20", (sid,)
    ).fetchall()
    conn.close()
    if not s:
        flash("Student not found.", "error"); return redirect(url_for("students"))
    total_att = sum(r["c"] for r in att_sum)
    return render_template("student_detail.html", s=s, grades=grades,
                           att_sum=att_sum, recent_att=recent_att, total_att=total_att)

@app.route("/students/<int:sid>/edit", methods=["GET","POST"])
@login_required
@role_required("admin","teacher")
def edit_student(sid):
    conn = get_db()
    s = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    if not s:
        conn.close(); flash("Student not found.", "error"); return redirect(url_for("students"))
    if request.method == "POST":
        d = request.form
        try:
            conn.execute(
                "UPDATE students SET name=?,email=?,phone=?,department=?,year=?,cgpa=?,address=?,dob=? WHERE id=?",
                (d["name"],d["email"],d["phone"],d["department"],d["year"],d.get("cgpa",0),d["address"],d["dob"],sid)
            )
            conn.commit(); conn.close()
            flash("Student updated successfully!", "success")
            return redirect(url_for("student_detail", sid=sid))
        except Exception as e:
            conn.close(); flash(f"Error: {e}", "error")
    else:
        conn.close()
    return render_template("edit_student.html", s=s)

@app.route("/students/<int:sid>/delete", methods=["POST"])
@login_required
@role_required("admin")
def delete_student(sid):
    conn = get_db()
    conn.execute("DELETE FROM students WHERE id=?", (sid,))
    conn.commit(); conn.close()
    flash("Student deleted.", "success")
    return redirect(url_for("students"))

# ══════════════════════════════════════════════
#  ATTENDANCE
# ══════════════════════════════════════════════
SUBJECTS_MAP = {
    "Computer Science":       ["Data Structures","Algorithms","DBMS","OS","Networks"],
    "Electronics":            ["Circuit Theory","Signals","Microprocessors","VLSI","EMT"],
    "Mechanical":             ["Thermodynamics","Fluid Mechanics","SOM","Manufacturing","CAD"],
    "Information Technology": ["Web Tech","Data Structures","Networking","Software Engg","Cloud"],
    "Civil":                  ["Structural Analysis","Surveying","Fluid Mechanics","Soil Mech","Transportation"],
}
ALL_DEPTS = list(SUBJECTS_MAP.keys())

@app.route("/attendance", methods=["GET","POST"])
@login_required
@role_required("admin","teacher")
def attendance():
    dept    = request.args.get("dept", ALL_DEPTS[0])
    sel_date= request.args.get("date", date.today().isoformat())
    subject = request.args.get("subject", SUBJECTS_MAP.get(dept,["General"])[0])
    conn    = get_db()
    students= conn.execute("SELECT * FROM students WHERE department=? ORDER BY name", (dept,)).fetchall()
    existing= {r["student_id"]: r["status"] for r in
               conn.execute("SELECT student_id,status FROM attendance WHERE date=? AND subject=? AND student_id IN (SELECT id FROM students WHERE department=?)",
                            (sel_date, subject, dept)).fetchall()}
    conn.close()
    subjects = SUBJECTS_MAP.get(dept, ["General"])
    return render_template("attendance.html", students=students, dept=dept,
                           sel_date=sel_date, subject=subject, subjects=subjects,
                           existing=existing, all_depts=ALL_DEPTS)

@app.route("/attendance/save", methods=["POST"])
@login_required
@role_required("admin","teacher")
def save_attendance():
    dept    = request.form.get("dept")
    sel_date= request.form.get("date")
    subject = request.form.get("subject")
    conn    = get_db()
    students= conn.execute("SELECT id FROM students WHERE department=?", (dept,)).fetchall()
    for s in students:
        sid    = s["id"]
        status = request.form.get(f"status_{sid}", "Absent")
        try:
            conn.execute(
                "INSERT INTO attendance (student_id,date,subject,status,marked_by) VALUES (?,?,?,?,?) "
                "ON CONFLICT(student_id,date,subject) DO UPDATE SET status=excluded.status",
                (sid, sel_date, subject, status, session["user_id"])
            )
        except: pass
    conn.commit(); conn.close()
    flash(f"Attendance saved for {subject} on {sel_date}.", "success")
    return redirect(url_for("attendance", dept=dept, date=sel_date, subject=subject))

@app.route("/attendance/download")
@login_required
@role_required("admin","teacher")
def download_attendance():
    dept    = request.args.get("dept","")
    subject = request.args.get("subject","")
    period  = request.args.get("period","monthly")
    today   = date.today()
    if period == "daily":
        start = today.isoformat()
        end   = today.isoformat()
    elif period == "weekly":
        start = (today - timedelta(days=today.weekday())).isoformat()
        end   = today.isoformat()
    elif period == "yearly":
        start = f"{today.year}-01-01"
        end   = today.isoformat()
    else:  # monthly
        start = today.replace(day=1).isoformat()
        end   = today.isoformat()

    conn  = get_db()
    q     = "SELECT s.name, s.roll_no, s.department, a.date, a.subject, a.status FROM attendance a JOIN students s ON a.student_id=s.id WHERE a.date BETWEEN ? AND ?"
    params= [start, end]
    if dept:    q += " AND s.department=?"; params.append(dept)
    if subject: q += " AND a.subject=?";    params.append(subject)
    q += " ORDER BY a.date, s.name"
    rows = conn.execute(q, params).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name","Roll No","Department","Date","Subject","Status"])
    for r in rows:
        writer.writerow([r["name"],r["roll_no"],r["department"],r["date"],r["subject"],r["status"]])
    output.seek(0)
    return send_file(
        io.BytesIO(output.read().encode()),
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"attendance_{period}_{today}.csv"
    )

# ══════════════════════════════════════════════
#  REPORTS
# ══════════════════════════════════════════════
@app.route("/reports")
@login_required
@role_required("admin","teacher")
def reports():
    period  = request.args.get("period","monthly")
    dept    = request.args.get("dept","")
    today   = date.today()
    if period == "daily":
        start = today.isoformat(); end = today.isoformat(); label = "Today"
    elif period == "weekly":
        start = (today - timedelta(days=today.weekday())).isoformat(); end = today.isoformat(); label = "This Week"
    elif period == "yearly":
        start = f"{today.year}-01-01"; end = today.isoformat(); label = str(today.year)
    else:
        start = today.replace(day=1).isoformat(); end = today.isoformat(); label = today.strftime("%B %Y")

    conn = get_db()
    # Overall attendance stats
    base_q  = "FROM attendance a JOIN students s ON a.student_id=s.id WHERE a.date BETWEEN ? AND ?"
    params  = [start, end]
    if dept: base_q += " AND s.department=?"; params.append(dept)

    total_records = conn.execute(f"SELECT COUNT(*) as c {base_q}", params).fetchone()["c"]
    present_count = conn.execute(f"SELECT COUNT(*) as c {base_q} AND a.status='Present'", params).fetchone()["c"]
    absent_count  = conn.execute(f"SELECT COUNT(*) as c {base_q} AND a.status='Absent'", params).fetchone()["c"]
    late_count    = conn.execute(f"SELECT COUNT(*) as c {base_q} AND a.status='Late'", params).fetchone()["c"]

    # Per-department attendance
    dept_att = conn.execute(f"""
        SELECT s.department,
               COUNT(*) as total,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as present
        FROM attendance a JOIN students s ON a.student_id=s.id
        WHERE a.date BETWEEN ? AND ?
        GROUP BY s.department ORDER BY s.department
    """, [start, end]).fetchall()

    # Top attendees
    top_att = conn.execute(f"""
        SELECT s.name, s.roll_no, s.department,
               COUNT(*) as total,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as present
        FROM attendance a JOIN students s ON a.student_id=s.id
        WHERE a.date BETWEEN ? AND ?
        GROUP BY s.id ORDER BY (CAST(present AS FLOAT)/COUNT(*)) DESC LIMIT 5
    """, [start, end]).fetchall()

    # Low attendees (below 75%)
    low_att = conn.execute(f"""
        SELECT s.name, s.roll_no, s.department,
               COUNT(*) as total,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as present
        FROM attendance a JOIN students s ON a.student_id=s.id
        WHERE a.date BETWEEN ? AND ?
        GROUP BY s.id
        HAVING (CAST(present AS FLOAT)/COUNT(*)) < 0.75
        ORDER BY (CAST(present AS FLOAT)/COUNT(*)) ASC
    """, [start, end]).fetchall()

    # Daily trend (last 14 days)
    trend = conn.execute("""
        SELECT a.date,
               COUNT(*) as total,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as present
        FROM attendance a
        WHERE a.date >= ?
        GROUP BY a.date ORDER BY a.date
    """, [(today - timedelta(days=13)).isoformat()]).fetchall()

    # Subject-wise
    subj_att = conn.execute(f"""
        SELECT a.subject,
               COUNT(*) as total,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as present
        FROM attendance a JOIN students s ON a.student_id=s.id
        WHERE a.date BETWEEN ? AND ?
        GROUP BY a.subject ORDER BY a.subject
    """, [start, end]).fetchall()

    all_depts = conn.execute("SELECT DISTINCT department FROM students ORDER BY department").fetchall()
    conn.close()
    att_pct = round(present_count / total_records * 100, 1) if total_records else 0
    return render_template("reports.html",
        period=period, dept=dept, label=label, start=start, end=end,
        total_records=total_records, present_count=present_count,
        absent_count=absent_count, late_count=late_count, att_pct=att_pct,
        dept_att=dept_att, top_att=top_att, low_att=low_att,
        trend=trend, subj_att=subj_att, all_depts=all_depts)

# ══════════════════════════════════════════════
#  STUDENT PORTAL (view-only for students)
# ══════════════════════════════════════════════
@app.route("/portal", methods=["GET","POST"])
def student_portal():
    # Allow both logged-in students and anonymous lookup
    s = found_att = grades = att_sum = None
    search_done = False
    if request.method == "POST":
        query = request.form.get("query","").strip()
        conn  = get_db()
        s     = conn.execute(
            "SELECT * FROM students WHERE LOWER(name)=? OR LOWER(roll_no)=?",
            (query.lower(), query.lower())
        ).fetchone()
        if s:
            grades  = conn.execute("SELECT * FROM grades WHERE student_id=? ORDER BY semester,subject",(s["id"],)).fetchall()
            att_sum = conn.execute(
                "SELECT status, COUNT(*) as c FROM attendance WHERE student_id=? GROUP BY status",(s["id"],)
            ).fetchall()
            found_att = conn.execute(
                "SELECT * FROM attendance WHERE student_id=? ORDER BY date DESC, subject LIMIT 30",(s["id"],)
            ).fetchall()
            # Dept classmates
        conn.close()
        search_done = True

    # If logged-in as student, auto-load their data
    if "user_id" in session and session.get("role") == "student" and not search_done:
        conn = get_db()
        s    = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
        if s:
            grades  = conn.execute("SELECT * FROM grades WHERE student_id=? ORDER BY semester,subject",(s["id"],)).fetchall()
            att_sum = conn.execute("SELECT status, COUNT(*) as c FROM attendance WHERE student_id=? GROUP BY status",(s["id"],)).fetchall()
            found_att = conn.execute("SELECT * FROM attendance WHERE student_id=? ORDER BY date DESC, subject LIMIT 30",(s["id"],)).fetchall()
        conn.close()

    total_att = sum(r["c"] for r in att_sum) if att_sum else 0
    return render_template("student_portal.html", s=s, grades=grades,
                           att_sum=att_sum, found_att=found_att,
                           total_att=total_att, search_done=search_done)

# ══════════════════════════════════════════════
#  USERS (admin only)
# ══════════════════════════════════════════════
@app.route("/users")
@login_required
@role_required("admin")
def users():
    conn = get_db()
    all_users = conn.execute("SELECT * FROM users ORDER BY role, name").fetchall()
    conn.close()
    return render_template("users.html", users=all_users)

@app.route("/users/add", methods=["GET","POST"])
@login_required
@role_required("admin")
def add_user():
    if request.method == "POST":
        d = request.form
        conn = get_db()
        try:
            conn.execute("INSERT INTO users (username,password,role,name) VALUES (?,?,?,?)",
                         (d["username"], hash_pw(d["password"]), d["role"], d["name"]))
            conn.commit(); flash("User created!", "success")
        except sqlite3.IntegrityError:
            flash("Username already exists.", "error")
        finally:
            conn.close()
        return redirect(url_for("users"))
    return render_template("add_user.html")

@app.route("/users/<int:uid>/delete", methods=["POST"])
@login_required
@role_required("admin")
def delete_user(uid):
    if uid == session["user_id"]:
        flash("Cannot delete your own account.", "error")
        return redirect(url_for("users"))
    conn = get_db()
    conn.execute("DELETE FROM users WHERE id=?", (uid,))
    conn.commit(); conn.close()
    flash("User deleted.", "success")
    return redirect(url_for("users"))

# ══════════════════════════════════════════════
#  OPTION A — CHANGE PASSWORD (any logged-in user)
# ══════════════════════════════════════════════
@app.route("/change-password", methods=["GET","POST"])
@login_required
def change_password():
    if request.method == "POST":
        current  = request.form.get("current_password","")
        new_pw   = request.form.get("new_password","")
        confirm  = request.form.get("confirm_password","")

        if new_pw != confirm:
            flash("New passwords do not match.", "error")
            return redirect(url_for("change_password"))
        if len(new_pw) < 6:
            flash("Password must be at least 6 characters.", "error")
            return redirect(url_for("change_password"))

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE id=? AND password=?",
            (session["user_id"], hash_pw(current))
        ).fetchone()
        if not user:
            conn.close()
            flash("Current password is incorrect.", "error")
            return redirect(url_for("change_password"))

        conn.execute("UPDATE users SET password=? WHERE id=?",
                     (hash_pw(new_pw), session["user_id"]))
        conn.commit(); conn.close()
        flash("Password changed successfully!", "success")
        # Redirect students back to portal, others to dashboard
        if session["role"] == "student":
            return redirect(url_for("student_portal"))
        return redirect(url_for("dashboard"))

    return render_template("change_password.html")


# ══════════════════════════════════════════════
#  OPTION B — LINK USER ACCOUNT TO STUDENT (admin only)
# ══════════════════════════════════════════════
@app.route("/students/<int:sid>/link-user", methods=["GET","POST"])
@login_required
@role_required("admin")
def link_user(sid):
    conn = get_db()
    student = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    if not student:
        conn.close()
        flash("Student not found.", "error")
        return redirect(url_for("students"))

    if request.method == "POST":
        action = request.form.get("action")

        if action == "link_existing":
            uid = request.form.get("user_id")
            if uid:
                conn.execute("UPDATE students SET user_id=? WHERE id=?", (uid, sid))
                conn.commit()
                flash("User account linked successfully!", "success")
            else:
                flash("Please select a user account.", "error")

        elif action == "create_and_link":
            username = request.form.get("username","").strip()
            password = request.form.get("password","").strip()
            if not username or not password:
                flash("Username and password are required.", "error")
            elif len(password) < 6:
                flash("Password must be at least 6 characters.", "error")
            else:
                try:
                    conn.execute(
                        "INSERT INTO users (username, password, role, name) VALUES (?,?,?,?)",
                        (username, hash_pw(password), "student", student["name"])
                    )
                    new_uid = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()["id"]
                    conn.execute("UPDATE students SET user_id=? WHERE id=?", (new_uid, sid))
                    conn.commit()
                    flash(f"New account '{username}' created and linked to {student['name']}!", "success")
                except sqlite3.IntegrityError:
                    flash("Username already exists. Choose a different one.", "error")

        elif action == "unlink":
            conn.execute("UPDATE students SET user_id=NULL WHERE id=?", (sid,))
            conn.commit()
            flash("User account unlinked.", "success")

        conn.close()
        return redirect(url_for("link_user", sid=sid))

    # GET — load available unlinked student-role users
    linked_user = None
    if student["user_id"]:
        linked_user = conn.execute("SELECT * FROM users WHERE id=?", (student["user_id"],)).fetchone()

    # Users with role=student not already linked to another student
    available_users = conn.execute("""
        SELECT u.* FROM users u
        WHERE u.role = 'student'
        AND (u.id NOT IN (SELECT user_id FROM students WHERE user_id IS NOT NULL)
             OR u.id = ?)
        ORDER BY u.name
    """, (student["user_id"] or -1,)).fetchall()

    conn.close()
    return render_template("link_user.html", student=student,
                           linked_user=linked_user, available_users=available_users)


if __name__ == "__main__":
    init_db()
    print("\n  ✅  EduTrack is running!")
    print("  🌐  Open: http://localhost:5000")
    print("\n  Default Logins:")
    print("  Admin:   admin / admin123")
    print("  Teacher: teacher1 / teacher123")
    print("  Student: student1 / student123\n")
    app.run(debug=True, port=5000)
