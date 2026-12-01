from flask import Blueprint, render_template, request
from services.auth_service import login_required
from services.dashboard_service import get_dashboard_metrics

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@dashboard_bp.route('/dashboard')
@login_required
def index():
    range_key = request.args.get('range', '30days')
    if range_key not in ['today', '7days', '30days', 'year', 'all']:
        range_key = '30days'

    metrics = get_dashboard_metrics(range_key)
    return render_template('dashboard/index.html', metrics=metrics, range_key=range_key)
