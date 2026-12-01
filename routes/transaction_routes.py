from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from services.auth_service import login_required
from services.transaction_service import (
    get_transactions, get_transaction_by_id, create_single_transaction, process_csv_upload
)
from models import Account

transaction_bp = Blueprint('transactions', __name__)

@transaction_bp.route('')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    channel = request.args.get('channel', '').strip() or None
    transaction_type = request.args.get('transaction_type', '').strip() or None
    merchant_category = request.args.get('merchant_category', '').strip() or None
    status = request.args.get('status', '').strip() or None
    is_flagged_raw = request.args.get('is_flagged')
    
    is_flagged = None
    if is_flagged_raw in ['1', 'true', 'True']:
        is_flagged = True
    elif is_flagged_raw in ['0', 'false', 'False']:
        is_flagged = False

    min_amount = request.args.get('min_amount', type=float)
    max_amount = request.args.get('max_amount', type=float)

    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    start_date = None
    end_date = None
    if start_date_str:
        try: start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        except ValueError: pass
    if end_date_str:
        try: end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        except ValueError: pass

    pagination = get_transactions(
        search=search,
        channel=channel,
        transaction_type=transaction_type,
        merchant_category=merchant_category,
        status=status,
        is_flagged=is_flagged,
        min_amount=min_amount,
        max_amount=max_amount,
        start_date=start_date,
        end_date=end_date,
        page=page,
        per_page=15
    )

    return render_template(
        'transactions/index.html',
        pagination=pagination,
        search=search,
        channel=channel,
        transaction_type=transaction_type,
        merchant_category=merchant_category,
        status=status,
        is_flagged=is_flagged_raw,
        min_amount=min_amount,
        max_amount=max_amount,
        start_date=start_date_str,
        end_date=end_date_str
    )

@transaction_bp.route('/<int:transaction_id>')
@login_required
def detail(transaction_id):
    txn = get_transaction_by_id(transaction_id)
    if not txn:
        flash("Transaction record not found.", "warning")
        return redirect(url_for('transactions.index'))
    return render_template('transactions/detail.html', transaction=txn)

@transaction_bp.route('/create', methods=['GET', 'POST'])
@transaction_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        data = {
            'account_id': request.form.get('account_id', type=int),
            'amount': request.form.get('amount'),
            'transaction_type': request.form.get('transaction_type', 'PURCHASE'),
            'merchant_category': request.form.get('merchant_category', 'Retail'),
            'channel': request.form.get('channel', 'ONLINE'),
            'location': request.form.get('location', 'Online'),
            'transaction_time': request.form.get('transaction_time')
        }

        admin_id = session.get('admin_id')
        txn, err = create_single_transaction(data, auto_analyze=True, admin_id=admin_id)
        if err:
            flash(err, "danger")
            accounts = Account.query.filter_by(status='ACTIVE').all()
            return render_template('transactions/create.html', accounts=accounts, form_data=data)

        if txn.is_flagged:
            flash(f"Transaction {txn.transaction_ref} created and FLAGGED for human review by ML Engine!", "warning")
        else:
            flash(f"Transaction {txn.transaction_ref} created and verified as NORMAL by ML Engine.", "success")

        return redirect(url_for('transactions.detail', transaction_id=txn.transaction_id))

    accounts = Account.query.filter_by(status='ACTIVE').all()
    selected_account_id = request.args.get('account_id', type=int)
    return render_template('transactions/create.html', accounts=accounts, selected_account_id=selected_account_id, form_data={})

@transaction_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        file = request.files.get('file')
        if not file or file.filename == '':
            flash("Please select a valid CSV file.", "danger")
            return render_template('transactions/upload.html')

        if not file.filename.lower().endswith('.csv'):
            flash("Invalid file type. Only standard CSV files (.csv) are supported.", "danger")
            return render_template('transactions/upload.html')

        admin_id = session.get('admin_id')
        summary = process_csv_upload(file, admin_id=admin_id)

        if summary['imported_count'] > 0:
            flash(f"Batch import successful! Ingested: {summary['imported_count']} | Flagged: {summary['flagged_count']}", "success")
        else:
            flash("Batch upload finished with warnings or errors.", "warning")

        return render_template('transactions/upload.html', summary=summary)

    return render_template('transactions/upload.html', summary=None)
