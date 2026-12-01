from app import create_app
from models import db, Admin, Transaction, Customer, Account, Alert

def test_live_app():
    app = create_app()
    with app.test_client() as client:
        # 1. Test unauthenticated redirect
        res = client.get('/')
        assert res.status_code == 302, f"Expected 302 redirect for unauthenticated root, got {res.status_code}"

        # 2. Test login page
        res = client.get('/auth/login')
        assert res.status_code == 200
        assert b"SentinelBank AI" in res.data
        print("[Verify] Login page rendered successfully.")

        # 3. Test API health
        res = client.get('/api/health')
        assert res.status_code == 200
        assert res.json['status'] == 'HEALTHY'
        print("[Verify] Health API verified.")

        # 4. Sign in as demo admin
        res = client.post('/auth/login', data={'username': 'admin', 'password': 'Admin@12345'}, follow_redirects=True)
        assert res.status_code == 200
        assert b"AI Fraud Intelligence & Surveillance" in res.data or b"SentinelBank AI" in res.data
        print("[Verify] Dashboard rendered successfully.")

        # 5. Check transactions page
        res = client.get('/transactions')
        assert res.status_code == 200
        assert b"Transaction Ledger & Monitoring" in res.data or b"Transactions" in res.data
        print("[Verify] Transactions page rendered successfully.")

        # 6. Check transactions create (AI Fraud Detection Interface)
        res = client.get('/transactions/create')
        assert res.status_code == 200
        assert b"AI Fraud Detection" in res.data
        print("[Verify] AI Fraud Detection simulator page rendered successfully.")

        # 7. Check batch CSV upload
        res = client.get('/transactions/upload')
        assert res.status_code == 200
        assert b"Batch CSV" in res.data
        print("[Verify] Batch CSV upload page rendered successfully.")

        # 8. Check customers page
        res = client.get('/customers')
        assert res.status_code == 200
        assert b"Customer Profiles & KYC Directory" in res.data or b"Customer" in res.data
        print("[Verify] Customers page rendered successfully.")

        # 9. Check accounts page
        res = client.get('/accounts')
        assert res.status_code == 200
        assert b"Banking Accounts & Depository Ledgers" in res.data or b"Accounts" in res.data
        print("[Verify] Accounts page rendered successfully.")

        # 10. Check alerts queue page
        res = client.get('/alerts')
        assert res.status_code == 200
        assert b"Fraud Alerts & Case Investigations" in res.data or b"Alerts" in res.data
        print("[Verify] Alerts Queue page rendered successfully.")

        # 11. Check ML Engine page
        res = client.get('/ml')
        assert res.status_code == 200
        assert b"Machine Learning Engine & Performance Analytics" in res.data or b"Machine Learning" in res.data
        print("[Verify] ML Engine page rendered successfully.")

        # 12. Check Reports page
        res = client.get('/reports')
        assert res.status_code == 200
        assert b"Regulatory Reports & Data Exports" in res.data or b"Reports" in res.data
        print("[Verify] Reports page rendered successfully.")

        # 13. Check Settings page
        res = client.get('/settings')
        assert res.status_code == 200
        assert b"System Configuration & Governance Audit Trail" in res.data or b"Settings" in res.data
        print("[Verify] Settings page rendered successfully.")

        # 14. Check CSV export
        res = client.get('/reports/export/transactions')
        assert res.status_code == 200
        assert res.content_type == 'text/csv; charset=utf-8'
        print("[Verify] CSV export generated successfully.")

        print("\nALL VIEWS & ENDPOINTS VERIFIED AND FUNCTIONING PERFECTLY!")

if __name__ == '__main__':
    test_live_app()
