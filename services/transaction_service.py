import csv
import io
import uuid
import random
from datetime import datetime
from decimal import Decimal, InvalidOperation
from models import db, Transaction, Account, Customer
from services.fraud_service import evaluate_transaction_fraud
from services.audit_service import log_audit

def generate_unique_transaction_ref():
    return f"TXN-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{random.randint(1000, 9999)}"

def create_single_transaction(data, auto_analyze=True, admin_id=None):
    """
    Creates a single banking transaction with atomic balance update and optional fraud evaluation.
    """
    account_id = data.get('account_id')
    account = None
    if account_id:
        account = Account.query.get(account_id)
    elif data.get('account_number'):
        account = Account.query.filter_by(account_number=data['account_number'].strip()).first()

    if not account:
        return None, "Target bank account not found."

    if account.status != 'ACTIVE':
        return None, f"Cannot process transaction on account with status '{account.status}'."

    try:
        amount = Decimal(str(data['amount']))
        if amount <= 0:
            return None, "Transaction amount must be strictly greater than $0.00."
    except (InvalidOperation, ValueError, TypeError):
        return None, "Invalid numerical format for transaction amount."

    # Generate or validate reference
    txn_ref = data.get('transaction_ref') or generate_unique_transaction_ref()
    if Transaction.query.filter_by(transaction_ref=txn_ref).first():
        return None, f"Duplicate transaction reference '{txn_ref}' rejected."

    # Parse time
    raw_time = data.get('transaction_time')
    if isinstance(raw_time, datetime):
        txn_time = raw_time
    elif raw_time:
        try:
            txn_time = datetime.strptime(str(raw_time).strip(), '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                txn_time = datetime.fromisoformat(str(raw_time).strip())
            except ValueError:
                txn_time = datetime.utcnow()
    else:
        txn_time = datetime.utcnow()

    txn_type = data.get('transaction_type', 'PURCHASE')
    channel = data.get('channel', 'ONLINE')
    category = data.get('merchant_category', 'Retail')
    location = data.get('location', 'Online')

    # Atomic balance calculation
    if txn_type in ['PURCHASE', 'TRANSFER', 'WITHDRAWAL', 'ONLINE_PAYMENT']:
        account.balance -= amount
    elif txn_type == 'DEPOSIT':
        account.balance += amount

    transaction = Transaction(
        transaction_ref=txn_ref,
        account_id=account.account_id,
        amount=amount,
        transaction_type=txn_type,
        merchant_category=category,
        channel=channel,
        currency=account.currency,
        transaction_time=txn_time,
        location=location,
        status='COMPLETED',
        is_flagged=False
    )
    db.session.add(transaction)
    db.session.commit()

    analysis = None
    alert = None
    if auto_analyze:
        analysis, alert = evaluate_transaction_fraud(transaction)

    log_audit("CREATE_TRANSACTION", "Transaction", transaction.transaction_id, {
        "ref": transaction.transaction_ref,
        "amount": float(transaction.amount),
        "account": account.account_number,
        "flagged": transaction.is_flagged
    }, admin_id=admin_id)

    return transaction, None

def get_transactions(
    search=None,
    account_id=None,
    channel=None,
    transaction_type=None,
    merchant_category=None,
    status=None,
    is_flagged=None,
    start_date=None,
    end_date=None,
    min_amount=None,
    max_amount=None,
    page=1,
    per_page=15
):
    query = Transaction.query.join(Account).join(Customer).order_by(Transaction.transaction_time.desc())

    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            (Transaction.transaction_ref.ilike(s)) |
            (Account.account_number.ilike(s)) |
            (Customer.first_name.ilike(s)) |
            (Customer.last_name.ilike(s)) |
            (Transaction.merchant_category.ilike(s))
        )

    if account_id:
        query = query.filter(Transaction.account_id == account_id)

    if channel:
        query = query.filter(Transaction.channel == channel)

    if transaction_type:
        query = query.filter(Transaction.transaction_type == transaction_type)

    if merchant_category:
        query = query.filter(Transaction.merchant_category == merchant_category)

    if status:
        query = query.filter(Transaction.status == status)

    if is_flagged is not None:
        query = query.filter(Transaction.is_flagged == is_flagged)

    if start_date:
        query = query.filter(Transaction.transaction_time >= start_date)

    if end_date:
        query = query.filter(Transaction.transaction_time <= end_date)

    if min_amount is not None:
        query = query.filter(Transaction.amount >= Decimal(str(min_amount)))

    if max_amount is not None:
        query = query.filter(Transaction.amount <= Decimal(str(max_amount)))

    return query.paginate(page=page, per_page=per_page, error_out=False)

def get_transaction_by_id(transaction_id):
    return Transaction.query.get(transaction_id)

def get_transaction_by_ref(transaction_ref):
    return Transaction.query.filter_by(transaction_ref=transaction_ref).first()

