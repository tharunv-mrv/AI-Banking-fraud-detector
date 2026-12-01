from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from services.auth_service import login_required
from models import db, ModelTrainingLog
from ml.predictor import FraudPredictor
from ml.model_trainer import train_fraud_model

ml_bp = Blueprint('ml', __name__)

@ml_bp.route('')
@login_required
def index():
    predictor = FraudPredictor.get_instance()
    active_meta = predictor.metadata
    is_trained = predictor.is_trained
    history_logs = ModelTrainingLog.query.order_by(ModelTrainingLog.created_at.desc()).all()

    return render_template(
        'ml/index.html',
        metadata=active_meta,
        is_trained=is_trained,
        history=history_logs
    )

@ml_bp.route('/train', methods=['POST'])
@login_required
def train():
    algo = request.form.get('algorithm', 'random_forest')
    custom_dataset = request.form.get('dataset_path', '').strip() or None

    try:
        metadata = train_fraud_model(
            dataset_path=custom_dataset,
            algorithm=algo,
            db_session=db.session
        )
        # Reload predictor instance with newly trained artifacts
        FraudPredictor.get_instance().load_artifacts()
        flash(f"ML Model successfully trained ({metadata['algorithm']})! ROC-AUC: {metadata['roc_auc']:.4f}, Fraud Recall: {metadata['recall']:.4f}", "success")
    except Exception as e:
        flash(f"Model training failed: {str(e)}", "danger")

    return redirect(url_for('ml.index'))
