from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import query
from utils import login_required, role_required

patients_bp = Blueprint('patients', __name__)


@patients_bp.route('/patients')
@login_required
@role_required('admin', 'manager', 'doctor', 'receptionist')
def list_patients():
    uid, role = session['user_id'], session['role']
    page = max(1, int(request.args.get('page', 1)))
    per_page = 20
    offset = (page - 1) * per_page
    if role == 'doctor':
        patients = query(
            'SELECT DISTINCT p.* FROM patients p WHERE p.id IN (SELECT patient_id FROM medical_records WHERE doctor_id=(SELECT id FROM doctors WHERE user_id=%s) UNION SELECT patient_id FROM appointments WHERE doctor_id=(SELECT id FROM doctors WHERE user_id=%s)) ORDER BY p.full_name LIMIT %s OFFSET %s',
            (uid, uid, per_page, offset), fetchall=True, user_id=uid, role=role
        )
        total = query(
            'SELECT COUNT(DISTINCT p.id) as c FROM patients p WHERE p.id IN (SELECT patient_id FROM medical_records WHERE doctor_id=(SELECT id FROM doctors WHERE user_id=%s) UNION SELECT patient_id FROM appointments WHERE doctor_id=(SELECT id FROM doctors WHERE user_id=%s))',
            (uid, uid), fetchone=True, user_id=uid, role=role
        )['c']
    else:
        patients = query('SELECT * FROM patients ORDER BY created_at DESC LIMIT %s OFFSET %s', (per_page, offset), fetchall=True, user_id=uid, role=role)
        total = query('SELECT COUNT(*) as c FROM patients', fetchone=True, user_id=uid, role=role)['c']
    total_pages = (total + per_page - 1) // per_page
    return render_template('patients.html', patients=patients, page=page, total_pages=total_pages)


@patients_bp.route('/patients/register', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'manager', 'receptionist')
def register_patient():
    uid, role = session['user_id'], session['role']
    if request.method == 'POST':
        try:
            patient = query(
                'INSERT INTO patients (full_name, date_of_birth, gender, phone, email, address, emergency_contact, patient_number) VALUES (%s,%s,%s,%s,%s,%s,%s, generate_patient_number()) RETURNING id, patient_number',
                (request.form['full_name'], request.form.get('date_of_birth') or None,
                 request.form.get('gender'), request.form.get('phone'),
                 request.form.get('email'), request.form.get('address'),
                 request.form.get('emergency_contact')),
                fetchone=True, user_id=uid, role=role
            )
            flash('Patient registered. ID: ' + str(patient['patient_number']) + '. Now schedule an appointment.', 'success')
            return redirect(url_for('appointments.add_appointment', patient_id=str(patient['id'])))
        except Exception as e:
            flash('Error: ' + str(e), 'danger')
    return render_template('register_patient.html')


@patients_bp.route('/patients/add', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'manager', 'doctor')
def add_patient():
    if request.method == 'POST':
        uid, role = session['user_id'], session['role']
        try:
            query(
                'INSERT INTO patients (full_name, date_of_birth, gender, phone, email, address, emergency_contact, patient_number) VALUES (%s,%s,%s,%s,%s,%s,%s, generate_patient_number())',
                (request.form['full_name'], request.form.get('date_of_birth') or None,
                 request.form.get('gender'), request.form.get('phone'),
                 request.form.get('email'), request.form.get('address'),
                 request.form.get('emergency_contact')),
                user_id=uid, role=role
            )
            flash('Patient added.', 'success')
            return redirect(url_for('patients.list_patients'))
        except Exception as e:
            flash('Error: ' + str(e), 'danger')
    return render_template('add_patient.html')


@patients_bp.route('/patients/<uuid:patient_id>')
@login_required
@role_required('admin', 'manager', 'doctor')
def view_patient(patient_id):
    uid, role = session['user_id'], session['role']
    patient = query('SELECT * FROM patients WHERE id=%s', (str(patient_id),), fetchone=True, user_id=uid, role=role)
    records = query(
        'SELECT mr.*, d.full_name as doctor_name FROM medical_records mr JOIN doctors d ON mr.doctor_id=d.id WHERE mr.patient_id=%s ORDER BY mr.visit_date DESC',
        (str(patient_id),), fetchall=True, user_id=uid, role=role
    )
    appointments = query(
        'SELECT a.*, d.full_name as doctor_name FROM appointments a JOIN doctors d ON a.doctor_id=d.id WHERE a.patient_id=%s ORDER BY a.appointment_date DESC',
        (str(patient_id),), fetchall=True, user_id=uid, role=role
    )
    return render_template('patient_detail.html', patient=patient, records=records, appointments=appointments)
