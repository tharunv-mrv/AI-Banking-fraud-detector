import json
from datetime import datetime
from config import Config
from models import db, Transaction, FraudAnalysis, Alert
from ml.predictor import FraudPredictor
from services.audit_service import log_audit

def evaluate_transaction_fraud(transaction, threshold=None):
    """
    Evaluates a transaction using the ML FraudPredictor.
    Saves a Fraud_Analysis record.
    If risk score exceeds threshold, creates an Alert and flags transaction.
    Guarantees no duplicate OPEN alerts for the same transaction.
    """
    thresh = threshold if threshold is not None else Config.FRAUD_THRESHOLD

    txn_dict = {
        'transaction_id': transaction.transaction_id,
        'transaction_ref': transaction.transaction_ref,
        'amount': float(transaction.amount),
        'transaction_type': transaction.transaction_type,
        'merchant_category': transaction.merchant_category,
        'channel': transaction.channel,
        'transaction_time': transaction.transaction_time
    }

    predictor = FraudPredictor.get_instance()
    result = predictor.predict(txn_dict, threshold=thresh)

    risk_score = result['risk_score']
    prediction = result['prediction']
    factors = result['factors']
    model_version = result['model_version']

    # 1. Create FraudAnalysis record
    analysis = FraudAnalysis(
        transaction_id=transaction.transaction_id,
        model_version=model_version,
        risk_score=risk_score,
        prediction=prediction,
        analysis_time=datetime.utcnow(),
        analysis_status='COMPLETED'
    )
    analysis.set_factors(factors)
    db.session.add(analysis)
    db.session.flush()

    alert = None
    if prediction == 'REVIEW_REQUIRED':
        transaction.is_flagged = True

        # Determine priority
        if risk_score >= 0.85:
            priority = 'CRITICAL'
        elif risk_score >= 0.75:
            priority = 'HIGH'
        elif risk_score >= 0.65:
            priority = 'MEDIUM'
        else:
            priority = 'LOW'

        # Check for existing open or under-review alert for this transaction to avoid duplicates
        existing_alert = Alert.query.filter(
            Alert.transaction_id == transaction.transaction_id,
            Alert.status.in_(['OPEN', 'UNDER_REVIEW'])
        ).first()

        if not existing_alert:
            rule_name = f"ML Ensemble Risk Score ({risk_score*100:.1f}%) >= Threshold ({thresh*100:.1f}%)"
            alert = Alert(
                transaction_id=transaction.transaction_id,
                analysis_id=analysis.analysis_id,
                priority=priority,
                status='OPEN',
                rule_triggered=rule_name
            )
            db.session.add(alert)
        else:
            alert = existing_alert

    db.session.commit()
    return analysis, alert
