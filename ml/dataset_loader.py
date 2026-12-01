import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

SAMPLE_DATA_PATH = os.path.join(os.path.dirname(__file__), 'sample_data', 'banking_fraud_benchmark.csv')

def generate_benchmark_dataset(file_path=SAMPLE_DATA_PATH, num_samples=6000, random_seed=42):
    """
    Generates a realistic, clearly documented benchmark dataset for college project demonstration
    when an external Kaggle dataset (e.g. creditcard.csv) has not yet been downloaded.
    
    The dataset models genuine banking transactions with realistic feature distributions
    and a realistic class imbalance (~2.2% fraud rate).
    """
    np.random.seed(random_seed)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    # 1. Generate timestamps across 60 days
    start_date = datetime.now() - timedelta(days=60)
    timestamps = [start_date + timedelta(minutes=int(m)) for m in np.sort(np.random.choice(60 * 24 * 60, size=num_samples, replace=False))]

    # 2. Transaction types, channels, categories
    txn_types = ['PURCHASE', 'TRANSFER', 'WITHDRAWAL', 'ONLINE_PAYMENT']
    type_probs = [0.45, 0.20, 0.15, 0.20]

    channels = ['POS', 'ONLINE', 'MOBILE_APP', 'ATM']
    channel_probs = [0.35, 0.35, 0.20, 0.10]

    categories = ['Grocery', 'Dining', 'Electronics', 'Jewelry_Luxury', 'Travel_Flight', 'Utilities', 'Gaming_Betting', 'Entertainment']
    category_probs = [0.25, 0.20, 0.12, 0.05, 0.08, 0.12, 0.06, 0.12]

    # Sample base features
    data_txn_type = np.random.choice(txn_types, size=num_samples, p=type_probs)
    data_channel = np.random.choice(channels, size=num_samples, p=channel_probs)
    data_category = np.random.choice(categories, size=num_samples, p=category_probs)

    # Normal amounts (lognormal)
    base_amounts = np.round(np.random.lognormal(mean=3.8, sigma=1.1, size=num_samples), 2)
    # Clip to realistic bounds
    base_amounts = np.clip(base_amounts, 5.0, 4500.0)

    # Synthetic target generation with realistic fraud signatures:
    # High fraud risk indicators:
    # 1. Late night hours (01:00 - 05:00)
    # 2. Online/Crypto/Jewelry/Luxury/Gaming
    # 3. Very high transaction amount (e.g., > $1,200)
    # 4. Rapid velocity / anomalous channel combinations
    
    fraud_labels = np.zeros(num_samples, dtype=int)
    
    for i in range(num_samples):
        ts = timestamps[i]
        hour = ts.hour
        amt = base_amounts[i]
        ch = data_channel[i]
        cat = data_category[i]

        fraud_prob = 0.005  # baseline fraud rate 0.5%

        if hour in [1, 2, 3, 4]:
            fraud_prob += 0.08
        if ch == 'ONLINE':
            fraud_prob += 0.03
        if cat in ['Jewelry_Luxury', 'Gaming_Betting']:
            fraud_prob += 0.12
        if amt > 1200:
            fraud_prob += 0.18
        if amt > 2500 and ch == 'ONLINE':
            fraud_prob += 0.30
        if cat in ['Jewelry_Luxury', 'Gaming_Betting'] and hour in [1, 2, 3, 4] and ch == 'ONLINE':
            fraud_prob += 0.55

        # Determine label
        if np.random.rand() < min(fraud_prob, 0.90):
            fraud_labels[i] = 1
            # Push fraud amounts higher to reflect realistic large illicit transfers
            if np.random.rand() < 0.6:
                base_amounts[i] = np.round(np.random.uniform(1500.0, 7500.0), 2)

    df = pd.DataFrame({
        'transaction_time': [t.strftime('%Y-%m-%d %H:%M:%S') for t in timestamps],
        'amount': base_amounts,
        'transaction_type': data_txn_type,
        'merchant_category': data_category,
        'channel': data_channel,
        'is_fraud': fraud_labels
    })

    df.to_csv(file_path, index=False)
    fraud_count = int(df['is_fraud'].sum())
    fraud_pct = (fraud_count / len(df)) * 100
    print(f"Generated benchmark dataset at {file_path}")
    print(f"Total: {len(df)} records | Fraud: {fraud_count} ({fraud_pct:.2f}%) | Normal: {len(df)-fraud_count}")
    return df


def load_dataset(file_path=None):
    """
    Loads dataset from custom path or default benchmark path.
    If default path does not exist, generates benchmark data automatically.
    """
    if file_path and os.path.exists(file_path):
        target_path = file_path
    elif os.path.exists(SAMPLE_DATA_PATH):
        target_path = SAMPLE_DATA_PATH
    else:
        generate_benchmark_dataset(SAMPLE_DATA_PATH)
        target_path = SAMPLE_DATA_PATH

    df = pd.read_csv(target_path)
    return df, target_path
