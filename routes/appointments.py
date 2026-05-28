from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import query
from utils import login_required

appointments_bp = Blueprint('appointments', __name__)

@appointments_bp.route('/appointments')
@login_required
def list_appointments():
    uid, role = session['user_id'], session['role']
    page = max(1, int(request.args.get('page', 1)))
    per_page = 20
    offset = (page - 1) * per_page
    if role == 'doctor':
        appointments = query(
            """SELECT a.*, p.full_name as patient_name, d.full_name as doctor_name
               FROM appointments a
               JOIN patients p ON a.patient_id=p.id
               JOIN doctors d ON a.doctor_id=d.id
               WHERE d.user_id=%s
               ORDER BY a.appointment_date DESC LIMIT %s OFFSET %s""",
            (uid, per_page, offset), fetchall=True, user_id=uid, role=role
        )
        total = query("SELECT COUNT(*) as c FROM appointments WHERE doctor_id=(SELECT id FROM doctors WHERE user_id=%s)",
                      (uid,), fetchone=True, user_id=uid, role=role)['c']
    else:
        appointments = query(
            """SELECT a.*, p.full_name as patient_name, d.full_name as doctor_name
               FROM appointments a
               JOIN patients p ON a.patient_id=p.id
               JOIN doctors d ON a.doctor_id=d.id
               ORDER BY a.appointment_date DESC LIMIT %s OFFSET %s""",
            (per_page, offset), fetchall=True, user_id=uid, role=role
        )
        total = query("SELECT COUNT(*) as c FROM appointments", fetchone=True, user_id=uid, role=role)['c']
    total_pages = (total + per_page - 1) // per_page
    return render_template('appointments.html', appointments=appointments, page=page, total_pages=total_pages)

@appointments_bp.route('/appointments/add', methods=['GET', 'POST'])
@login_required
def add_appointment():
    uid, role = session['user_id'], session['role']
    preselected_patient = request.args.get('patient_id', '')
    if request.method == 'POST':
        try:
            query(
                """INSERT INTO appointments (patient_id, doctor_id, appointment_date, status, reason, notes)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (request.form['patient_id'], request.form['doctor_id'],
                 request.form['appointment_date'], request.form.get('status', 'scheduled'),
                 request.form.get('reason'), request.form.get('notes')),
                user_id=uid, role=role
            )
            flash('Appointment scheduled.', 'success')
            return redirect(url_for('appointments.list_appointments'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    patients = query("SELECT id, full_name, patient_number FROM patients ORDER BY full_name", fetchall=True, user_id=uid, role=role)
    if role == 'doctor':
        doctors = query("SELECT id, full_name FROM doctors WHERE user_id=%s", (uid,), fetchall=True, user_id=uid, role=role)
    else:
        doctors = query("SELECT id, full_name FROM doctors ORDER BY full_name", fetchall=True, user_id=uid, role=role)
    return render_template('add_appointment.html', patients=patients, doctors=doctors, preselected_patient=preselected_patient)

@appointments_bp.route('/appointments/<uuid:appt_id>/status', methods=['POST'])
@login_required
def update_status(appt_id):
    uid, role = session['user_id'], session['role']
    status = request.form['status']
    query("UPDATE appointments SET status=%s WHERE id=%s", (status, str(appt_id)), user_id=uid, role=role)
    flash('Appointment status updated.', 'success')
    return redirect(url_for('appointments.list_appointments'))
