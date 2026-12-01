from datetime import datetime
from models import db

class Alert(db.Model):
    __tablename__ = 'alerts'

    alert_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.transaction_id', onupdate='CASCADE', ondelete='CASCADE'), nullable=False, index=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey('fraud_analysis.analysis_id', onupdate='CASCADE', ondelete='SET NULL'), nullable=True)
    priority = db.Column(db.String(20), nullable=False, default='MEDIUM', index=True)  # LOW, MEDIUM, HIGH, CRITICAL
    status = db.Column(db.String(20), nullable=False, default='OPEN', index=True)      # OPEN, UNDER_REVIEW, CONFIRMED_FRAUD, FALSE_POSITIVE
    rule_triggered = db.Column(db.String(100), nullable=False, default='ML Risk Threshold Exceeded')
    admin_id = db.Column(db.Integer, db.ForeignKey('admins.admin_id', onupdate='CASCADE', ondelete='SET NULL'), nullable=True)
    review_notes = db.Column(db.Text, nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    transaction = db.relationship('Transaction', back_populates='alerts')
    fraud_analysis = db.relationship('FraudAnalysis', back_populates='alerts')
    reviewer = db.relationship('Admin', back_populates='reviewed_alerts')

    def to_dict(self):
        txn = self.transaction
        cust = txn.account.customer if (txn and txn.account) else None
        return {
            'alert_id': self.alert_id,
            'transaction_id': self.transaction_id,
            'transaction_ref': txn.transaction_ref if txn else None,
            'account_number': txn.account.account_number if (txn and txn.account) else None,
            'customer_name': cust.full_name if cust else 'Unknown',
            'amount': float(txn.amount) if txn else 0.0,
            'priority': self.priority,
            'status': self.status,
            'rule_triggered': self.rule_triggered,
            'risk_score': float(self.fraud_analysis.risk_score) if self.fraud_analysis else None,
            'admin_id': self.admin_id,
            'reviewer_name': self.reviewer.full_name if self.reviewer else None,
            'review_notes': self.review_notes,
            'reviewed_at': self.reviewed_at.strftime('%Y-%m-%d %H:%M:%S') if self.reviewed_at else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }

    def __repr__(self):
        return f"<Alert #{self.alert_id} Txn:{self.transaction_id} [{self.priority} / {self.status}]>"
