import secrets
import string
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import query
from utils import login_required, role_required

doctors_bp = Blueprint('doctors', __name__)


def generate_temp_password(length=12):
    chars = string.ascii_letters + string.digits
    return ''.join(secrets.choice(chars) for _ in range(length))


@doctors_bp.route('/doctors')
@login_required
@role_required('admin', 'manager')
def list_doctors():
    uid, role = session['user_id'], session['role']
    doctors = query(
        'SELECT d.*, u.email, u.is_active FROM doctors d JOIN users u ON d.user_id=u.id ORDER BY d.full_name',
        fetchall=True, user_id=uid, role=role
    )
    return render_template('doctors.html', doctors=doctors)


@doctors_bp.route('/doctors/add', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def add_doctor():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        full_name = request.form['full_name']
        specialization = request.form['specialization']
        license_number = request.form['license_number']
        phone = request.form.get('phone', '')
        temp_password = generate_temp_password()
        try:
            user = query(
                'INSERT INTO users (email, password_hash, role) VALUES (%s, crypt(%s, gen_salt(%s)), %s) RETURNING id',
                (email, temp_password, 'bf', 'doctor'), fetchone=True
            )
            query(
                'INSERT INTO doctors (user_id, full_name, email, specialization, license_number, phone) VALUES (%s,%s,%s,%s,%s,%s)',
                (str(user['id']), full_name, email, specialization, license_number, phone)
            )
            flash('Doctor added. Temporary password: ' + temp_password + ' - share this securely. Doctor must change it on first login.', 'success')
            return redirect(url_for('doctors.list_doctors'))
        except Exception as e:
            flash('Error: ' + str(e), 'danger')
    return render_template('add_doctor.html')


@doctors_bp.route('/doctors/edit/<uuid:doctor_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def edit_doctor(doctor_id):
    uid, role = session['user_id'], session['role']
    doctor = query(
        'SELECT d.*, u.is_active FROM doctors d JOIN users u ON d.user_id=u.id WHERE d.id=%s',
        (str(doctor_id),), fetchone=True, user_id=uid, role=role
    )
    if not doctor:
        flash('Doctor not found.', 'danger')
        return redirect(url_for('doctors.list_doctors'))
    if request.method == 'POST':
        try:
            query(
                'UPDATE doctors SET full_name=%s, specialization=%s, phone=%s WHERE id=%s',
                (request.form['full_name'], request.form['specialization'],
                 request.form.get('phone'), str(doctor_id)),
                user_id=uid, role=role
            )
            query(
                'UPDATE users SET is_active=%s WHERE id=%s',
                (request.form.get('is_active') == 'on', str(doctor['user_id'])),
                user_id=uid, role=role
            )
            flash('Doctor updated.', 'success')
            return redirect(url_for('doctors.list_doctors'))
        except Exception as e:
            flash('Error: ' + str(e), 'danger')
    return render_template('edit_doctor.html', doctor=doctor)


@doctors_bp.route('/doctors/delete/<uuid:doctor_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_doctor(doctor_id):
    uid, role = session['user_id'], session['role']
    doc = query('SELECT user_id FROM doctors WHERE id=%s', (str(doctor_id),), fetchone=True, user_id=uid, role=role)
    if doc:
        query('DELETE FROM users WHERE id=%s', (str(doc['user_id']),), user_id=uid, role=role)
        flash('Doctor removed.', 'success')
    return redirect(url_for('doctors.list_doctors'))
