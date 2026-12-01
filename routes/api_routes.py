from flask import Blueprint, request, jsonify
from ml.predictor import FraudPredictor
from services.dashboard_service import get_dashboard_metrics

api_bp = Blueprint('api', __name__)

@api_bp.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'HEALTHY',
        'system': 'AI-Based Banking Fraud Detection API',
        'ml_ready': FraudPredictor.get_instance().is_trained
    })

@api_bp.route('/predict', methods=['POST'])
def predict():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'Missing or invalid JSON payload'}), 400

    amount = data.get('amount')
    if amount is None:
        return jsonify({'error': 'Missing required field: amount'}), 400

    predictor = FraudPredictor.get_instance()
    result = predictor.predict(data)
    return jsonify(result), 200

@api_bp.route('/dashboard/stats', methods=['GET'])
def dashboard_stats():
    range_key = request.args.get('range', '30days')
    stats = get_dashboard_metrics(range_key)
    return jsonify(stats), 200
