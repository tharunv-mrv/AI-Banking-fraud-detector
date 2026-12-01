from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from services.auth_service import authenticate_admin, login_admin, logout_admin, login_required, get_current_admin
from models import db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'admin_id' in session:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash("Please enter both username and password.", "danger")
            return render_template('auth/login.html')

        admin, err = authenticate_admin(username, password)
        if err:
            flash(err, "danger")
            return render_template('auth/login.html', username=username)

        login_admin(admin)
        flash(f"Welcome back, {admin.full_name}!", "success")
        next_page = request.args.get('next')
        return redirect(next_page or url_for('dashboard.index'))

    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    logout_admin()
    flash("You have been signed out successfully.", "info")
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    admin = get_current_admin()
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if full_name:
            admin.full_name = full_name

        if new_password:
            if len(new_password) < 6:
                flash("New password must be at least 6 characters long.", "danger")
                return render_template('auth/profile.html', admin=admin)
            if new_password != confirm_password:
                flash("Passwords do not match.", "danger")
                return render_template('auth/profile.html', admin=admin)
            admin.set_password(new_password)
            flash("Password updated successfully.", "success")

        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for('auth.profile'))

    return render_template('auth/profile.html', admin=admin)
