from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from services.auth_service import login_required
from services.alert_service import get_alerts, get_alert_by_id, review_alert

alert_bp = Blueprint('alerts', __name__)

@alert_bp.route('')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '').strip() or None
    priority = request.args.get('priority', '').strip() or None
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')

    start_date = None
    end_date = None
    if start_date_str:
        try: start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        except ValueError: pass
    if end_date_str:
        try: end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        except ValueError: pass

    pagination = get_alerts(
        status=status,
        priority=priority,
        start_date=start_date,
        end_date=end_date,
        page=page,
        per_page=15
    )

    return render_template(
        'alerts/index.html',
        pagination=pagination,
        status=status,
        priority=priority,
        start_date=start_date_str,
        end_date=end_date_str
    )

@alert_bp.route('/<int:alert_id>')
@login_required
def detail(alert_id):
    alert = get_alert_by_id(alert_id)
    if not alert:
        flash("Alert not found.", "warning")
        return redirect(url_for('alerts.index'))
    return render_template('alerts/detail.html', alert=alert)

@alert_bp.route('/<int:alert_id>/review', methods=['POST'])
@login_required
def review(alert_id):
    new_status = request.form.get('status')
    notes = request.form.get('notes')
    admin_id = session.get('admin_id')

    alert, err = review_alert(alert_id, new_status, notes, admin_id)
    if err:
        flash(err, "danger")
        return redirect(url_for('alerts.detail', alert_id=alert_id))

    flash(f"Alert #{alert_id} successfully marked as '{new_status}'. Audit entry recorded.", "success")
    return redirect(url_for('alerts.detail', alert_id=alert_id))
