from flask import Blueprint, render_template, request, redirect, url_for, flash, session
import secrets, string
from db import query
from utils import login_required, role_required

receptionist_bp = Blueprint('receptionist', __name__)

def gen_pass(n=10):
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(n))

@receptionist_bp.route('/receptionists')
@login_required
@role_required('admin', 'doctor')
def list_receptionists():
    uid, role = session['user_id'], session['role']
    recs = query('SELECT id, email, is_active, created_at FROM users WHERE role=%s ORDER BY created_at DESC', ('receptionist',), fetchall=True, user_id=uid, role=role)
    return render_template('receptionists.html', receptionists=recs)

@receptionist_bp.route('/receptionists/add', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'doctor')
def add_receptionist():
    uid, role = session['user_id'], session['role']
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        temp_password = gen_pass()
        try:
            query('INSERT INTO users (email, password_hash, role) VALUES (%s, crypt(%s, gen_salt(%s)), %s)', (email, temp_password, 'bf', 'receptionist'))
            flash('Receptionist added. Temp password: ' + temp_password + ' - share securely.', 'success')
            return redirect(url_for('receptionist.list_receptionists'))
        except Exception as e:
            flash('Error: ' + str(e), 'danger')
    return render_template('add_receptionist.html')

@receptionist_bp.route('/receptionists/toggle/<uuid:user_id>', methods=['POST'])
@login_required
@role_required('admin', 'doctor')
def toggle_receptionist(user_id):
    uid, role = session['user_id'], session['role']
    u = query('SELECT is_active FROM users WHERE id=%s', (str(user_id),), fetchone=True, user_id=uid, role=role)
    if u:
        query('UPDATE users SET is_active=%s WHERE id=%s', (not u['is_active'], str(user_id)), user_id=uid, role=role)
        flash('Status updated.', 'success')
    return redirect(url_for('receptionist.list_receptionists'))

@receptionist_bp.route('/receptionists/delete/<uuid:user_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_receptionist(user_id):
    uid, role = session['user_id'], session['role']
    query('DELETE FROM users WHERE id=%s AND role=%s', (str(user_id), 'receptionist'), user_id=uid, role=role)
    flash('Receptionist removed.', 'success')
    return redirect(url_for('receptionist.list_receptionists'))
