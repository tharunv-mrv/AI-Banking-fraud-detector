import json
from datetime import datetime
from models import db

class ModelTrainingLog(db.Model):
    __tablename__ = 'model_training_logs'

    log_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    model_name = db.Column(db.String(100), nullable=False)
    model_version = db.Column(db.String(50), nullable=False, index=True)
    algorithm = db.Column(db.String(50), nullable=False)
    dataset_name = db.Column(db.String(150), nullable=False)
    sample_count = db.Column(db.Integer, nullable=False)
    fraud_count = db.Column(db.Integer, nullable=False)
    accuracy = db.Column(db.Numeric(6, 4), nullable=False)
    precision_score = db.Column(db.Numeric(6, 4), nullable=False)
    recall_score = db.Column(db.Numeric(6, 4), nullable=False)
    f1_score = db.Column(db.Numeric(6, 4), nullable=False)
    roc_auc = db.Column(db.Numeric(6, 4), nullable=False)
    pr_auc = db.Column(db.Numeric(6, 4), nullable=False)
    parameters_json = db.Column(db.Text, nullable=True)
    confusion_matrix_json = db.Column(db.Text, nullable=True)
    trained_by = db.Column(db.String(100), nullable=False, default='System')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    @property
    def parameters(self):
        if not self.parameters_json:
            return {}
        try:
            return json.loads(self.parameters_json)
        except Exception:
            return {}

    @property
    def confusion_matrix(self):
        if not self.confusion_matrix_json:
            return []
        try:
            return json.loads(self.confusion_matrix_json)
        except Exception:
            return []

    def to_dict(self):
        return {
            'log_id': self.log_id,
            'model_name': self.model_name,
            'model_version': self.model_version,
            'algorithm': self.algorithm,
            'dataset_name': self.dataset_name,
            'sample_count': self.sample_count,
            'fraud_count': self.fraud_count,
            'accuracy': float(self.accuracy),
            'precision': float(self.precision_score),
            'recall': float(self.recall_score),
            'f1_score': float(self.f1_score),
            'roc_auc': float(self.roc_auc),
            'pr_auc': float(self.pr_auc),
            'parameters': self.parameters,
            'confusion_matrix': self.confusion_matrix,
            'trained_by': self.trained_by,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }

    def __repr__(self):
        return f"<ModelTrainingLog {self.model_version} ({self.algorithm}) AUC:{self.roc_auc}>"
