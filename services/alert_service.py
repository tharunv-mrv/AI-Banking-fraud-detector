from datetime import datetime
from models import db, Alert, Transaction, FraudAnalysis, Admin
from services.audit_service import log_audit

def get_alerts(status=None, priority=None, start_date=None, end_date=None, page=1, per_page=15):
    query = Alert.query.join(Transaction).order_by(Alert.created_at.desc())

    if status:
        query = query.filter(Alert.status == status)

    if priority:
        query = query.filter(Alert.priority == priority)

    if start_date:
        query = query.filter(Alert.created_at >= start_date)

    if end_date:
        query = query.filter(Alert.created_at <= end_date)

    return query.paginate(page=page, per_page=per_page, error_out=False)

def get_alert_by_id(alert_id):
    return Alert.query.get(alert_id)

def review_alert(alert_id, new_status, notes, admin_id):
    """
    Submits an official analyst review of a fraud alert.
    Never automatically blocks an account or moves money; requires human analyst verification.
    """
    alert = Alert.query.get(alert_id)
    if not alert:
        return None, "Alert not found."

    valid_statuses = ['OPEN', 'UNDER_REVIEW', 'CONFIRMED_FRAUD', 'FALSE_POSITIVE']
    if new_status not in valid_statuses:
        return None, f"Invalid status '{new_status}'. Allowed: {', '.join(valid_statuses)}"

    if not notes or not notes.strip():
        return None, "Analyst review notes are mandatory for compliance auditing."

    old_status = alert.status
    alert.status = new_status
    alert.review_notes = notes.strip()
    alert.reviewed_at = datetime.utcnow()
    alert.admin_id = admin_id

    # Transaction status adjustment
    if new_status == 'CONFIRMED_FRAUD':
        alert.transaction.status = 'FLAGGED'
    elif new_status == 'FALSE_POSITIVE':
        alert.transaction.status = 'COMPLETED'
        alert.transaction.is_flagged = False

    db.session.commit()

    log_audit("REVIEW_ALERT", "Alert", alert.alert_id, {
        "transaction_ref": alert.transaction.transaction_ref,
        "old_status": old_status,
        "new_status": new_status,
        "notes": alert.review_notes
    }, admin_id=admin_id)

    return alert, None
