from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from services.auth_service import login_required
from services.customer_service import get_customers, get_customer_by_id, create_customer, update_customer

customer_bp = Blueprint('customers', __name__)

@customer_bp.route('')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    kyc_status = request.args.get('kyc_status', '').strip() or None
    risk_rating = request.args.get('risk_rating', '').strip() or None

    pagination = get_customers(search=search, kyc_status=kyc_status, risk_rating=risk_rating, page=page, per_page=12)
    return render_template(
        'customers/index.html',
        pagination=pagination,
        search=search,
        kyc_status=kyc_status,
        risk_rating=risk_rating
    )

@customer_bp.route('/<int:customer_id>')
@login_required
def detail(customer_id):
    customer = get_customer_by_id(customer_id)
    if not customer:
        flash("Customer not found.", "warning")
        return redirect(url_for('customers.index'))
    return render_template('customers/detail.html', customer=customer)

@customer_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        data = {
            'first_name': request.form.get('first_name'),
            'last_name': request.form.get('last_name'),
            'email': request.form.get('email'),
            'phone': request.form.get('phone'),
            'address': request.form.get('address'),
            'city': request.form.get('city'),
            'state': request.form.get('state'),
            'postal_code': request.form.get('postal_code'),
            'kyc_status': request.form.get('kyc_status', 'VERIFIED'),
            'risk_rating': request.form.get('risk_rating', 'LOW')
        }

        if not data['first_name'] or not data['last_name'] or not data['email'] or not data['phone']:
            flash("First name, last name, email, and phone are required.", "danger")
            return render_template('customers/form.html', customer=None, form_data=data)

        admin_id = session.get('admin_id')
        customer, err = create_customer(data, admin_id=admin_id)
        if err:
            flash(err, "danger")
            return render_template('customers/form.html', customer=None, form_data=data)

        flash(f"Customer {customer.full_name} created successfully.", "success")
        return redirect(url_for('customers.detail', customer_id=customer.customer_id))

    return render_template('customers/form.html', customer=None, form_data={})

@customer_bp.route('/<int:customer_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(customer_id):
    customer = get_customer_by_id(customer_id)
    if not customer:
        flash("Customer not found.", "warning")
        return redirect(url_for('customers.index'))

    if request.method == 'POST':
        data = {
            'first_name': request.form.get('first_name'),
            'last_name': request.form.get('last_name'),
            'email': request.form.get('email'),
            'phone': request.form.get('phone'),
            'address': request.form.get('address'),
            'city': request.form.get('city'),
            'state': request.form.get('state'),
            'postal_code': request.form.get('postal_code'),
            'kyc_status': request.form.get('kyc_status'),
            'risk_rating': request.form.get('risk_rating')
        }

        admin_id = session.get('admin_id')
        updated, err = update_customer(customer_id, data, admin_id=admin_id)
        if err:
            flash(err, "danger")
            return render_template('customers/form.html', customer=customer, form_data=data)

        flash(f"Customer profile updated successfully.", "success")
        return redirect(url_for('customers.detail', customer_id=customer.customer_id))

    return render_template('customers/form.html', customer=customer, form_data={})
