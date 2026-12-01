import random
from datetime import datetime, date
from decimal import Decimal
from models import db, Account, Customer
from services.audit_service import log_audit

def generate_unique_account_number():
    while True:
        num = f"ACC-{random.randint(10000000, 99999999)}"
        if not Account.query.filter_by(account_number=num).first():
            return num

def get_accounts(search=None, status=None, account_type=None, customer_id=None, page=1, per_page=15):
    query = Account.query.join(Customer).order_by(Account.created_at.desc())

    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            (Account.account_number.ilike(s)) |
            (Customer.first_name.ilike(s)) |
            (Customer.last_name.ilike(s)) |
            (Customer.email.ilike(s))
        )

    if status:
        query = query.filter(Account.status == status)

    if account_type:
        query = query.filter(Account.account_type == account_type)

    if customer_id:
        query = query.filter(Account.customer_id == customer_id)

    return query.paginate(page=page, per_page=per_page, error_out=False)

def get_account_by_id(account_id):
    return Account.query.get(account_id)

def get_account_by_number(account_number):
    return Account.query.filter_by(account_number=account_number).first()

def create_account(data, admin_id=None):
    customer = Customer.query.get(data['customer_id'])
    if not customer:
        return None, "Selected customer does not exist."

    acc_num = data.get('account_number') or generate_unique_account_number()
    if Account.query.filter_by(account_number=acc_num).first():
        return None, f"Account number {acc_num} already exists."

    balance = Decimal(str(data.get('balance', 0.00)))
    account = Account(
        account_number=acc_num,
        customer_id=customer.customer_id,
        account_type=data.get('account_type', 'CHECKING'),
        balance=balance,
        currency=data.get('currency', 'INR'),
        status=data.get('status', 'ACTIVE'),
        opened_date=date.today()
    )
    db.session.add(account)
    db.session.commit()

    log_audit("CREATE_ACCOUNT", "Account", account.account_id, {
        "account_number": account.account_number,
        "customer_id": customer.customer_id,
        "account_type": account.account_type,
        "balance": float(account.balance)
    }, admin_id=admin_id)

    return account, None

def update_account_status(account_id, new_status, admin_id=None):
    account = Account.query.get(account_id)
    if not account:
        return None, "Account not found."

    valid_statuses = ['ACTIVE', 'DORMANT', 'SUSPENDED', 'CLOSED']
    if new_status not in valid_statuses:
        return None, f"Invalid status '{new_status}'. Allowed: {', '.join(valid_statuses)}"

    old_status = account.status
    account.status = new_status
    db.session.commit()

    log_audit("UPDATE_ACCOUNT_STATUS", "Account", account.account_id, {
        "account_number": account.account_number,
        "old_status": old_status,
        "new_status": new_status
    }, admin_id=admin_id)

    return account, None
