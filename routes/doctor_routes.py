# routes/doctor_routes.py
import sqlite3
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
# from werkzeug.security import generate_password_hash
from database import get_db_connection
from functools import wraps

doctor_bp = Blueprint('doctor', __name__, url_prefix='/doctor')

# ---------- LOGIN PROTECTION ----------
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


# ---------- DOCTOR DASHBOARD ----------
@doctor_bp.route('/dashboard')
@login_required(role='doctor')
def dashboard():
    doctor_id = session.get('user_id')
    conn = get_db_connection()
    # return rows as dict-like objects
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # fetch doctor info with department name (left join in case dept is NULL)
    cursor.execute("""
        SELECT d.id, d.name AS name, d.email, d.specialization, d.availability,
               dep.name AS department_name
        FROM doctor d
        LEFT JOIN department dep ON d.department_id = dep.id
        WHERE d.id = ?
    """, (doctor_id,))
    doctor = cursor.fetchone()

    # appointments for this doctor (with patient name)
    cursor.execute("""
        SELECT a.id   AS id,
               p.name AS patient_name,
               a.date AS date,
               a.time AS time,
               a.status AS status,
               a.patient_id AS patient_id
        FROM appointment a
        JOIN patient p ON a.patient_id = p.id
        WHERE a.doctor_id = ?
        ORDER BY a.date DESC, a.time DESC
    """, (doctor_id,))
    appointments = cursor.fetchall()

    # recent treatment history for this doctor
    cursor.execute("""
        SELECT t.id           AS treatment_id,
               t.diagnosis    AS diagnosis,
               t.prescription AS prescription,
               t.notes        AS notes,
               a.date         AS date,
               a.time         AS time,
               a.patient_id   AS patient_id,
               p.name         AS patient_name
        FROM treatment t
        JOIN appointment a ON t.appointment_id = a.id
        JOIN patient p     ON a.patient_id = p.id
        WHERE a.doctor_id = ?
        ORDER BY a.date DESC, a.time DESC
        LIMIT 200
    """, (doctor_id,))
    history = cursor.fetchall()

    conn.close()

    return render_template('doctor_dashboard.html',
                           doctor=doctor,
                           appointments=appointments,
                           history=history)



# ---------- UPDATE APPOINTMENT STATUS ----------
@doctor_bp.route('/update_status/<int:appointment_id>/<status>')
@login_required(role='doctor')
def update_status(appointment_id, status):
    if status not in ['Completed', 'Cancelled']:
        flash("Invalid status", "danger")
        return redirect(url_for('doctor.dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE appointment SET status = ? WHERE id = ?", (status, appointment_id))
    conn.commit()
    conn.close()
    flash(f"Appointment marked as {status}!", "success")
    return redirect(url_for('doctor.dashboard'))


# ---------- ADD TREATMENT ----------
@doctor_bp.route('/treatment/<int:appointment_id>', methods=['GET', 'POST'])
@login_required(role='doctor')
def treatment(appointment_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        diagnosis = request.form.get('diagnosis', '').strip()
        prescription = request.form.get('prescription', '').strip()
        notes = request.form.get('notes', '').strip()

        # insert treatment record
        cursor.execute("""
            INSERT INTO treatment (appointment_id, diagnosis, prescription, notes)
            VALUES (?, ?, ?, ?)
        """, (appointment_id, diagnosis, prescription, notes))

        # mark appointment as Completed (so it appears in patient history immediately)
        cursor.execute("UPDATE appointment SET status = ? WHERE id = ?", ('Completed', appointment_id))

        conn.commit()
        conn.close()
        flash("Treatment details added and appointment marked Completed.", "success")
        return redirect(url_for('doctor.dashboard'))

    # fetch appointment details for display
    cursor.execute("""
        SELECT a.id, p.name AS patient_name, a.date, a.time
        FROM appointment a
        JOIN patient p ON a.patient_id = p.id
        WHERE a.id = ?
    """, (appointment_id,))
    appointment = cursor.fetchone()
    conn.close()

    return render_template('doctor_treatment.html', appointment=appointment)


# ---------- VIEW ALL PATIENTS (WHO HAD APPOINTMENTS WITH THIS DOCTOR) ----------
@doctor_bp.route('/patients')
@login_required(role='doctor')
def patients():
    doctor_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT p.id, p.name, p.contact, p.address
        FROM patient p
        JOIN appointment a ON a.patient_id = p.id
        WHERE a.doctor_id = ?
        ORDER BY p.name ASC
    """, (doctor_id,))
    patients = cursor.fetchall()
    conn.close()
    return render_template('doctor_patient_history.html', patients=patients)


# ---------- VIEW COMPLETE PATIENT HISTORY ----------
@doctor_bp.route('/patient_history/<int:patient_id>')
@login_required(role='doctor')
def patient_history(patient_id):
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # get patient name (optional)
    cursor.execute("SELECT id, name FROM patient WHERE id = ?", (patient_id,))
    patient = cursor.fetchone()

    
    cursor.execute("""
        SELECT t.id          AS treatment_id,
               t.diagnosis   AS diagnosis,
               t.prescription AS prescription,
               t.notes       AS notes,
               a.date        AS date,
               a.time        AS time,
               a.doctor_id   AS doctor_id
        FROM treatment t
        JOIN appointment a ON t.appointment_id = a.id
        WHERE a.patient_id = ?
        ORDER BY a.date DESC, a.time DESC
    """, (patient_id,))
    history = cursor.fetchall()
    conn.close()

    return render_template('doctor_patient_history.html',
                           history=history,
                           patient=patient)

# ---------- UPDATE AVAILABILITY ----------
@doctor_bp.route('/availability', methods=['GET', 'POST'])
@login_required(role='doctor')
def availability():
    doctor_id = session.get('user_id')
    conn = get_db_connection()
    
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if request.method == 'POST':
        availability = request.form.get('availability', '').strip()
        cursor.execute("UPDATE doctor SET availability = ? WHERE id = ?", (availability, doctor_id))
        conn.commit()
        conn.close()
        flash("Availability updated successfully!", "success")
        return redirect(url_for('doctor.availability'))

    
    cursor.execute("SELECT id, availability FROM doctor WHERE id = ?", (doctor_id,))
    doctor = cursor.fetchone()
    conn.close()

    
    return render_template('doctor_availability.html', doctor=doctor)
