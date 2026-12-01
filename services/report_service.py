import csv
import io
from datetime import datetime
from decimal import Decimal
from sqlalchemy import func, case
from models import db, Transaction, Account, Customer, Alert, FraudAnalysis

def generate_transactions_csv(start_date=None, end_date=None, is_flagged=None):
    """
    Generates a secure, sanitized CSV string of transactions for export.
    Excludes sensitive customer identification while maintaining full auditability.
    """
    query = Transaction.query.join(Account).join(Customer).order_by(Transaction.transaction_time.desc())

    if start_date:
        query = query.filter(Transaction.transaction_time >= start_date)
    if end_date:
        query = query.filter(Transaction.transaction_time <= end_date)
    if is_flagged is not None:
        query = query.filter(Transaction.is_flagged == is_flagged)

    records = query.all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Transaction_Ref',
        'Account_Number',
        'Customer_Initials',
        'Amount_INR',
        'Transaction_Type',
        'Merchant_Category',
        'Channel',
        'Timestamp_UTC',
        'Location',
        'Status',
        'Is_Flagged',
        'Model_Risk_Score',
        'Analysis_Prediction'
    ])

    for txn in records:
        analysis = txn.latest_analysis
        risk_score = f"{float(analysis.risk_score):.4f}" if analysis else "N/A"
        pred = analysis.prediction if analysis else "UNPROCESSED"
        
        # Privacy-preserving customer initials instead of full PII
        cust = txn.account.customer if txn.account else None
        initials = f"{cust.first_name[0]}.{cust.last_name[0]}." if cust else "N/A"

        writer.writerow([
            txn.transaction_ref,
            txn.account.account_number if txn.account else "N/A",
            initials,
            f"{float(txn.amount):.2f}",
            txn.transaction_type,
            txn.merchant_category,
            txn.channel,
            txn.transaction_time.strftime('%Y-%m-%d %H:%M:%S'),
            txn.location,
            txn.status,
            'YES' if txn.is_flagged else 'NO',
            risk_score,
            pred
        ])

    return output.getvalue()

def generate_alerts_csv(start_date=None, end_date=None, status=None):
    """
    Generates a sanitized CSV string of fraud alerts for compliance reporting.
    """
    query = Alert.query.join(Transaction).join(Account).join(Customer).order_by(Alert.created_at.desc())

    if start_date:
        query = query.filter(Alert.created_at >= start_date)
    if end_date:
        query = query.filter(Alert.created_at <= end_date)
    if status:
        query = query.filter(Alert.status == status)

    records = query.all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Alert_ID',
        'Transaction_Ref',
        'Account_Number',
        'Amount_INR',
        'Priority',
        'Status',
        'Rule_Triggered',
        'Risk_Score',
        'Created_At_UTC',
        'Reviewed_By',
        'Reviewed_At_UTC',
        'Review_Notes'
    ])

    for a in records:
        txn = a.transaction
        fa = a.fraud_analysis
        score = f"{float(fa.risk_score):.4f}" if fa else "N/A"
        reviewer = a.reviewer.username if a.reviewer else "Pending"
        rev_time = a.reviewed_at.strftime('%Y-%m-%d %H:%M:%S') if a.reviewed_at else "Pending"

        writer.writerow([
            a.alert_id,
            txn.transaction_ref if txn else "N/A",
            txn.account.account_number if (txn and txn.account) else "N/A",
            f"{float(txn.amount):.2f}" if txn else "0.00",
            a.priority,
            a.status,
            a.rule_triggered,
            score,
            a.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            reviewer,
            rev_time,
            a.review_notes or ""
        ])

    return output.getvalue()

def get_summary_report(start_date=None, end_date=None):
    """
    Computes statistical overview report for risk committees.
    """
    txn_q = db.session.query(
        func.count(Transaction.transaction_id).label('total_txns'),
        func.sum(case((Transaction.is_flagged == True, 1), else_=0)).label('flagged_txns'),
        func.sum(Transaction.amount).label('total_amount'),
        func.avg(Transaction.amount).label('avg_amount'),
        func.max(Transaction.amount).label('max_amount')
    )
    if start_date:
        txn_q = txn_q.filter(Transaction.transaction_time >= start_date)
    if end_date:
        txn_q = txn_q.filter(Transaction.transaction_time <= end_date)

    row = txn_q.one()

    alerts_count = db.session.query(func.count(Alert.alert_id)).filter(
        Alert.created_at >= start_date if start_date else True,
        Alert.created_at <= end_date if end_date else True
    ).scalar() or 0

    confirmed_fraud = db.session.query(func.count(Alert.alert_id)).filter(
        Alert.status == 'CONFIRMED_FRAUD',
        Alert.created_at >= start_date if start_date else True,
        Alert.created_at <= end_date if end_date else True
    ).scalar() or 0

    return {
        'total_transactions': row.total_txns or 0,
        'flagged_transactions': row.flagged_txns or 0,
        'total_volume': float(row.total_amount or 0.0),
        'avg_amount': float(row.avg_amount or 0.0),
        'max_amount': float(row.max_amount or 0.0),
        'alerts_generated': alerts_count,
        'confirmed_fraud': confirmed_fraud
    }
