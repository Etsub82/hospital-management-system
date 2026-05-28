from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import query
from utils import login_required, role_required

records_bp = Blueprint('records', __name__)

@records_bp.route('/records')
@login_required
@role_required('admin', 'manager', 'doctor')
def list_records():
    uid, role = session['user_id'], session['role']
    page = max(1, int(request.args.get('page', 1)))
    per_page = 20
    offset = (page - 1) * per_page
    if role == 'doctor':
        records = query(
            """SELECT mr.*, p.full_name as patient_name, d.full_name as doctor_name
               FROM medical_records mr
               JOIN patients p ON mr.patient_id=p.id
               JOIN doctors d ON mr.doctor_id=d.id
               WHERE d.user_id=%s
               ORDER BY mr.visit_date DESC LIMIT %s OFFSET %s""",
            (uid, per_page, offset), fetchall=True, user_id=uid, role=role
        )
        total = query("SELECT COUNT(*) as c FROM medical_records WHERE doctor_id=(SELECT id FROM doctors WHERE user_id=%s)",
                      (uid,), fetchone=True, user_id=uid, role=role)['c']
    else:
        records = query(
            """SELECT mr.*, p.full_name as patient_name, d.full_name as doctor_name
               FROM medical_records mr
               JOIN patients p ON mr.patient_id=p.id
               JOIN doctors d ON mr.doctor_id=d.id
               ORDER BY mr.visit_date DESC LIMIT %s OFFSET %s""",
            (per_page, offset), fetchall=True, user_id=uid, role=role
        )
        total = query("SELECT COUNT(*) as c FROM medical_records", fetchone=True, user_id=uid, role=role)['c']
    total_pages = (total + per_page - 1) // per_page
    return render_template('records.html', records=records, page=page, total_pages=total_pages)

@records_bp.route('/records/add', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'manager', 'doctor')
def add_record():
    uid, role = session['user_id'], session['role']
    if request.method == 'POST':
        try:
            query(
                """INSERT INTO medical_records (patient_id, doctor_id, visit_date, diagnosis, treatment, prescription, notes)
                   VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                (request.form['patient_id'], request.form['doctor_id'],
                 request.form['visit_date'], request.form['diagnosis'],
                 request.form.get('treatment'), request.form.get('prescription'),
                 request.form.get('notes')),
                user_id=uid, role=role
            )
            flash('Medical record saved.', 'success')
            return redirect(url_for('records.list_records'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    patients = query("SELECT id, full_name FROM patients ORDER BY full_name", fetchall=True, user_id=uid, role=role)
    # Doctors only see themselves; admin/manager see all
    if role == 'doctor':
        doctors = query("SELECT id, full_name FROM doctors WHERE user_id=%s", (uid,), fetchall=True, user_id=uid, role=role)
    else:
        doctors = query("SELECT id, full_name FROM doctors ORDER BY full_name", fetchall=True, user_id=uid, role=role)
    return render_template('add_record.html', patients=patients, doctors=doctors)
