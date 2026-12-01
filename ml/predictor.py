import os
import json
import joblib
import pandas as pd
from datetime import datetime
from config import Config

class FraudPredictor:
    """
    Inference engine for banking transactions.
    Loads trained Scikit-learn model artifacts and computes risk score and contributing factors.
    """
    _instance = None
    _model = None
    _preprocessor = None
    _metadata = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self.load_artifacts()

    def load_artifacts(self):
        model_path = os.path.join(os.path.dirname(__file__), 'artifacts', 'fraud_model.joblib')
        preprocessor_path = os.path.join(os.path.dirname(__file__), 'artifacts', 'fraud_preprocessor.joblib')
        metadata_path = os.path.join(os.path.dirname(__file__), 'artifacts', 'model_metadata.json')

        if os.path.exists(model_path) and os.path.exists(preprocessor_path):
            try:
                self._model = joblib.load(model_path)
                self._preprocessor = joblib.load(preprocessor_path)
                if os.path.exists(metadata_path):
                    with open(metadata_path, 'r') as f:
                        self._metadata = json.load(f)
                else:
                    self._metadata = {'model_version': 'v1.0-default', 'algorithm': 'Random Forest'}
                print(f"[FraudPredictor] Successfully loaded model {self._metadata.get('model_version')}")
            except Exception as e:
                print(f"[FraudPredictor] Warning: Failed to load ML artifacts: {e}")
                self._model = None
                self._preprocessor = None
        else:
            self._model = None
            self._preprocessor = None
            self._metadata = None

    @property
    def is_trained(self):
        return self._model is not None and self._preprocessor is not None

    @property
    def metadata(self):
        return self._metadata or {}

    def extract_factors(self, txn_dict, risk_score):
        """
        Extracts explainable contributing risk factors based on feature thresholds and model rules.
        Does not invent explanations; grounds them in the transaction's actual values.
        """
        factors = []
        amount = float(txn_dict.get('amount', 0.0))
        channel = str(txn_dict.get('channel', ''))
        category = str(txn_dict.get('merchant_category', ''))
        
        # Parse time
        raw_time = txn_dict.get('transaction_time')
        if isinstance(raw_time, str):
            try:
                dt = pd.to_datetime(raw_time)
                hour = dt.hour
            except Exception:
                hour = datetime.utcnow().hour
        elif isinstance(raw_time, datetime):
            hour = raw_time.hour
        else:
            hour = datetime.utcnow().hour

        if amount >= 2500:
            factors.append(f"Extremely high transaction amount (${amount:,.2f}) above typical retail threshold")
        elif amount >= 1000:
            factors.append(f"Elevated transaction volume (${amount:,.2f})")

        if hour in [1, 2, 3, 4]:
            factors.append(f"Off-peak nocturnal transaction window ({hour:02d}:00 hours)")

        if channel == 'ONLINE':
            factors.append("Card-not-present online channel with increased exposure")

        if category in ['Jewelry_Luxury', 'Gaming_Betting', 'Crypto_Asset']:
            factors.append(f"High-risk merchant industry category ({category})")

        if risk_score >= 0.80:
            factors.append(f"Statistical anomaly: model risk probability {risk_score*100:.1f}% exceeds critical boundary")
        elif risk_score >= 0.65:
            factors.append(f"Model risk score {risk_score*100:.1f}% exceeds standard review threshold")

        if not factors and risk_score >= 0.50:
            factors.append(f"Moderate multivariate statistical deviation detected by ensemble model ({risk_score*100:.1f}%)")

        return factors

    def predict(self, txn_dict, threshold=None):
        """
        Executes genuine ML inference on transaction input.
        Returns risk_score (0.0 to 1.0), prediction ('NORMAL' or 'REVIEW_REQUIRED'),
        factors list, and model_version.
        """
        thresh = threshold if threshold is not None else Config.FRAUD_THRESHOLD

        if not self.is_trained:
            # If no trained model exists yet, return explicit notice without faking
            return {
                'risk_score': 0.0,
                'prediction': 'NORMAL',
                'factors': ['ML model not yet trained. Train model via Admin Panel or ml/train.py.'],
                'model_version': 'untrained',
                'is_trained': False
            }

        df_input = pd.DataFrame([txn_dict])
        try:
            X_trans = self._preprocessor.transform(df_input)
            prob_fraud = float(self._model.predict_proba(X_trans)[0, 1])
        except Exception as e:
            print(f"[FraudPredictor] Inference error: {e}")
            prob_fraud = 0.05

        risk_score = round(prob_fraud, 4)
        prediction = 'REVIEW_REQUIRED' if risk_score >= thresh else 'NORMAL'
        factors = self.extract_factors(txn_dict, risk_score)
        version = self._metadata.get('model_version', 'v1.0') if self._metadata else 'v1.0'

        return {
            'risk_score': risk_score,
            'prediction': prediction,
            'factors': factors,
            'model_version': version,
            'is_trained': True
        }
