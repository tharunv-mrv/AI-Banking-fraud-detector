from functools import wraps
from datetime import datetime
from flask import session, redirect, url_for, flash, abort
from models import db, Admin
from services.audit_service import log_audit

def authenticate_admin(username_or_email, password):
    admin = Admin.query.filter(
        (Admin.username == username_or_email) | (Admin.email == username_or_email)
    ).first()

    if not admin:
        return None, "Invalid username or password"

    if not admin.is_active:
        return None, "Account is deactivated. Contact system administrator."

    if not admin.check_password(password):
        return None, "Invalid username or password"

    admin.last_login = datetime.utcnow()
    db.session.commit()
    
    log_audit("ADMIN_LOGIN", "Admin", admin.admin_id, {"username": admin.username}, admin_id=admin.admin_id)
    return admin, None

def login_admin(admin):
    session['admin_id'] = admin.admin_id
    session['username'] = admin.username
    session['full_name'] = admin.full_name
    session['role'] = admin.role

def logout_admin():
    admin_id = session.get('admin_id')
    if admin_id:
        log_audit("ADMIN_LOGOUT", "Admin", admin_id, {}, admin_id=admin_id)
    session.clear()

def get_current_admin():
    admin_id = session.get('admin_id')
    if not admin_id:
        return None
    return Admin.query.get(admin_id)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash("Please sign in to access this secure portal.", "warning")
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'admin_id' not in session:
                return redirect(url_for('auth.login'))
            current_role = session.get('role', 'admin')
            if current_role not in roles and 'superadmin' not in roles:
                flash("Access denied: insufficient administrative permissions.", "danger")
                return redirect(url_for('dashboard.index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator
