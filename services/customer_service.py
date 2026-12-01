import uuid
from datetime import datetime
from models import db, Customer
from services.audit_service import log_audit

def get_customers(search=None, kyc_status=None, risk_rating=None, page=1, per_page=15):
    query = Customer.query.order_by(Customer.created_at.desc())

    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            (Customer.first_name.ilike(s)) |
            (Customer.last_name.ilike(s)) |
            (Customer.email.ilike(s)) |
            (Customer.phone.ilike(s)) |
            (Customer.customer_uid.ilike(s))
        )

    if kyc_status:
        query = query.filter_by(kyc_status=kyc_status)

    if risk_rating:
        query = query.filter_by(risk_rating=risk_rating)

    return query.paginate(page=page, per_page=per_page, error_out=False)

def get_customer_by_id(customer_id):
    return Customer.query.get(customer_id)

def get_customer_by_uid(customer_uid):
    return Customer.query.filter_by(customer_uid=customer_uid).first()

def create_customer(data, admin_id=None):
    # Check duplicate email
    existing = Customer.query.filter_by(email=data['email'].strip()).first()
    if existing:
        return None, f"A customer with email {data['email']} already exists."

    customer = Customer(
        customer_uid=str(uuid.uuid4()),
        first_name=data['first_name'].strip(),
        last_name=data['last_name'].strip(),
        email=data['email'].strip().lower(),
        phone=data['phone'].strip(),
        address=data.get('address', '123 Financial Way').strip(),
        city=data.get('city', 'New York').strip(),
        state=data.get('state', 'NY').strip(),
        postal_code=data.get('postal_code', '10001').strip(),
        kyc_status=data.get('kyc_status', 'VERIFIED'),
        risk_rating=data.get('risk_rating', 'LOW')
    )
    db.session.add(customer)
    db.session.commit()

    log_audit("CREATE_CUSTOMER", "Customer", customer.customer_id, {
        "uid": customer.customer_uid,
        "name": customer.full_name,
        "email": customer.email
    }, admin_id=admin_id)

    return customer, None

def update_customer(customer_id, data, admin_id=None):
    customer = Customer.query.get(customer_id)
    if not customer:
        return None, "Customer not found."

    if 'email' in data and data['email'] != customer.email:
        existing = Customer.query.filter_by(email=data['email'].strip()).first()
        if existing and existing.customer_id != customer_id:
            return None, f"Email {data['email']} is already registered to another customer."
        customer.email = data['email'].strip().lower()

    if 'first_name' in data: customer.first_name = data['first_name'].strip()
    if 'last_name' in data: customer.last_name = data['last_name'].strip()
    if 'phone' in data: customer.phone = data['phone'].strip()
    if 'address' in data: customer.address = data['address'].strip()
    if 'city' in data: customer.city = data['city'].strip()
    if 'state' in data: customer.state = data['state'].strip()
    if 'postal_code' in data: customer.postal_code = data['postal_code'].strip()
    if 'kyc_status' in data: customer.kyc_status = data['kyc_status']
    if 'risk_rating' in data: customer.risk_rating = data['risk_rating']

    db.session.commit()
    log_audit("UPDATE_CUSTOMER", "Customer", customer.customer_id, {"name": customer.full_name}, admin_id=admin_id)
    return customer, None