def process_csv_upload(file_storage, admin_id=None):
    """
    Parses and validates CSV transaction records, checks duplicates against database
    and batch, writes valid transactions, and runs ML fraud analysis.
    """
    summary = {
        'total_rows': 0,
        'imported_count': 0,
        'rejected_count': 0,
        'duplicate_count': 0,
        'flagged_count': 0,
        'errors': []
    }

    try:
        stream = io.StringIO(file_storage.stream.read().decode('utf-8', errors='replace'), newline=None)
        reader = csv.DictReader(stream)
    except Exception as e:
        summary['errors'].append(f"Failed to read CSV stream: {str(e)}")
        return summary

    if not reader.fieldnames:
        summary['errors'].append("CSV file is empty or missing headers.")
        return summary

    # Normalize headers
    normalized_fields = [f.strip().lower() for f in reader.fieldnames]
    required_fields = {'account_number', 'amount'}
    if not required_fields.issubset(set(normalized_fields)):
        summary['errors'].append(f"CSV header missing required columns: {required_fields - set(normalized_fields)}")
        return summary

    row_index = 1
    seen_refs_in_batch = set()
    accounts_cache = {}

    for raw_row in reader:
        row_index += 1
        summary['total_rows'] += 1
        row = {k.strip().lower(): (v.strip() if v else '') for k, v in raw_row.items() if k}

        acc_num = row.get('account_number')
        if not acc_num:
            summary['rejected_count'] += 1
            summary['errors'].append(f"Row {row_index}: Missing account_number.")
            continue

        # Cache account lookup for batch speed
        if acc_num not in accounts_cache:
            acc = Account.query.filter_by(account_number=acc_num).first()
            accounts_cache[acc_num] = acc
        else:
            acc = accounts_cache[acc_num]

        if not acc:
            summary['rejected_count'] += 1
            summary['errors'].append(f"Row {row_index}: Account '{acc_num}' does not exist.")
            continue

        if acc.status != 'ACTIVE':
            summary['rejected_count'] += 1
            summary['errors'].append(f"Row {row_index}: Account '{acc_num}' is not ACTIVE (status: {acc.status}).")
            continue

        # Validate amount
        try:
            amount = Decimal(row.get('amount', '0'))
            if amount <= 0:
                summary['rejected_count'] += 1
                summary['errors'].append(f"Row {row_index}: Amount must be positive (${amount}).")
                continue
        except (InvalidOperation, ValueError):
            summary['rejected_count'] += 1
            summary['errors'].append(f"Row {row_index}: Invalid amount format '{row.get('amount')}'.")
            continue

        # Reference & duplicate check
        ref = row.get('transaction_ref') or f"CSV-{uuid.uuid4().hex[:12].upper()}"
        if ref in seen_refs_in_batch:
            summary['duplicate_count'] += 1
            summary['errors'].append(f"Row {row_index}: Duplicate transaction reference '{ref}' in current batch.")
            continue

        if Transaction.query.filter_by(transaction_ref=ref).first():
            summary['duplicate_count'] += 1
            summary['errors'].append(f"Row {row_index}: Duplicate reference '{ref}' already exists in database.")
            continue

        seen_refs_in_batch.add(ref)

        # Parse timestamp
        time_str = row.get('transaction_time')
        txn_time = datetime.utcnow()
        if time_str:
            for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d'):
                try:
                    txn_time = datetime.strptime(time_str, fmt)
                    break
                except ValueError:
                    pass

        txn_type = row.get('transaction_type', 'PURCHASE').upper()
        if txn_type not in ['PURCHASE', 'TRANSFER', 'WITHDRAWAL', 'DEPOSIT', 'ONLINE_PAYMENT']:
            txn_type = 'PURCHASE'

        channel = row.get('channel', 'ONLINE').upper()
        if channel not in ['ONLINE', 'ATM', 'POS', 'MOBILE_APP']:
            channel = 'ONLINE'

        category = row.get('merchant_category', 'General')
        location = row.get('location', 'Online')

        # Balance calculation
        if txn_type in ['PURCHASE', 'TRANSFER', 'WITHDRAWAL', 'ONLINE_PAYMENT']:
            acc.balance -= amount
        elif txn_type == 'DEPOSIT':
            acc.balance += amount

        txn = Transaction(
            transaction_ref=ref,
            account_id=acc.account_id,
            amount=amount,
            transaction_type=txn_type,
            merchant_category=category,
            channel=channel,
            currency=acc.currency,
            transaction_time=txn_time,
            location=location,
            status='COMPLETED',
            is_flagged=False
        )
        db.session.add(txn)
        db.session.flush()

        # ML fraud analysis
        analysis, alert = evaluate_transaction_fraud(txn)
        if txn.is_flagged:
            summary['flagged_count'] += 1

        summary['imported_count'] += 1

    db.session.commit()

    log_audit("CSV_BATCH_IMPORT", "Transaction", None, {
        "total_rows": summary['total_rows'],
        "imported": summary['imported_count'],
        "rejected": summary['rejected_count'],
        "duplicates": summary['duplicate_count'],
        "flagged": summary['flagged_count']
    }, admin_id=admin_id)

    return summary
