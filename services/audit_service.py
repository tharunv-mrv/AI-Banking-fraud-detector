import json
from datetime import datetime
from flask import request
from models import db, AuditLog

def log_audit(action, entity_type, entity_id=None, details=None, admin_id=None, ip_address=None):
    """
    Records an administrative action in the Audit_Logs table.
    """
    try:
        ip = ip_address
        if not ip:
            try:
                ip = request.remote_addr
            except Exception:
                ip = '127.0.0.1'

        audit_entry = AuditLog(
            admin_id=admin_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            ip_address=ip
        )
        if details:
            audit_entry.set_details(details)
        
        db.session.add(audit_entry)
        db.session.commit()
        return audit_entry
    except Exception as e:
        print(f"[AuditService] Warning: Failed to record audit log: {e}")
        db.session.rollback()
        return None

def get_audit_logs(page=1, per_page=20, entity_type=None, action=None):
    query = AuditLog.query.order_by(AuditLog.created_at.desc())
    if entity_type:
        query = query.filter_by(entity_type=entity_type)
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))
    return query.paginate(page=page, per_page=per_page, error_out=False)
