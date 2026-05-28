from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import query

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        user = query(
            "SELECT id, email, role, is_active FROM users WHERE email=%s AND password_hash=crypt(%s, password_hash)",
            (email, password), fetchone=True
        )
        if not user:
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('auth.login'))
        if not user['is_active']:
            flash('Account is disabled. Contact admin.', 'warning')
            return redirect(url_for('auth.login'))

        session['user_id'] = str(user['id'])
        session['email'] = user['email']
        session['role'] = user['role']

        # Fetch doctor_id if role is doctor
        if user['role'] == 'doctor':
            doc = query("SELECT id FROM doctors WHERE user_id=%s", (str(user['id']),), fetchone=True)
            session['doctor_id'] = str(doc['id']) if doc else None

        return redirect(url_for('dashboard'))
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
