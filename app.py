import os
import sys
from pathlib import Path
from flask import Flask, render_template, session, redirect, url_for
from sqlalchemy import text
from config import Config
from models import db, Admin, Customer, Account, Transaction, FraudAnalysis, Alert, ModelTrainingLog, AuditLog

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure required runtime directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.root_path, 'instance'), exist_ok=True)

    # Database connection test with intelligent fallback
    if not app.config.get('TESTING', False) and not app.config.get('USE_SQLITE', False):
        try:
            from sqlalchemy import create_engine
            engine = create_engine(app.config['SQLALCHEMY_DATABASE_URI'], connect_args={'connect_timeout': 2})
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("[Database] Successfully connected to MySQL 8 server.")
        except Exception as e:
            if app.config.get('ENABLE_SQLITE_FALLBACK', True):
                print(f"[Database] Notice: MySQL connection failed ({type(e).__name__}). Switching to SQLite fallback for immediate operation.")
                print("[Database] To use MySQL 8, configure your MySQL password in .env and rerun.")
                sqlite_path = Path(app.root_path) / 'instance' / 'banking_fraud.db'
                app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{sqlite_path}"
            else:
                print(f"[Database] Warning: Could not connect to MySQL: {e}")

    # Initialize SQLAlchemy
    db.init_app(app)

    # Register Jinja Template Filters
    @app.template_filter('currency')
    def currency_filter(value):
        try:
            return f"₹{float(value):,.2f}"
        except (ValueError, TypeError):
            return "₹0.00"

    @app.template_filter('percentage')
    def percentage_filter(value):
        try:
            return f"{float(value):.1f}%"
        except (ValueError, TypeError):
            return "0.0%"

    @app.template_filter('datetime_format')
    def datetime_format_filter(value, fmt='%Y-%m-%d %H:%M:%S'):
        if not value:
            return "N/A"
        if isinstance(value, str):
            return value
        return value.strftime(fmt)

    # Context Processor for Global Template Variables
    @app.context_processor
    def inject_global_context():
        from services.auth_service import get_current_admin
        from ml.predictor import FraudPredictor
        
        current_admin = get_current_admin()
        predictor = FraudPredictor.get_instance()
        
        # Pending alerts count for badge in sidebar
        pending_alerts_count = 0
        if current_admin:
            try:
                pending_alerts_count = Alert.query.filter(Alert.status.in_(['OPEN', 'UNDER_REVIEW'])).count()
            except Exception:
                pending_alerts_count = 0

        return {
            'current_admin': current_admin,
            'ml_model_version': predictor.metadata.get('model_version', 'Untrained'),
            'ml_is_trained': predictor.is_trained,
            'pending_alerts_badge': pending_alerts_count,
            'db_uri_type': 'SQLite (Local Dev)' if 'sqlite' in str(app.config['SQLALCHEMY_DATABASE_URI']) else 'MySQL 8 (Enterprise)'
        }

    # Error Handlers
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500

    # Register Blueprints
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

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(dashboard_bp, url_prefix='')
    app.register_blueprint(customer_bp, url_prefix='/customers')
    app.register_blueprint(account_bp, url_prefix='/accounts')
    app.register_blueprint(transaction_bp, url_prefix='/transactions')
    app.register_blueprint(alert_bp, url_prefix='/alerts')
    app.register_blueprint(ml_bp, url_prefix='/ml')
    app.register_blueprint(report_bp, url_prefix='/reports')
    app.register_blueprint(settings_bp, url_prefix='/settings')
    app.register_blueprint(api_bp, url_prefix='/api')

    return app

if __name__ == '__main__':
    application = create_app()
    with application.app_context():
        db.create_all()

    print("\n" + "="*68)
    print("  * SentinelBank AI - Enterprise Fraud Surveillance Server Running")
    print("  * Access in Browser : http://127.0.0.1:5000")
    print("  * Demo Admin Login  : Username: admin  |  Password: Admin@12345")
    print("  * Status            : System is active and listening for requests")
    print("="*68 + "\n")

    application.run(host='127.0.0.1', port=5000, debug=True)
