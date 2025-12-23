# auth.py
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
import sqlite3, os
from werkzeug.security import generate_password_hash, check_password_hash
from utils.helpers import login_required

auth_bp = Blueprint('auth', __name__, template_folder='templates')

DB_PATH = os.path.join(os.path.dirname(__file__), "hospital.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@auth_bp.route('/', methods=['GET', 'POST'])
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email_or_username = request.form['email']
        password = request.form['password']

        conn = get_db()
        cur = conn.cursor()

        # Check admin by username
        cur.execute("SELECT * FROM admin WHERE username = ?", (email_or_username,))
        admin = cur.fetchone()
        if admin and check_password_hash(admin['password'], password):
            session.clear()
            session['role'] = 'admin'
            session['user'] = admin['username']
            flash("Logged in as admin.", "success")
            conn.close()
            return redirect(url_for('admin.dashboard'))

        # Check doctor by email
        cur.execute("SELECT * FROM doctor WHERE email = ?", (email_or_username,))
        doctor = cur.fetchone()
        if doctor and check_password_hash(doctor['password'], password):
            session.clear()
            session['role'] = 'doctor'
            session['user'] = doctor['name']
            session['doctor_id'] = doctor['id']
            flash("Logged in as doctor.", "success")
            conn.close()
            return redirect(url_for('doctor.dashboard'))

        # Check patient by email
        cur.execute("SELECT * FROM patient WHERE email = ?", (email_or_username,))
        patient = cur.fetchone()
        if patient and check_password_hash(patient['password'], password):
            session.clear()
            session['role'] = 'patient'
            session['user'] = patient['name']
            session['patient_id'] = patient['id']
            flash("Logged in as patient.", "success")
            conn.close()
            return redirect(url_for('patient.dashboard'))

        conn.close()
        flash("Invalid credentials.", "danger")
    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    # Only patient registration
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        contact = request.form.get('contact')
        address = request.form.get('address')

        if not (name and email and password):
            flash("Please fill required fields.", "warning")
            return redirect(url_for('auth.register'))

        conn = get_db()
        cur = conn.cursor()
        try:
            hashed = generate_password_hash(password)
            cur.execute("INSERT INTO patient (name, email, password, contact, address) VALUES (?, ?, ?, ?, ?)",
                        (name, email, hashed, contact, address))
            conn.commit()
            flash("Registration successful. Please login.", "success")
            conn.close()
            return redirect(url_for('auth.login'))
        except sqlite3.IntegrityError:
            flash("Email already registered.", "danger")
        finally:
            conn.close()

    return render_template('register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('auth.login'))
