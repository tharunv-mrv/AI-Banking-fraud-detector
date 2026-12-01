import os
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix
)
from ml.preprocessor import BankingFeatureExtractor
from ml.dataset_loader import load_dataset

ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), 'artifacts')

def train_fraud_model(
    dataset_path=None,
    algorithm='random_forest',
    test_size=0.2,
    random_state=42,
    db_session=None,
    model_version=None
):
    """
    Trains fraud detection model using Scikit-Learn.
    Handles class imbalance with class_weight='balanced'.
    Evaluates precision, recall, F1, ROC-AUC, PR-AUC and saves serialized artifacts.
    """
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    
    # 1. Load dataset
    df, resolved_path = load_dataset(dataset_path)
    if 'is_fraud' not in df.columns:
        raise ValueError("Dataset must contain 'is_fraud' column as binary ground truth target (0=Normal, 1=Fraud)")

    X = df.drop(columns=['is_fraud'])
    y = df['is_fraud'].values.astype(int)

    sample_count = len(df)
    fraud_count = int(np.sum(y))
    normal_count = sample_count - fraud_count

    print(f"Loaded dataset: {resolved_path}")
    print(f"Samples: {sample_count} | Fraud: {fraud_count} ({fraud_count/sample_count*100:.2f}%) | Normal: {normal_count}")

    # 2. Stratified Train/Test Split (ensuring test fold has exact class proportions)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, stratify=y, random_state=random_state
    )

    # 3. Fit preprocessor ONLY on training set (strictly prevents target/data leakage)
    preprocessor = BankingFeatureExtractor()
    preprocessor.fit(X_train)
    X_train_trans = preprocessor.transform(X_train)
    X_test_trans = preprocessor.transform(X_test)

    # 4. Instantiate algorithm with balanced class weighting
    if algorithm.lower() in ['lr', 'logistic_regression']:
        algo_name = 'Logistic Regression'
        model = LogisticRegression(
            class_weight='balanced',
            max_iter=1000,
            random_state=random_state,
            C=1.0,
            solver='lbfgs'
        )
        params = {'C': 1.0, 'solver': 'lbfgs', 'class_weight': 'balanced'}
    else:
        algo_name = 'Random Forest Classifier'
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=12,
            min_samples_split=5,
            min_samples_leaf=2,
            class_weight='balanced',
            random_state=random_state,
            n_jobs=-1
        )
        params = {
            'n_estimators': 100,
            'max_depth': 12,
            'min_samples_split': 5,
            'class_weight': 'balanced'
        }

    # 5. Fit model
    model.fit(X_train_trans, y_train)

    # 6. Evaluate on unseen test set
    y_pred = model.predict(X_test_trans)
    y_prob = model.predict_proba(X_test_trans)[:, 1]

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))
    roc_auc = float(roc_auc_score(y_test, y_prob))
    pr_auc = float(average_precision_score(y_test, y_prob))
    cm = confusion_matrix(y_test, y_pred).tolist()

    # Feature importances if available
    feature_importances = {}
    if hasattr(model, 'feature_importances_'):
        for name, imp in zip(preprocessor.feature_names_, model.feature_importances_):
            feature_importances[name] = round(float(imp), 4)
        # Sort desc
        feature_importances = dict(sorted(feature_importances.items(), key=lambda item: item[1], reverse=True))

    version = model_version or f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

    # 7. Save model and metadata artifacts
    model_path = os.path.join(ARTIFACTS_DIR, 'fraud_model.joblib')
    preprocessor_path = os.path.join(ARTIFACTS_DIR, 'fraud_preprocessor.joblib')
    metadata_path = os.path.join(ARTIFACTS_DIR, 'model_metadata.json')

    joblib.dump(model, model_path)
    joblib.dump(preprocessor, preprocessor_path)

    metadata = {
        'model_name': 'Banking Fraud Classifier',
        'model_version': version,
        'algorithm': algo_name,
        'dataset_name': os.path.basename(resolved_path),
        'sample_count': sample_count,
        'fraud_count': fraud_count,
        'accuracy': round(acc, 4),
        'precision': round(prec, 4),
        'recall': round(rec, 4),
        'f1_score': round(f1, 4),
        'roc_auc': round(roc_auc, 4),
        'pr_auc': round(pr_auc, 4),
        'confusion_matrix': cm,
        'parameters': params,
        'feature_names': preprocessor.feature_names_,
        'feature_importances': feature_importances,
        'trained_at': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    }

    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)

    print(f"=== Model Training Summary [{version}] ===")
    print(f"Algorithm: {algo_name}")
    print(f"Accuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f} (Quality of positive alarms)")
    print(f"Recall:    {rec:.4f} (Fraud detection catch rate - high priority)")
    print(f"F1-Score:  {f1:.4f}")
    print(f"ROC-AUC:   {roc_auc:.4f}")
    print(f"PR-AUC:    {pr_auc:.4f}")
    print(f"Confusion Matrix (TN, FP, FN, TP): {cm}")
    print(f"Artifacts saved to {ARTIFACTS_DIR}")

    # 8. Record in database if session provided
    if db_session:
        from models import ModelTrainingLog
        log_entry = ModelTrainingLog(
            model_name='Banking Fraud Classifier',
            model_version=version,
            algorithm=algo_name,
            dataset_name=os.path.basename(resolved_path),
            sample_count=sample_count,
            fraud_count=fraud_count,
            accuracy=acc,
            precision_score=prec,
            recall_score=rec,
            f1_score=f1,
            roc_auc=roc_auc,
            pr_auc=pr_auc,
            parameters_json=json.dumps(params),
            confusion_matrix_json=json.dumps(cm),
            trained_by='System Admin'
        )
        db_session.add(log_entry)
        db_session.commit()

    return metadata
