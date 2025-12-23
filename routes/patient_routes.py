# routes/patient_routes.py
import sqlite3
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from database import get_db_connection

patient_bp = Blueprint('patient', __name__, url_prefix='/patient')

# ----------------- LOGIN PROTECTION -----------------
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
@patient_bp.route('/register', methods=['GET', 'POST'])
def register_patient():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        contact = request.form.get('contact', '')
        address = request.form.get('address', '')

        if not (name and email and password):
            flash("All fields except contact are required.", "warning")
            return redirect(url_for('patient.register_patient'))

        conn = get_db_connection()
        cursor = conn.cursor()

        # check email exists
        existing = cursor.execute(
            "SELECT id FROM patient WHERE email = ?", (email,)
        ).fetchone()

        if existing:
            flash("Email already registered!", "danger")
            conn.close()
            return redirect(url_for('patient.register_patient'))

        # store hashed password
        from werkzeug.security import generate_password_hash
        hashed_pw = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO patient (name, email, password, contact, address)
            VALUES (?, ?, ?, ?, ?)
        """, (name, email, hashed_pw, contact, address))

        conn.commit()
        conn.close()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')
# ----------------- DASHBOARD -----------------
@patient_bp.route('/dashboard')
@login_required(role='patient')
def dashboard():
    patient_id = session.get('user_id')
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        # Fetch patient info
        cursor.execute("SELECT name, email, contact, address FROM patient WHERE id = ?", (patient_id,))
        patient = cursor.fetchone()

        # Fetch all doctors for "Find Doctor"
        search_query = request.args.get('search', '')
        if search_query:
            cursor.execute("""
                SELECT id, name, specialization, availability
                FROM doctor
                WHERE name LIKE ? OR specialization LIKE ?
            """, (f'%{search_query}%', f'%{search_query}%'))
        else:
            cursor.execute("SELECT id, name, specialization, availability FROM doctor")
        doctors = cursor.fetchall()

        # Upcoming appointments
        cursor.execute("""
            SELECT a.id, d.name AS doctor_name, a.date, a.time, a.status
            FROM appointment a
            JOIN doctor d ON a.doctor_id = d.id
            WHERE a.patient_id = ? AND a.status IN ('Booked', 'Rescheduled')
            ORDER BY a.date ASC, a.time ASC
        """, (patient_id,))
        upcoming = cursor.fetchall()

        # Past appointments with treatment (for quick preview in dashboard)
        cursor.execute("""
            SELECT a.id, a.date, a.time, d.name AS doctor_name, t.diagnosis, t.prescription, t.notes
            FROM appointment a
            JOIN doctor d ON a.doctor_id = d.id
            LEFT JOIN treatment t ON t.appointment_id = a.id
            WHERE a.patient_id = ? AND a.status = 'Completed'
            ORDER BY a.date DESC, a.time DESC
            LIMIT 10
        """, (patient_id,))
        history_preview = cursor.fetchall()

    finally:
        conn.close()

    return render_template('patient_dashboard.html',
                           patient=patient,
                           doctors=doctors,
                           upcoming=upcoming,
                           history=history_preview,
                           search_query=search_query)


# ----------------- UPDATE PROFILE -----------------
@patient_bp.route('/update_profile', methods=['POST'])
@login_required(role='patient')
def update_profile():
    patient_id = session.get('user_id')
    name = request.form.get('name', '').strip()
    contact = request.form.get('contact', '').strip()
    address = request.form.get('address', '').strip()

    if not name:
        flash("Name cannot be empty.", "warning")
        return redirect(url_for('patient.dashboard'))

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE patient SET name = ?, contact = ?, address = ? WHERE id = ?
        """, (name, contact, address, patient_id))
        conn.commit()
        flash("Profile updated successfully!", "success")
    except Exception as e:
        flash(f"Error updating profile: {e}", "danger")
    finally:
        if conn:
            conn.close()

    return redirect(url_for('patient.dashboard'))


