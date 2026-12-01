from datetime import datetime
from flask import Blueprint, render_template, request, Response
from services.auth_service import login_required
from services.report_service import get_summary_report, generate_transactions_csv, generate_alerts_csv

report_bp = Blueprint('reports', __name__)

@report_bp.route('')
@login_required
def index():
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

    summary = get_summary_report(start_date, end_date)
    return render_template(
        'reports/index.html',
        summary=summary,
        start_date=start_date_str,
        end_date=end_date_str
    )

@report_bp.route('/export/transactions')
@login_required
def export_transactions():
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    is_flagged_raw = request.args.get('is_flagged')

    start_date = None
    end_date = None
    if start_date_str:
        try: start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        except ValueError: pass
    if end_date_str:
        try: end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        except ValueError: pass

    is_flagged = None
    if is_flagged_raw in ['1', 'true', 'True']:
        is_flagged = True
    elif is_flagged_raw in ['0', 'false', 'False']:
        is_flagged = False

    csv_data = generate_transactions_csv(start_date, end_date, is_flagged)
    filename = f"transactions_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@report_bp.route('/export/alerts')
@login_required
def export_alerts():
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    status = request.args.get('status')

    start_date = None
    end_date = None
    if start_date_str:
        try: start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        except ValueError: pass
    if end_date_str:
        try: end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        except ValueError: pass

    csv_data = generate_alerts_csv(start_date, end_date, status)
    filename = f"alerts_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
