#!/usr/bin/env python
"""
ML Training CLI for AI-Based Banking Fraud Detection System
Usage:
    py ml/train.py [--dataset path/to/dataset.csv] [--algo random_forest|logistic_regression]
"""
import sys
import argparse
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.model_trainer import train_fraud_model

def main():
    parser = argparse.ArgumentParser(description="Train Scikit-Learn Fraud Detection Model")
    parser.add_argument('--dataset', type=str, default=None, help="Path to labelled fraud CSV file")
    parser.add_argument('--algo', type=str, default='random_forest', choices=['random_forest', 'logistic_regression'], help="Algorithm to train")
    args = parser.parse_args()

    print("==================================================")
    print(" AI-Based Banking Fraud Detection - Model Trainer ")
    print("==================================================")
    print(f"Algorithm: {args.algo}")
    print(f"Dataset:   {args.dataset if args.dataset else 'Default Benchmark Dataset'}")
    
    metadata = train_fraud_model(dataset_path=args.dataset, algorithm=args.algo)
    print("\nTraining completed successfully!")
    print(f"Model Version: {metadata['model_version']}")
    print(f"ROC-AUC:       {metadata['roc_auc']}")
    print(f"Recall:        {metadata['recall']} (Fraud catch rate)")
    print(f"Precision:     {metadata['precision']}")
    print("==================================================")

if __name__ == '__main__':
    main()
