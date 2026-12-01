from flask import Blueprint, render_template, request, flash, current_app
from config import Config
from services.auth_service import login_required, role_required
from services.audit_service import get_audit_logs, log_audit

settings_bp = Blueprint('settings', __name__)

@settings_bp.route('', methods=['GET', 'POST'])
@login_required
def index():
    page = request.args.get('page', 1, type=int)

    if request.method == 'POST':
        new_thresh = request.form.get('fraud_threshold', type=float)
        if new_thresh is not None and 0.1 <= new_thresh <= 0.99:
            Config.FRAUD_THRESHOLD = new_thresh
            current_app.config['FRAUD_THRESHOLD'] = new_thresh
            log_audit("UPDATE_SYSTEM_THRESHOLD", "Configuration", None, {"new_threshold": new_thresh})
            flash(f"Fraud detection review threshold updated to {new_thresh:.2f}.", "success")
        else:
            flash("Threshold must be a float between 0.10 and 0.99.", "danger")

    audit_pagination = get_audit_logs(page=page, per_page=15)
    return render_template(
        'settings/index.html',
        threshold=Config.FRAUD_THRESHOLD,
        audit_pagination=audit_pagination
    )
