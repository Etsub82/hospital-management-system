from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import query
from utils import login_required, role_required

billing_bp = Blueprint('billing', __name__)

@billing_bp.route('/billing')
@login_required
@role_required('admin', 'manager')
def list_invoices():
    uid, role = session['user_id'], session['role']
    invoices = query(
        """SELECT i.*, p.full_name as patient_name
           FROM invoices i JOIN patients p ON i.patient_id=p.id
           ORDER BY i.created_at DESC""",
        fetchall=True, user_id=uid, role=role
    )
    return render_template('billing.html', invoices=invoices)

@billing_bp.route('/billing/add', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'manager')
def add_invoice():
    uid, role = session['user_id'], session['role']
    if request.method == 'POST':
        try:
            query(
                """INSERT INTO invoices (patient_id, service_description, amount, payment_status, created_by)
                   VALUES (%s, %s, %s, %s, %s)""",
                (request.form['patient_id'], request.form['service_description'],
                 request.form['amount'], request.form.get('payment_status', 'unpaid'), uid),
                user_id=uid, role=role
            )
            flash('Invoice created.', 'success')
            return redirect(url_for('billing.list_invoices'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')
    patients = query("SELECT id, full_name FROM patients ORDER BY full_name", fetchall=True, user_id=uid, role=role)
    return render_template('add_invoice.html', patients=patients)

@billing_bp.route('/billing/<uuid:invoice_id>/pay', methods=['POST'])
@login_required
@role_required('admin', 'manager')
def mark_paid(invoice_id):
    uid, role = session['user_id'], session['role']
    query(
        "UPDATE invoices SET payment_status='paid', paid_at=NOW() WHERE id=%s",
        (str(invoice_id),), user_id=uid, role=role
    )
    flash('Invoice marked as paid.', 'success')
    return redirect(url_for('billing.list_invoices'))

@billing_bp.route('/billing/<uuid:invoice_id>/delete', methods=['POST'])
@login_required
@role_required('admin')
def delete_invoice(invoice_id):
    uid, role = session['user_id'], session['role']
    query("DELETE FROM invoices WHERE id=%s", (str(invoice_id),), user_id=uid, role=role)
    flash('Invoice deleted.', 'success')
    return redirect(url_for('billing.list_invoices'))
