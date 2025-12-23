# utils/helpers.py
from functools import wraps
from flask import session, redirect, url_for, flash

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'role' not in session:
            flash("Please login first.", "warning")
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'role' not in session:
                flash("Please login first.", "warning")
                return redirect(url_for('auth.login'))
            if session.get('role') != role:
                flash("You are not authorized to view this page.", "danger")
                # redirect to their dashboard
                r = session.get('role')
                if r == 'admin':
                    return redirect(url_for('admin.dashboard'))
                if r == 'doctor':
                    return redirect(url_for('doctor.dashboard'))
                if r == 'patient':
                    return redirect(url_for('patient.dashboard'))
                return redirect(url_for('auth.login'))
            return f(*args, **kwargs)
        return decorated
    return decorator
