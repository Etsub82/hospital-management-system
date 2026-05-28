from flask import Blueprint, render_template, session
from db import query
from utils import login_required
from datetime import datetime, timedelta

alerts_bp = Blueprint('alerts', __name__)

def get_dashboard_alerts(uid, role):
    """Returns appointment and payment alerts for the dashboard bell icon."""
    alerts = []

    # Appointment reminders: appointments in next 24 hours not yet alerted
    if role in ('admin', 'manager', 'receptionist'):
        upcoming = query(
            """SELECT a.id, a.appointment_date, p.full_name as patient_name, d.full_name as doctor_name
               FROM appointments a
               JOIN patients p ON a.patient_id = p.id
               JOIN doctors d ON a.doctor_id = d.id
               WHERE a.status = 'scheduled'
               AND a.appointment_date BETWEEN NOW() AND NOW() + INTERVAL '24 hours'
               ORDER BY a.appointment_date""",
            fetchall=True, user_id=uid, role=role
        )
        for appt in (upcoming or []):
            alerts.append({
                'type': 'appointment',
                'icon': 'bi-calendar-check',
                'color': 'warning',
                'message': f"Appointment: {appt['patient_name']} with Dr. {appt['doctor_name']}",
                'time': appt['appointment_date'].strftime('%Y-%m-%d %H:%M')
            })

    # Payment alerts: overdue or pending doctor payments
    if role == 'admin':
        overdue = query(
            """SELECT pa.*, d.full_name as doctor_name, dp.amount, dp.payment_type
               FROM payment_alerts pa
               JOIN doctor_payments dp ON pa.doctor_payment_id = dp.id
               JOIN doctors d ON dp.doctor_id = d.id
               WHERE pa.is_acknowledged = FALSE
               AND pa.alert_status IN ('pending', 'overdue')
               ORDER BY pa.due_date""",
            fetchall=True, user_id=uid, role=role
        )
        for p in (overdue or []):
            status_color = 'danger' if p['alert_status'] == 'overdue' else 'info'
            alerts.append({
                'type': 'payment',
                'icon': 'bi-cash-coin',
                'color': status_color,
                'message': f"Payment {p['alert_status']}: Dr. {p['doctor_name']} — ${p['amount']}",
                'time': str(p['due_date'])
            })

    return alerts
