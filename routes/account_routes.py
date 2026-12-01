from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from services.auth_service import login_required
from services.account_service import get_accounts, get_account_by_id, create_account, update_account_status
from models import Customer

account_bp = Blueprint('accounts', __name__)

@account_bp.route('')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    status = request.args.get('status', '').strip() or None
    account_type = request.args.get('account_type', '').strip() or None

    pagination = get_accounts(search=search, status=status, account_type=account_type, page=page, per_page=12)
    return render_template(
        'accounts/index.html',
        pagination=pagination,
        search=search,
        status=status,
        account_type=account_type
    )

@account_bp.route('/<int:account_id>')
@login_required
def detail(account_id):
    account = get_account_by_id(account_id)
    if not account:
        flash("Account not found.", "warning")
        return redirect(url_for('accounts.index'))
    return render_template('accounts/detail.html', account=account)

@account_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        data = {
            'customer_id': request.form.get('customer_id', type=int),
            'account_type': request.form.get('account_type', 'CHECKING'),
            'balance': request.form.get('balance', '0.00'),
            'currency': request.form.get('currency', 'INR'),
            'status': request.form.get('status', 'ACTIVE')
        }

        admin_id = session.get('admin_id')
        account, err = create_account(data, admin_id=admin_id)
        if err:
            flash(err, "danger")
            customers = Customer.query.order_by(Customer.first_name).all()
            return render_template('accounts/create.html', customers=customers, form_data=data)

        flash(f"Account {account.account_number} created successfully.", "success")
        return redirect(url_for('accounts.detail', account_id=account.account_id))

    customers = Customer.query.order_by(Customer.first_name).all()
    selected_customer_id = request.args.get('customer_id', type=int)
    return render_template('accounts/create.html', customers=customers, selected_customer_id=selected_customer_id, form_data={})

@account_bp.route('/<int:account_id>/status', methods=['POST'])
@login_required
def change_status(account_id):
    new_status = request.form.get('status')
    admin_id = session.get('admin_id')
    account, err = update_account_status(account_id, new_status, admin_id=admin_id)
    if err:
        flash(err, "danger")
    else:
        flash(f"Account status updated to {new_status}.", "success")
    return redirect(url_for('accounts.detail', account_id=account_id))
