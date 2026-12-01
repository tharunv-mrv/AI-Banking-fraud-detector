import sys
import os
import json
import random
from pathlib import Path
from datetime import datetime, timedelta, date
from decimal import Decimal

# Add root directory to sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from models import db, Admin, Customer, Account, Transaction, FraudAnalysis, Alert, ModelTrainingLog, AuditLog

def seed_database():
    app = create_app()
    with app.app_context():
        # Ensure tables exist
        db.create_all()
        print("Connected to database and verified table structures.")

        # 1. Seed Demo Admins
        admin_user = Admin.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = Admin(
                username='admin',
                email='admin@banking.local',
                full_name='Rajesh Sharma (Chief Risk Officer)',
                role='superadmin',
                is_active=True
            )
            admin_user.set_password('Admin@12345')
            db.session.add(admin_user)
            print("Created superadmin: 'admin' (Password: 'Admin@12345')")

        analyst_user = Admin.query.filter_by(username='analyst1').first()
        if not analyst_user:
            analyst_user = Admin(
                username='analyst1',
                email='analyst1@banking.local',
                full_name='Ananya Iyer (Senior Fraud Analyst)',
                role='admin',
                is_active=True
            )
            analyst_user.set_password('Analyst@12345')
            db.session.add(analyst_user)
            print("Created analyst: 'analyst1' (Password: 'Analyst@12345')")

        db.session.commit()

        # 2. Seed Customers if empty
        if Customer.query.count() == 0:
            print("Seeding synthetic customer profiles...")
            customers_data = [
                ("Aarav", "Sharma", "aarav.sharma@example.in", "+91-98201-12345", "42 Bandra West", "Mumbai", "Maharashtra", "400050", "VERIFIED", "LOW"),
                ("Priya", "Patel", "priya.patel@example.in", "+91-98791-23456", "104 SG Highway", "Ahmedabad", "Gujarat", "380054", "VERIFIED", "MEDIUM"),
                ("Rohan", "Verma", "rohan.verma@example.in", "+91-98111-34567", "18 Connaught Place", "New Delhi", "Delhi", "110001", "VERIFIED", "LOW"),
                ("Ananya", "Iyer", "ananya.iyer@example.in", "+91-94441-45678", "77 Anna Nagar", "Chennai", "Tamil Nadu", "600040", "VERIFIED", "LOW"),
                ("Vikram", "Singh", "vikram.singh@example.in", "+91-98291-56789", "55 Civil Lines", "Jaipur", "Rajasthan", "302006", "PENDING", "HIGH"),
                ("Sneha", "Reddy", "sneha.reddy@example.in", "+91-98491-67890", "12 Jubilee Hills", "Hyderabad", "Telangana", "500033", "VERIFIED", "LOW"),
                ("Rahul", "Nair", "rahul.nair@example.in", "+91-98471-78901", "88 MG Road", "Kochi", "Kerala", "682016", "VERIFIED", "MEDIUM"),
                ("Neha", "Gupta", "neha.gupta@example.in", "+91-98311-89012", "34 Salt Lake City", "Kolkata", "West Bengal", "700091", "VERIFIED", "LOW"),
                ("Aditya", "Rao", "aditya.rao@example.in", "+91-98451-90123", "9 Indiranagar 100ft Rd", "Bengaluru", "Karnataka", "560038", "VERIFIED", "LOW"),
                ("Pooja", "Mukherjee", "pooja.mukherjee@example.in", "+91-98221-01234", "63 FC Road", "Pune", "Maharashtra", "411004", "REJECTED", "HIGH"),
            ]

            customers = []
            for fn, ln, em, ph, addr, city, st, zipc, kyc, risk in customers_data:
                c = Customer(
                    first_name=fn, last_name=ln, email=em, phone=ph,
                    address=addr, city=city, state=st, postal_code=zipc,
                    kyc_status=kyc, risk_rating=risk
                )
                db.session.add(c)
                customers.append(c)

            db.session.commit()
            print(f"Created {len(customers)} synthetic customers.")

            # 3. Seed Accounts
            print("Seeding accounts...")
            account_types = ['CHECKING', 'SAVINGS', 'CREDIT_CARD']
            accounts = []
            acc_counter = 10001000

            for cust in customers:
                # 1 to 2 accounts per customer
                for i in range(random.choice([1, 2])):
                    acc_counter += 1
                    a_type = account_types[i % len(account_types)]
                    bal = Decimal(str(round(random.uniform(1500.0, 28000.0), 2)))
                    acc = Account(
                        account_number=f"ACC-{acc_counter}",
                        customer_id=cust.customer_id,
                        account_type=a_type,
                        balance=bal,
                        currency='INR',
                        status='ACTIVE',
                        opened_date=date.today() - timedelta(days=random.randint(100, 900))
                    )
                    db.session.add(acc)
                    accounts.append(acc)

            db.session.commit()
            print(f"Created {len(accounts)} banking accounts.")

            # 4. Seed Historical Transactions with Genuine Features
            print("Seeding realistic historical transactions and fraud evaluations...")
            from ml.predictor import FraudPredictor
            predictor = FraudPredictor.get_instance()

            now = datetime.utcnow()
            normal_cats = ['Grocery', 'Dining', 'Electronics', 'Utilities', 'Entertainment']
            high_risk_cats = ['Jewelry_Luxury', 'Gaming_Betting']
            channels = ['POS', 'ONLINE', 'MOBILE_APP', 'ATM']

            txns = []
            for day_offset in range(25, -1, -1):
                txns_per_day = random.randint(4, 9)
                for _ in range(txns_per_day):
                    acc = random.choice(accounts)
                    hour = random.randint(0, 23)
                    minute = random.randint(0, 59)
                    txn_time = (now - timedelta(days=day_offset)).replace(hour=hour, minute=minute, second=random.randint(0, 59))

                    # 10% chance of generating a synthetic suspicious transaction
                    is_suspicious_scenario = (random.random() < 0.12)

                    if is_suspicious_scenario:
                        amt = Decimal(str(round(random.uniform(2600.0, 8500.0), 2)))
                        cat = random.choice(high_risk_cats)
                        channel = 'ONLINE'
                        ttype = random.choice(['PURCHASE', 'TRANSFER'])
                        txn_time = txn_time.replace(hour=random.choice([1, 2, 3, 4]))
                    else:
                        amt = Decimal(str(round(random.uniform(8.50, 480.0), 2)))
                        cat = random.choice(normal_cats)
                        channel = random.choice(channels)
                        ttype = random.choice(['PURCHASE', 'PAYMENT', 'WITHDRAWAL', 'PURCHASE', 'PURCHASE'])
                        if ttype == 'PAYMENT': ttype = 'ONLINE_PAYMENT'

                    ref = f"TXN-{txn_time.strftime('%Y%m%d%H%M%S')}-{random.randint(1000, 9999)}"
                    txn = Transaction(
                        transaction_ref=ref,
                        account_id=acc.account_id,
                        amount=amt,
                        transaction_type=ttype,
                        merchant_category=cat,
                        channel=channel,
                        currency='INR',
                        transaction_time=txn_time,
                        location="Online" if channel == 'ONLINE' else f"{acc.customer.city}, {acc.customer.state}",
                        status='COMPLETED',
                        is_flagged=False
                    )
                    db.session.add(txn)
                    db.session.flush()

                    # Predict with ML
                    pred_res = predictor.predict({
                        'amount': float(amt),
                        'transaction_type': ttype,
                        'merchant_category': cat,
                        'channel': channel,
                        'transaction_time': txn_time
                    })

                    score = pred_res['risk_score']
                    prediction = pred_res['prediction']
                    factors = pred_res['factors']
                    v = pred_res['model_version']

                    fa = FraudAnalysis(
                        transaction_id=txn.transaction_id,
                        model_version=v,
                        risk_score=score,
                        prediction=prediction,
                        analysis_time=txn_time,
                        analysis_status='COMPLETED'
                    )
                    fa.set_factors(factors)
                    db.session.add(fa)
                    db.session.flush()

                    if prediction == 'REVIEW_REQUIRED':
                        txn.is_flagged = True
                        priority = 'CRITICAL' if score >= 0.85 else ('HIGH' if score >= 0.75 else 'MEDIUM')
                        
                        # Set realistic alert status for demo
                        alert_status = random.choice(['OPEN', 'OPEN', 'UNDER_REVIEW', 'CONFIRMED_FRAUD', 'FALSE_POSITIVE'])
                        notes = None
                        rev_at = None
                        rev_admin = None

                        if alert_status in ['CONFIRMED_FRAUD', 'FALSE_POSITIVE']:
                            rev_at = txn_time + timedelta(hours=random.randint(1, 12))
                            rev_admin = analyst_user.admin_id
                            if alert_status == 'CONFIRMED_FRAUD':
                                notes = "Contacted account holder via phone. Customer confirmed card was lost/stolen. Transaction officially confirmed as fraud."
                                txn.status = 'FLAGGED'
                            else:
                                notes = "Customer verified transaction over two-factor phone auth; authorized high-value online jewelry order."
                                txn.is_flagged = False

                        alert = Alert(
                            transaction_id=txn.transaction_id,
                            analysis_id=fa.analysis_id,
                            priority=priority,
                            status=alert_status,
                            rule_triggered=f"ML Risk Probability ({score*100:.1f}%) Exceeded Threshold",
                            admin_id=rev_admin,
                            review_notes=notes,
                            reviewed_at=rev_at,
                            created_at=txn_time
                        )
                        db.session.add(alert)

            db.session.commit()
            print("Historical transactions, fraud evaluations and alerts successfully seeded.")

        # 5. Seed Model Training Log
        metadata_file = os.path.join(ROOT_DIR, 'ml', 'artifacts', 'model_metadata.json')
        if os.path.exists(metadata_file) and ModelTrainingLog.query.count() == 0:
            with open(metadata_file, 'r') as f:
                meta = json.load(f)

            log_entry = ModelTrainingLog(
                model_name=meta.get('model_name', 'Banking Fraud Classifier'),
                model_version=meta.get('model_version', 'v1.0'),
                algorithm=meta.get('algorithm', 'Random Forest Classifier'),
                dataset_name=meta.get('dataset_name', 'banking_fraud_benchmark.csv'),
                sample_count=meta.get('sample_count', 6000),
                fraud_count=meta.get('fraud_count', 298),
                accuracy=meta.get('accuracy', 0.9608),
                precision_score=meta.get('precision', 0.6066),
                recall_score=meta.get('recall', 0.6167),
                f1_score=meta.get('f1_score', 0.6116),
                roc_auc=meta.get('roc_auc', 0.9167),
                pr_auc=meta.get('pr_auc', 0.6942),
                parameters_json=json.dumps(meta.get('parameters', {})),
                confusion_matrix_json=json.dumps(meta.get('confusion_matrix', [])),
                trained_by='System Admin'
            )
            db.session.add(log_entry)
            db.session.commit()
            print(f"Logged active model {meta.get('model_version')} into Model_Training_Logs.")

        print("\nDatabase seeding completed successfully!")
        print("Demo Credentials:")
        print("  Superadmin:  admin    / Admin@12345")
        print("  Analyst:     analyst1 / Analyst@12345")

if __name__ == '__main__':
    seed_database()
