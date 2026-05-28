from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import query
from utils import login_required, role_required

doctor_payments_bp = Blueprint('doctor_payments', __name__)

@doctor_payments_bp.route('/doctor-payments')
@login_required
@role_required('admin', 'doctor')
def list_payments():
    uid, role = session['user_id'], session['role']
    if role == 'doctor':
        payments = query(
            """SELECT dp.*, d.full_name as doctor_name, pa.alert_status
               FROM doctor_payments dp
               JOIN doctors d ON dp.doctor_id = d.id
               LEFT JOIN payment_alerts pa ON pa.doctor_payment_id = dp.id
               WHERE dp.doctor_id = (SELECT id FROM doctors WHERE user_id=%s)
               ORDER BY dp.paid_at DESC""",
            (uid,), fetchall=True, user_id=uid, role=role
        )
        monthly_summary = None
    else:
        payments = query(
            """SELECT dp.*, d.full_name as doctor_name, pa.alert_status
               FROM doctor_payments dp
               JOIN doctors d ON dp.doctor_id = d.id
               LEFT JOIN payment_alerts pa ON pa.doctor_payment_id = dp.id
               ORDER BY dp.paid_at DESC""",
            fetchall=True, user_id=uid, role=role
        )
        monthly_summary = query(
            """SELECT period,
                      COUNT(*) as total_count,
                      SUM(amount) as total_amount,
                      COUNT(CASE WHEN pa.alert_status = 'paid' OR pa.alert_status IS NULL THEN 1 END) as paid_count
               FROM doctor_payments dp
               LEFT JOIN payment_alerts pa ON pa.doctor_payment_id = dp.id
               GROUP BY period ORDER BY period DESC LIMIT 6""",
            fetchall=True, user_id=uid, role=role
        )

    return render_template('doctor_payments.html', payments=payments, monthly_summary=monthly_summary)

@doctor_payments_bp.route('/doctor-payments/add', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def add_payment():
    uid, role = session['user_id'], session['role']
    if request.method == 'POST':
        try:
            payment = query(
                """INSERT INTO doctor_payments (doctor_id, payment_type, amount, period, notes, created_by)
                   VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
                (request.form['doctor_id'], request.form['payment_type'],
                 request.form['amount'], request.form.get('period'),
                 request.form.get('notes'), uid),
                fetchone=True, user_id=uid, role=role
            )
            # Create payment alert if due_date provided
            due_date = request.form.get('due_date')
            if due_date and payment:
                query(
                    """INSERT INTO payment_alerts (doctor_payment_id, due_date, alert_status)
                       VALUES (%s, %s, 'pending')""",
                    (str(payment['id']), due_date),
                    user_id=uid, role=role
                )
            flash('Payment recorded.', 'success')
            return redirect(url_for('doctor_payments.list_payments'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')
    doctors = query("SELECT id, full_name FROM doctors ORDER BY full_name", fetchall=True, user_id=uid, role=role)
    return render_template('add_doctor_payment.html', doctors=doctors)

@doctor_payments_bp.route('/doctor-payments/<uuid:payment_id>/acknowledge', methods=['POST'])
@login_required
@role_required('admin')
def acknowledge_alert(payment_id):
    uid, role = session['user_id'], session['role']
    query(
        "UPDATE payment_alerts SET is_acknowledged=TRUE, alert_status='paid' WHERE doctor_payment_id=%s",
        (str(payment_id),), user_id=uid, role=role
    )
    flash('Payment alert acknowledged.', 'success')
    return redirect(url_for('doctor_payments.list_payments'))
