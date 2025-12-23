# app.py
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

from database import get_db_connection, init_db
from routes.doctor_routes import doctor_bp
from routes.patient_routes import patient_bp
from routes.admin_routes import admin_bp

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Register blueprints
app.register_blueprint(admin_bp)
app.register_blueprint(doctor_bp)
app.register_blueprint(patient_bp)

# ==================== INIT DATABASE ====================
init_db()

# ---------- CREATE DEFAULT ADMIN ----------
def create_default_admin():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM admin WHERE username = ?", ("admin",))
    if not cursor.fetchone():
        hashed_pw = generate_password_hash("admin123")
        cursor.execute("INSERT INTO admin (username, password) VALUES (?, ?)", ("admin", hashed_pw))
        conn.commit()
        print("✅ Default admin created: username='admin', password='admin123'")
    conn.close()

create_default_admin()

# ==================== HELPER (local) ====================
def login_required(role=None):
    """Decorator to restrict access by login role (used by routes defined in this file)."""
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

# ==================== ROUTES ====================
@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    return redirect(url_for('patient.register_patient'))

# ---------- LOGIN ----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        role = request.form.get('role', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        conn = get_db_connection()

        user = None
        if role == 'admin':
            user = conn.execute('SELECT * FROM admin WHERE username = ?', (email,)).fetchone()
        elif role == 'doctor':
            user = conn.execute('SELECT * FROM doctor WHERE email = ?', (email,)).fetchone()
        elif role == 'patient':
            user = conn.execute('SELECT * FROM patient WHERE email = ?', (email,)).fetchone()

        
        if user:
            pw_index = 2 if role == 'admin' else 3
            try:
                stored_pw = user[pw_index]
            except Exception:
                stored_pw = None

            if stored_pw and check_password_hash(stored_pw, password):
                session['role'] = role
                session['user_id'] = user[0]
                flash('Login successful!', 'success')

                if role == 'admin':
                    return redirect(url_for('admin.admin_dashboard'))
                elif role == 'doctor':
                    return redirect(url_for('doctor.dashboard'))
                else:
                    return redirect(url_for('patient.dashboard'))

        flash('Invalid credentials. Please try again.', 'danger')
        conn.close()

    return render_template('login.html')

# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect(url_for('login'))


# Tenant placeholders (these are handled by blueprints, kept for safety)
@app.route('/doctor/dashboard')
def doc_dashboard_redirect():
    return redirect(url_for('doctor.dashboard'))

@app.route('/patient/dashboard')
def pat_dashboard_redirect():
    return redirect(url_for('patient.dashboard'))

# ==================== MAIN ====================
if __name__ == '__main__':
    # If you previously used threaded=False, keep it. Default is fine for dev.
    app.run(debug=True)
