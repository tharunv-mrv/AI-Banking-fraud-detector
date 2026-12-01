from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from models.admin import Admin
from models.customer import Customer
from models.account import Account
from models.transaction import Transaction
from models.fraud_analysis import FraudAnalysis
from models.alert import Alert
from models.model_log import ModelTrainingLog
from models.audit_log import AuditLog

__all__ = [
    'db',
    'Admin',
    'Customer',
    'Account',
    'Transaction',
    'FraudAnalysis',
    'Alert',
    'ModelTrainingLog',
    'AuditLog',
]
