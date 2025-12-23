# routes/admin_routes.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash
from functools import wraps
from database import get_db_connection
import sqlite3
admin_bp = Blueprint("admin", __name__)

# Local login_required for admin blueprint to avoid circular imports
def login_required(role=None):
    def wrapper(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'role' not in session:
                flash("Please log in first.", "warning")
                return redirect(url_for('login'))
            if role and session['role'] != role:
                flash("Access denied!", "danger")
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return wrapper

# ----------------- ADMIN DASHBOARD -----------------
@admin_bp.route("/admin/dashboard")
@login_required(role='admin')
def admin_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Safe counts with fallback
    cursor.execute("SELECT COUNT(*) FROM doctor")
    r = cursor.fetchone()
    doctors = r[0] if r and len(r) > 0 else 0

    cursor.execute("SELECT COUNT(*) FROM patient")
    r = cursor.fetchone()
    patients = r[0] if r and len(r) > 0 else 0

    cursor.execute("SELECT COUNT(*) FROM appointment")
    r = cursor.fetchone()
    total_appointments = r[0] if r and len(r) > 0 else 0

    # Recent appointments (use LEFT JOIN to be robust)
    cursor.execute("""
        SELECT a.id, d.name AS doctor_name, p.name AS patient_name, a.date, a.time, a.status
        FROM appointment a
        LEFT JOIN doctor d ON a.doctor_id = d.id
        LEFT JOIN patient p ON a.patient_id = p.id
        ORDER BY a.date DESC, a.time DESC
        LIMIT 10
    """)
    appointments = cursor.fetchall() or []

    conn.close()

    return render_template(
        "admin_dashboard.html",
        doctors=doctors,
        patients=patients,
        total_appointments=total_appointments,
        appointments=appointments
    )


# ----------------- ADD DOCTOR -----------------
@admin_bp.route("/admin/add_doctor", methods=["GET", "POST"])
@login_required(role='admin')
def add_doctor():
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        specialization = request.form.get("specialization", "").strip()
        department_id = request.form.get("department")  # may be '' or id

        if not (name and email and password):
            flash("Please fill name, email and password.", "warning")
            cursor.close()
            conn.close()
            return redirect(url_for("admin.add_doctor"))

        hashed = generate_password_hash(password)
        # handle empty department (allow NULL)
        dept_val = int(department_id) if department_id else None

        cursor.execute("""
            INSERT INTO doctor (name, email, password, specialization, department_id)
            VALUES (?, ?, ?, ?, ?)
        """, (name, email, hashed, specialization, dept_val))
        conn.commit()
        conn.close()
        flash("Doctor added successfully!", "success")
        return redirect(url_for("admin.view_doctors"))

    # GET: load departments for the dropdown
    cursor.execute("SELECT id, name FROM department ORDER BY name")
    departments = cursor.fetchall()
    conn.close()
    return render_template("add_doctor.html", departments=departments)

# ----------------- VIEW DOCTORS -----------------
@admin_bp.route("/admin/doctors")
@login_required(role='admin')
def view_doctors():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT d.id, d.name, d.email, d.specialization, dep.name AS department
        FROM doctor d
        LEFT JOIN department dep ON d.department_id = dep.id
        ORDER BY d.id DESC
    """)
    doctors = cursor.fetchall()
    conn.close()
    return render_template("view_doctors.html", doctors=doctors)

# ----------------- SEARCH DOCTOR -----------------
@admin_bp.route("/search_doctor", methods=["GET", "POST"])
@login_required(role='admin')
def search_doctor():
    # accept keyword either from POST form or GET query string
    if request.method == "POST":
        keyword = request.form.get("keyword")
    else:
        keyword = request.args.get("keyword")

    # protect against None
    if keyword:
        keyword = keyword.strip()
    else:
        keyword = ""

    # nothing to search -> redirect to doctors list
    if not keyword:
        return redirect(url_for("admin.view_doctors"))

    conn = get_db_connection()
    cursor = conn.cursor()

    # case-insensitive search using LOWER (works in SQLite/Postgres)
    like_param = f"%{keyword}%"
    cursor.execute("""
        SELECT d.id, d.name, d.email, d.specialization, dep.name AS department
        FROM doctor d
        LEFT JOIN department dep ON d.department_id = dep.id
        WHERE LOWER(d.name) LIKE LOWER(?) OR LOWER(d.specialization) LIKE LOWER(?) OR LOWER(d.email) LIKE LOWER(?)
        ORDER BY d.id DESC
    """, (like_param, like_param, like_param))

    doctors = cursor.fetchall()
    conn.close()

    # render view_doctors with the same variables it expects
    return render_template("view_doctors.html", doctors=doctors, search_query=keyword)

# ----------------- UPDATE DOCTOR -----------------
@admin_bp.route('/update_doctor/<int:doctor_id>', methods=['GET', 'POST'])
@login_required(role='admin')
def update_doctor(doctor_id):
    conn = get_db_connection()
    # If using sqlite, ensure row_factory elsewhere: conn.row_factory = sqlite3.Row
    # (Prefer to set this in your database helper so fetchone() returns dict-like rows)

    # fetch doctor
    doctor = conn.execute("SELECT id, name, email, password, specialization, department_id, availability FROM doctor WHERE id = ?",
                          (doctor_id,)).fetchone()
    if not doctor:
        flash('Doctor not found', 'danger')
        return redirect(url_for('admin.view_doctors'))

    # fetch departments for the dropdown
    departments = conn.execute("SELECT id, name FROM department ORDER BY name").fetchall()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        specialization = request.form.get('specialization', '').strip()
        dept_id = request.form.get('department_id')  # string or empty

        # Basic validations
        if not name or not email:
            flash('Name and email are required', 'danger')
            return redirect(url_for('admin.update_doctor', doctor_id=doctor_id))

        # validate dept_id exists or allow null if you prefer
        if dept_id:
            row = conn.execute("SELECT id FROM department WHERE id = ?", (dept_id,)).fetchone()
            if not row:
                flash('Selected department does not exist', 'danger')
                return redirect(url_for('admin.update_doctor', doctor_id=doctor_id))
            dept_id_val = int(dept_id)
        else:
            dept_id_val = None  # or keep previous value: dept_id_val = doctor['department_id']

        # Update query (include department_id)
        conn.execute("""
            UPDATE doctor
            SET name = ?, email = ?, specialization = ?, department_id = ?
            WHERE id = ?
        """, (name, email, specialization, dept_id_val, doctor_id))
        conn.commit()
        flash('Doctor updated successfully', 'success')
        return redirect(url_for('admin.view_doctors'))

    # GET → render template: pass doctor and departments
    return render_template('update_doctor.html', doctor=doctor, departments=departments)

# ----------------- DELETE DOCTOR -----------------
@admin_bp.route("/admin/delete_doctor/<int:doctor_id>")
@login_required(role='admin')
def delete_doctor(doctor_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM doctor WHERE id = ?", (doctor_id,))
    conn.commit()
    conn.close()
    flash("Doctor removed successfully!", "danger")
    return redirect(url_for("admin.view_doctors"))

# ----------------- VIEW / SEARCH PATIENTS -----------------
@admin_bp.route("/admin/view_patients")
@login_required(role='admin')
def view_patients():
    search_query = request.args.get('search', '').strip()
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if search_query:
        cursor.execute("""
            SELECT * FROM patient
            WHERE name LIKE ? OR email LIKE ? OR contact LIKE ? OR CAST(id AS TEXT) LIKE ?
            ORDER BY id DESC
        """, (f'%{search_query}%', f'%{search_query}%', f'%{search_query}%', f'%{search_query}%'))
    else:
        cursor.execute("SELECT * FROM patient ORDER BY id DESC")

    patients = cursor.fetchall()
    conn.close()
    return render_template('view_patients.html', patients=patients, search_query=search_query)

# ----------------- DELETE PATIENT -----------------
@admin_bp.route("/admin/delete_patient/<int:patient_id>")
@login_required(role='admin')
def delete_patient(patient_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM patient WHERE id = ?", (patient_id,))
    conn.commit()
    conn.close()
    flash("Patient removed successfully!", "success")
    return redirect(url_for("admin.view_patients"))

# ----------------- DEPARTMENT MANAGEMENT -----------------
@admin_bp.route("/admin/departments")
@login_required(role='admin')
def list_departments():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, description FROM department ORDER BY name")
    departments = cursor.fetchall()
    conn.close()
    return render_template("view_departments.html", departments=departments)

@admin_bp.route("/admin/add_department", methods=["POST"])
@login_required(role='admin')
def add_department():
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    if not name:
        flash("Department name required.", "warning")
        return redirect(url_for("admin.list_departments"))

    conn = get_db_connection()
    cursor = conn.cursor()
    # Avoid duplicates
    cursor.execute("SELECT id FROM department WHERE name = ?", (name,))
    if cursor.fetchone():
        flash("Department already exists.", "warning")
        conn.close()
        return redirect(url_for("admin.list_departments"))

    cursor.execute("INSERT INTO department (name, description) VALUES (?, ?)", (name, description))
    conn.commit()
    conn.close()
    flash("Department added.", "success")
    return redirect(url_for("admin.list_departments"))

# ----------------- ADMIN: PATIENT HISTORY -----------------
@admin_bp.route('/patient_history/<int:patient_id>')
@login_required(role='admin')
def patient_history(patient_id):
    conn = get_db_connection()
    # return rows as dict-like objects
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # fetch basic patient info
    cursor.execute("SELECT id, name, email, contact FROM patient WHERE id = ?", (patient_id,))
    patient = cursor.fetchone()
    if not patient:
        conn.close()
        flash("Patient not found.", "warning")
        return redirect(url_for('admin.view_patients'))

    # fetch appointment + treatment rows for this patient
    cursor.execute("""
        SELECT
            a.id               AS appointment_id,
            a.date             AS date,
            a.time             AS time,
            d.name             AS doctor_name,
            a.status           AS status,
            t.diagnosis        AS diagnosis,
            t.prescription     AS prescription,
            t.notes            AS notes
        FROM appointment a
        LEFT JOIN doctor d ON a.doctor_id = d.id
        LEFT JOIN treatment t ON t.appointment_id = a.id
        WHERE a.patient_id = ?
        ORDER BY a.date DESC, a.time DESC
    """, (patient_id,))

    rows = cursor.fetchall()
    conn.close()

    return render_template('admin_patient_history.html', patient=patient, rows=rows)
