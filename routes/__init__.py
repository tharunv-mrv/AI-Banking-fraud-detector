from routes.auth_routes import auth_bp
from routes.dashboard_routes import dashboard_bp
from routes.customer_routes import customer_bp
from routes.account_routes import account_bp
from routes.transaction_routes import transaction_bp
from routes.alert_routes import alert_bp
from routes.ml_routes import ml_bp
from routes.report_routes import report_bp
from routes.settings_routes import settings_bp
from routes.api_routes import api_bp

__all__ = [
    'auth_bp',
    'dashboard_bp',
    'customer_bp',
    'account_bp',
    'transaction_bp',
    'alert_bp',
    'ml_bp',
    'report_bp',
    'settings_bp',
    'api_bp'
]