# ----------------- BOOK APPOINTMENT (with conflict prevention) -----------------
@patient_bp.route('/book_appointment', methods=['POST'])
@login_required(role='patient')
def book_appointment():
    patient_id = session.get('user_id')
    doctor_id = request.form.get('doctor_id')
    date = request.form.get('date')
    time = request.form.get('time')

    if not (doctor_id and date and time):
        flash("All fields are required!", "warning")
        return redirect(url_for('patient.dashboard'))

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Conflict check: same doctor, same date, same time, status is Booked or Rescheduled
        cursor.execute("""
            SELECT id, status FROM appointment
            WHERE doctor_id = ? AND date = ? AND time = ? AND status IN ('Booked', 'Rescheduled')
        """, (doctor_id, date, time))
        conflict = cursor.fetchone()
        if conflict:
            flash("This time slot is already booked for the selected doctor. Please choose another slot.", "warning")
            return redirect(url_for('patient.dashboard'))

        # Optional: Prevent patient double-booking same time with any doctor
        cursor.execute("""
            SELECT id FROM appointment
            WHERE patient_id = ? AND date = ? AND time = ? AND status IN ('Booked', 'Rescheduled')
        """, (patient_id, date, time))
        patient_conflict = cursor.fetchone()
        if patient_conflict:
            flash("You already have an appointment at this date/time. Please reschedule that first.", "warning")
            return redirect(url_for('patient.dashboard'))

        # Insert appointment
        cursor.execute("""
            INSERT INTO appointment (doctor_id, patient_id, date, time, status)
            VALUES (?, ?, ?, ?, 'Booked')
        """, (doctor_id, patient_id, date, time))
        conn.commit()
        flash("Appointment booked successfully!", "success")
    except Exception as e:
        flash(f"Error booking appointment: {e}", "danger")
    finally:
        if conn:
            conn.close()

    return redirect(url_for('patient.dashboard'))

# Cancel appointment (patient)
@patient_bp.route('/cancel_appointment/<int:appointment_id>', methods=['POST', 'GET'])
@login_required(role='patient')
def cancel_appointment(appointment_id):
    patient_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor()

    # get current status and owner
    cursor.execute("SELECT status, patient_id FROM appointment WHERE id = ?", (appointment_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        flash("Appointment not found.", "warning")
        return redirect(url_for('patient.dashboard'))

    status = row[0]
    owner_id = row[1]

    if owner_id != patient_id:
        conn.close()
        flash("You are not allowed to cancel this appointment.", "danger")
        return redirect(url_for('patient.dashboard'))

    if status == 'Completed':
        conn.close()
        flash("Cannot cancel a completed appointment.", "warning")
        return redirect(url_for('patient.dashboard'))

    # allowed to cancel if Booked or other non-Completed
    cursor.execute("UPDATE appointment SET status = ? WHERE id = ?", ('Cancelled', appointment_id))
    conn.commit()
    conn.close()
    flash("Appointment cancelled successfully.", "success")
    return redirect(url_for('patient.dashboard'))





# View patient medical history (for the logged-in patient)

@patient_bp.route('/history')
@login_required(role='patient')
def history():
    """
    Return patient's appointment + treatment history with named columns:
      date, time, doctor_name, diagnosis, prescription, notes
    """
    patient_id = session.get('user_id')

    conn = get_db_connection()
    # Make rows behave like dicts / attribute accessible
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            a.date     AS date,
            a.time     AS time,
            d.name     AS doctor_name,
            t.diagnosis    AS diagnosis,
            t.prescription AS prescription,
            t.notes        AS notes
        FROM appointment a
        LEFT JOIN doctor d ON a.doctor_id = d.id
        LEFT JOIN treatment t ON t.appointment_id = a.id
        WHERE a.patient_id = ?
        ORDER BY a.date DESC, a.time DESC
    """, (patient_id,))

    history_rows = cursor.fetchall()
    conn.close()

    # history_rows are sqlite3.Row objects with keys used in template
    return render_template('patient_history.html', history=history_rows)

