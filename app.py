from flask import Flask, render_template, session, redirect, url_for
from config import Config
from routes.auth import auth_bp
from routes.doctors import doctors_bp
from routes.patients import patients_bp
from routes.records import records_bp
from routes.appointments import appointments_bp
from routes.billing import billing_bp
from routes.doctor_payments import doctor_payments_bp
from routes.alerts import alerts_bp, get_dashboard_alerts
from routes.receptionist import receptionist_bp
from routes.change_password import change_password_bp
from utils import login_required
from db import query

app = Flask(__name__)
app.config.from_object(Config)

app.register_blueprint(auth_bp)
app.register_blueprint(doctors_bp)
app.register_blueprint(patients_bp)
app.register_blueprint(records_bp)
app.register_blueprint(appointments_bp)
app.register_blueprint(billing_bp)
app.register_blueprint(doctor_payments_bp)
app.register_blueprint(alerts_bp)
app.register_blueprint(receptionist_bp)
app.register_blueprint(change_password_bp)

@app.context_processor
def inject_alerts():
    if 'user_id' in session:
        try:
            alerts = get_dashboard_alerts(session['user_id'], session['role'])
        except Exception:
            alerts = []
        return {'nav_alerts': alerts}
    return {'nav_alerts': []}

@app.route('/')
@login_required
def dashboard():
    uid, role = session['user_id'], session['role']

    if role == 'receptionist':
        return redirect(url_for('appointments.list_appointments'))

    stats = {}
    doctor_info = None

    if role in ('admin', 'manager'):
        # Single query for all stats
        row = query(
            """SELECT
                (SELECT COUNT(*) FROM doctors) as doctors,
                (SELECT COUNT(*) FROM patients) as patients,
                (SELECT COUNT(*) FROM appointments WHERE appointment_date::date = CURRENT_DATE) as appointments_today,
                (SELECT COUNT(*) FROM medical_records) as records""",
            fetchone=True, user_id=uid, role=role
        )
        stats = dict(row)
    else:
        # Single query for doctor stats + info
        row = query(
            """SELECT
                (SELECT COUNT(DISTINCT patient_id) FROM medical_records WHERE doctor_id=d.id) as my_patients,
                (SELECT COUNT(*) FROM appointments WHERE doctor_id=d.id AND appointment_date::date=CURRENT_DATE) as my_appointments_today,
                (SELECT COUNT(*) FROM medical_records WHERE doctor_id=d.id) as my_records,
                d.full_name, d.specialization
               FROM doctors d WHERE d.user_id=%s""",
            (uid,), fetchone=True, user_id=uid, role=role
        )
        if row:
            stats = {'my_patients': row['my_patients'], 'my_appointments_today': row['my_appointments_today'], 'my_records': row['my_records']}
            doctor_info = {'full_name': row['full_name'], 'specialization': row['specialization']}

    # Single upcoming appointments query
    if role in ('admin', 'manager'):
        upcoming = query(
            """SELECT a.appointment_date, p.full_name as patient_name, d.full_name as doctor_name, a.reason, a.status
               FROM appointments a JOIN patients p ON a.patient_id=p.id JOIN doctors d ON a.doctor_id=d.id
               WHERE a.status='scheduled' AND a.appointment_date >= NOW()
               ORDER BY a.appointment_date LIMIT 5""",
            fetchall=True, user_id=uid, role=role
        )
    else:
        upcoming = query(
            """SELECT a.appointment_date, p.full_name as patient_name, d.full_name as doctor_name, a.reason, a.status
               FROM appointments a JOIN patients p ON a.patient_id=p.id JOIN doctors d ON a.doctor_id=d.id
               WHERE a.status='scheduled' AND a.appointment_date >= NOW() AND d.user_id=%s
               ORDER BY a.appointment_date LIMIT 5""",
            (uid,), fetchall=True, user_id=uid, role=role
        )

    return render_template('dashboard.html', stats=stats, upcoming=upcoming, role=role, doctor_info=doctor_info)

if __name__ == '__main__':
    app.run(debug=False)
