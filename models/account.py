from datetime import datetime, date
from decimal import Decimal
from models import db

class Account(db.Model):
    __tablename__ = 'accounts'

    account_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    account_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.customer_id', onupdate='CASCADE', ondelete='RESTRICT'), nullable=False, index=True)
    account_type = db.Column(db.String(20), nullable=False)  # CHECKING, SAVINGS, CREDIT_CARD
    balance = db.Column(db.Numeric(15, 2), nullable=False, default=Decimal('0.00'))
    currency = db.Column(db.String(3), nullable=False, default='INR')
    status = db.Column(db.String(20), nullable=False, default='ACTIVE', index=True)  # ACTIVE, DORMANT, SUSPENDED, CLOSED
    opened_date = db.Column(db.Date, nullable=False, default=date.today)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    customer = db.relationship('Customer', back_populates='accounts')
    transactions = db.relationship('Transaction', back_populates='account', cascade='all, delete-orphan', lazy='dynamic')

    def to_dict(self):
        return {
            'account_id': self.account_id,
            'account_number': self.account_number,
            'customer_id': self.customer_id,
            'customer_name': self.customer.full_name if self.customer else 'Unknown',
            'account_type': self.account_type,
            'balance': float(self.balance),
            'currency': self.currency,
            'status': self.status,
            'opened_date': self.opened_date.isoformat() if self.opened_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<Account {self.account_number} ({self.account_type}) - ${self.balance}>"
