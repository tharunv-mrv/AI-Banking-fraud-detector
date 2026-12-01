import json
from datetime import datetime
from decimal import Decimal
from models import db

class FraudAnalysis(db.Model):
    __tablename__ = 'fraud_analysis'

    analysis_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.transaction_id', onupdate='CASCADE', ondelete='CASCADE'), nullable=False, index=True)
    model_version = db.Column(db.String(50), nullable=False)
    risk_score = db.Column(db.Numeric(5, 4), nullable=False, index=True)
    prediction = db.Column(db.String(20), nullable=False, default='NORMAL', index=True)  # NORMAL, REVIEW_REQUIRED
    factors_json = db.Column(db.Text, nullable=True)  # JSON formatted key contributing factors
    analysis_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    analysis_status = db.Column(db.String(20), nullable=False, default='COMPLETED')  # COMPLETED, FAILED

    # Relationships
    transaction = db.relationship('Transaction', back_populates='fraud_analyses')
    alerts = db.relationship('Alert', back_populates='fraud_analysis', lazy='dynamic')

    @property
    def factors(self):
        if not self.factors_json:
            return []
        try:
            return json.loads(self.factors_json)
        except Exception:
            return []

    def set_factors(self, factor_list):
        self.factors_json = json.dumps(factor_list)

    def to_dict(self):
        return {
            'analysis_id': self.analysis_id,
            'transaction_id': self.transaction_id,
            'model_version': self.model_version,
            'risk_score': float(self.risk_score),
            'prediction': self.prediction,
            'factors': self.factors,
            'analysis_time': self.analysis_time.strftime('%Y-%m-%d %H:%M:%S') if self.analysis_time else None,
            'analysis_status': self.analysis_status
        }

    def __repr__(self):
        return f"<FraudAnalysis Txn:{self.transaction_id} Score:{self.risk_score} ({self.prediction})>"
