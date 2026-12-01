import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import StandardScaler

HIGH_RISK_CATEGORIES = {'Jewelry_Luxury', 'Gaming_Betting', 'Crypto_Asset', 'Money_Transfer'}
HIGH_RISK_CHANNELS = {'ONLINE'}

class BankingFeatureExtractor(BaseEstimator, TransformerMixin):
    """
    Transforms raw banking transaction attributes into numerical ML features.
    Guarantees no target leakage by fitting scalers only on training distributions.
    """
    def __init__(self):
        self.scaler = StandardScaler()
        self.feature_names_ = []
        self.channel_categories = ['ONLINE', 'POS', 'MOBILE_APP', 'ATM']
        self.txn_type_categories = ['PURCHASE', 'TRANSFER', 'WITHDRAWAL', 'ONLINE_PAYMENT']
        self.merchant_categories = ['Grocery', 'Dining', 'Electronics', 'Jewelry_Luxury', 'Travel_Flight', 'Utilities', 'Gaming_Betting', 'Entertainment']

    def _extract_raw(self, X_df):
        df = X_df.copy()
        
        # Ensure timestamp is datetime
        if 'transaction_time' in df.columns:
            df['dt'] = pd.to_datetime(df['transaction_time'])
        else:
            df['dt'] = datetime.utcnow()

        df['hour'] = df['dt'].dt.hour
        df['day_of_week'] = df['dt'].dt.dayofweek
        df['is_night'] = df['hour'].apply(lambda h: 1 if 0 <= h <= 5 else 0)
        df['is_weekend'] = df['day_of_week'].apply(lambda d: 1 if d >= 5 else 0)

        # Amount features
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0.0)
        df['log_amount'] = np.log1p(df['amount'].clip(lower=0))
        df['is_high_amount'] = (df['amount'] >= 1500.0).astype(int)

        # Channel one-hot features
        channel_col = df['channel'].fillna('UNKNOWN') if 'channel' in df.columns else pd.Series(['UNKNOWN']*len(df))
        for ch in self.channel_categories:
            df[f'ch_{ch}'] = (channel_col == ch).astype(int)

        # Txn type one-hot features
        type_col = df['transaction_type'].fillna('UNKNOWN') if 'transaction_type' in df.columns else pd.Series(['UNKNOWN']*len(df))
        for tt in self.txn_type_categories:
            df[f'type_{tt}'] = (type_col == tt).astype(int)

        # Merchant category one-hot features
        cat_col = df['merchant_category'].fillna('UNKNOWN') if 'merchant_category' in df.columns else pd.Series(['UNKNOWN']*len(df))
        for mc in self.merchant_categories:
            df[f'cat_{mc}'] = (cat_col == mc).astype(int)

        # High risk flags
        df['flag_high_risk_cat'] = cat_col.apply(lambda c: 1 if c in HIGH_RISK_CATEGORIES else 0)
        df['flag_high_risk_channel'] = channel_col.apply(lambda c: 1 if c in HIGH_RISK_CHANNELS else 0)

        feature_cols = [
            'amount', 'log_amount', 'hour', 'day_of_week', 'is_night', 'is_weekend', 'is_high_amount',
            'flag_high_risk_cat', 'flag_high_risk_channel'
        ] + [f'ch_{ch}' for ch in self.channel_categories] \
          + [f'type_{tt}' for tt in self.txn_type_categories] \
          + [f'cat_{mc}' for mc in self.merchant_categories]

        return df[feature_cols], feature_cols

    def fit(self, X, y=None):
        if isinstance(X, pd.DataFrame):
            df_features, feature_names = self._extract_raw(X)
        else:
            df = pd.DataFrame(X)
            df_features, feature_names = self._extract_raw(df)
        
        self.feature_names_ = feature_names
        # Fit scaler on numerical continuous features: amount, log_amount, hour, day_of_week
        num_cols = ['amount', 'log_amount', 'hour', 'day_of_week']
        self.scaler.fit(df_features[num_cols])
        return self

    def transform(self, X):
        if isinstance(X, pd.DataFrame):
            df_features, _ = self._extract_raw(X)
        else:
            df = pd.DataFrame(X)
            df_features, _ = self._extract_raw(df)

        num_cols = ['amount', 'log_amount', 'hour', 'day_of_week']
        scaled_nums = self.scaler.transform(df_features[num_cols])
        
        transformed_df = df_features.copy()
        transformed_df[num_cols] = scaled_nums
        return transformed_df.values.astype(np.float32)
