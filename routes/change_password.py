from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import query
from utils import login_required

change_password_bp = Blueprint('change_password', __name__)

@change_password_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    uid = session['user_id']
    if request.method == 'POST':
        current = request.form['current_password']
        new_pw = request.form['new_password']
        confirm = request.form['confirm_password']
        if new_pw != confirm:
            flash('New passwords do not match.', 'danger')
            return redirect(url_for('change_password.change_password'))
        if len(new_pw) < 8:
            flash('Password must be at least 8 characters.', 'danger')
            return redirect(url_for('change_password.change_password'))
        user = query('SELECT id FROM users WHERE id=%s AND password_hash=crypt(%s, password_hash)', (uid, current), fetchone=True)
        if not user:
            flash('Current password is incorrect.', 'danger')
            return redirect(url_for('change_password.change_password'))
        query('UPDATE users SET password_hash=crypt(%s, gen_salt(%s)) WHERE id=%s', (new_pw, 'bf', uid))
        flash('Password changed successfully.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('change_password.html')
