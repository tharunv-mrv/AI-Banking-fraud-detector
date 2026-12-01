from datetime import datetime, timedelta
from sqlalchemy import func, case, desc
from models import db, Transaction, Account, Customer, FraudAnalysis, Alert

def get_date_bounds(range_key):
    now = datetime.utcnow()
    if range_key == 'today':
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif range_key == '7days':
        start = now - timedelta(days=7)
    elif range_key == '30days':
        start = now - timedelta(days=30)
    elif range_key == 'year':
        start = now - timedelta(days=365)
    else:  # 'all'
        start = None
    return start, now

def get_dashboard_metrics(range_key='30days'):
    start_date, end_date = get_date_bounds(range_key)

    # Base query for transactions
    txn_q = db.session.query(
        func.count(Transaction.transaction_id).label('total_count'),
        func.sum(case((Transaction.is_flagged == True, 1), else_=0)).label('flagged_count'),
        func.sum(Transaction.amount).label('total_volume')
    )
    if start_date:
        txn_q = txn_q.filter(Transaction.transaction_time >= start_date)

    txn_stats = txn_q.one()
    total_txns = txn_stats.total_count or 0
    flagged_txns = txn_stats.flagged_count or 0
    total_volume = float(txn_stats.total_volume or 0.0)
    normal_txns = total_txns - flagged_txns
    fraud_rate = round((flagged_txns / total_txns * 100), 2) if total_txns > 0 else 0.0

    # Alerts metrics
    alert_q = db.session.query(
        func.sum(case((Alert.status.in_(['OPEN', 'UNDER_REVIEW']), 1), else_=0)).label('open_alerts'),
        func.sum(case((Alert.status.in_(['CONFIRMED_FRAUD', 'FALSE_POSITIVE']), 1), else_=0)).label('reviewed_alerts')
    )
    if start_date:
        alert_q = alert_q.filter(Alert.created_at >= start_date)

    alert_stats = alert_q.one()
    open_alerts = alert_stats.open_alerts or 0
    reviewed_alerts = alert_stats.reviewed_alerts or 0

    # 1. Daily Trend Data (Last 14 days or filtered period)
    # Group by date(transaction_time)
    trend_start = start_date if start_date else (datetime.utcnow() - timedelta(days=30))
    daily_q = db.session.query(
        func.date(Transaction.transaction_time).label('day'),
        func.count(Transaction.transaction_id).label('day_total'),
        func.sum(case((Transaction.is_flagged == True, 1), else_=0)).label('day_flagged')
    ).filter(Transaction.transaction_time >= trend_start)\
     .group_by(func.date(Transaction.transaction_time))\
     .order_by(func.date(Transaction.transaction_time).asc()).all()

    trend_labels = [str(r.day) for r in daily_q]
    trend_totals = [int(r.day_total) for r in daily_q]
    trend_flagged = [int(r.day_flagged or 0) for r in daily_q]

    # 2. Channel Breakdown
    channel_q = db.session.query(
        Transaction.channel,
        func.count(Transaction.transaction_id).label('cnt'),
        func.sum(case((Transaction.is_flagged == True, 1), else_=0)).label('flagged_cnt')
    )
    if start_date:
        channel_q = channel_q.filter(Transaction.transaction_time >= start_date)
    channel_data = channel_q.group_by(Transaction.channel).all()

    channel_labels = [r[0] for r in channel_data]
    channel_counts = [int(r[1]) for r in channel_data]
    channel_flagged = [int(r[2] or 0) for r in channel_data]

    # 3. Category Breakdown
    cat_q = db.session.query(
        Transaction.merchant_category,
        func.count(Transaction.transaction_id).label('cnt'),
        func.sum(case((Transaction.is_flagged == True, 1), else_=0)).label('flagged_cnt')
    )
    if start_date:
        cat_q = cat_q.filter(Transaction.transaction_time >= start_date)
    cat_data = cat_q.group_by(Transaction.merchant_category).order_by(desc('cnt')).limit(8).all()

    cat_labels = [r[0] for r in cat_data]
    cat_counts = [int(r[1]) for r in cat_data]
    cat_flagged = [int(r[2] or 0) for r in cat_data]

    # 4. Risk Score Distribution
    fa_q = db.session.query(
        func.sum(case((FraudAnalysis.risk_score < 0.30, 1), else_=0)).label('low'),
        func.sum(case(((FraudAnalysis.risk_score >= 0.30) & (FraudAnalysis.risk_score < 0.65), 1), else_=0)).label('moderate'),
        func.sum(case(((FraudAnalysis.risk_score >= 0.65) & (FraudAnalysis.risk_score < 0.85), 1), else_=0)).label('high'),
        func.sum(case((FraudAnalysis.risk_score >= 0.85, 1), else_=0)).label('critical')
    )
    if start_date:
        fa_q = fa_q.filter(FraudAnalysis.analysis_time >= start_date)
    fa_dist = fa_q.one()
    risk_distribution = {
        'low': int(fa_dist.low or 0),
        'moderate': int(fa_dist.moderate or 0),
        'high': int(fa_dist.high or 0),
        'critical': int(fa_dist.critical or 0)
    }

    # 5. Alert Status Breakdown
    alerts_status_q = db.session.query(
        Alert.status,
        func.count(Alert.alert_id).label('cnt')
    )
    if start_date:
        alerts_status_q = alerts_status_q.filter(Alert.created_at >= start_date)
    status_data = alerts_status_q.group_by(Alert.status).all()
    alert_status_breakdown = {r[0]: int(r[1]) for r in status_data}

    # 6. Recent Flagged Transactions
    recent_flagged_q = Transaction.query.filter(Transaction.is_flagged == True)\
        .order_by(Transaction.transaction_time.desc()).limit(7).all()

    # 7. Latest Security Alerts (for Security Alerts Panel)
    latest_alerts_q = Alert.query.order_by(Alert.created_at.desc()).limit(5).all()

    # 8. Model Summary
    from ml.predictor import FraudPredictor
    model_meta = FraudPredictor.get_instance().metadata or {}

    suspicious_count = risk_distribution['moderate']
    high_risk_count = risk_distribution['high'] + risk_distribution['critical']

    return {
        'total_transactions': total_txns,
        'normal_transactions': normal_txns,
        'legitimate_transactions': normal_txns,
        'flagged_transactions': flagged_txns,
        'suspicious_transactions': suspicious_count,
        'high_risk_transactions': high_risk_count,
        'total_volume': total_volume,
        'fraud_rate': fraud_rate,
        'fraud_detection_rate': fraud_rate,
        'open_alerts': open_alerts,
        'reviewed_alerts': reviewed_alerts,
        'trend_chart': {
            'labels': trend_labels,
            'totals': trend_totals,
            'flagged': trend_flagged
        },
        'channel_chart': {
            'labels': channel_labels,
            'counts': channel_counts,
            'flagged': channel_flagged
        },
        'category_chart': {
            'labels': cat_labels,
            'counts': cat_counts,
            'flagged': cat_flagged
        },
        'risk_distribution': risk_distribution,
        'alert_status_breakdown': alert_status_breakdown,
        'recent_flagged': [t.to_dict() for t in recent_flagged_q],
        'latest_alerts': [a.to_dict() for a in latest_alerts_q],
        'model_summary': model_meta,
        'range_key': range_key
    }
