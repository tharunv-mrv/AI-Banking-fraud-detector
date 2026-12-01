from datetime import datetime
from decimal import Decimal
from models import db

class Transaction(db.Model):
    __tablename__ = 'transactions'

    transaction_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transaction_ref = db.Column(db.String(50), unique=True, nullable=False, index=True)
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.account_id', onupdate='CASCADE', ondelete='RESTRICT'), nullable=False, index=True)
    amount = db.Column(db.Numeric(15, 2), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # PURCHASE, TRANSFER, WITHDRAWAL, DEPOSIT, ONLINE_PAYMENT
    merchant_category = db.Column(db.String(50), nullable=False, index=True)
    channel = db.Column(db.String(20), nullable=False, index=True)  # ONLINE, ATM, POS, MOBILE_APP
    currency = db.Column(db.String(3), nullable=False, default='INR')
    transaction_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    location = db.Column(db.String(100), nullable=False, default='Online')
    status = db.Column(db.String(20), nullable=False, default='COMPLETED')  # COMPLETED, PENDING, FLAGGED, REVERSED
    is_flagged = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    account = db.relationship('Account', back_populates='transactions')
    fraud_analyses = db.relationship('FraudAnalysis', back_populates='transaction', cascade='all, delete-orphan', lazy='dynamic')
    alerts = db.relationship('Alert', back_populates='transaction', cascade='all, delete-orphan', lazy='dynamic')

    @property
    def latest_analysis(self):
        return self.fraud_analyses.order_by(db.desc('analysis_time')).first()

    @property
    def latest_alert(self):
        return self.alerts.order_by(db.desc('created_at')).first()

    def to_dict(self):
        analysis = self.latest_analysis
        alert = self.latest_alert
        return {
            'transaction_id': self.transaction_id,
            'transaction_ref': self.transaction_ref,
            'account_id': self.account_id,
            'account_number': self.account.account_number if self.account else None,
            'customer_name': self.account.customer.full_name if (self.account and self.account.customer) else 'N/A',
            'amount': float(self.amount),
            'transaction_type': self.transaction_type,
            'merchant_category': self.merchant_category,
            'channel': self.channel,
            'currency': self.currency,
            'transaction_time': self.transaction_time.strftime('%Y-%m-%d %H:%M:%S') if self.transaction_time else None,
            'location': self.location,
            'status': self.status,
            'is_flagged': self.is_flagged,
            'risk_score': float(analysis.risk_score) if analysis else None,
            'prediction': analysis.prediction if analysis else 'UNPROCESSED',
            'alert_status': alert.status if alert else None,
            'alert_id': alert.alert_id if alert else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }

    def __repr__(self):
        return f"<Transaction {self.transaction_ref} - ${self.amount} ({self.channel})>"
