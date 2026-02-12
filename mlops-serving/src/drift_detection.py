"""
Drift Detection Module
"""
import pandas as pd
import numpy as np
from scipy import stats
from sklearn.preprocessing import LabelEncoder, StandardScaler
import yaml
from pathlib import Path


class DriftDetector:
    """
    Detects data drift between reference and current datasets
    """
    
    def __init__(self, config_path=None):
        if config_path is None:
            config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
        
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.threshold = self.config['retraining']['drift_threshold']
        self.categorical_features = self.config['features']['categorical']
        self.numerical_features = self.config['features']['numerical']
        self.feature_columns = self.categorical_features + self.numerical_features
    
    def preprocess_raw_data(self, df):
        """
        Preprocess raw data (same as training preprocessing)
        
        Args:
            df: Raw DataFrame with original column names
        
        Returns:
            DataFrame: Preprocessed data with encoded and scaled features
        """
        # Column mapping: CSV (PascalCase) -> config names (snake_case)
        column_mapping = {
            'customerID': 'customer_id',
            'SeniorCitizen': 'senior_citizen',
            'Partner': 'partner',
            'Dependents': 'dependents',
            'PhoneService': 'phone_service',
            'MultipleLines': 'multiple_lines',
            'InternetService': 'internet_service',
            'OnlineSecurity': 'online_security',
            'OnlineBackup': 'online_backup',
            'DeviceProtection': 'device_protection',
            'TechSupport': 'tech_support',
            'StreamingTV': 'streaming_tv',
            'StreamingMovies': 'streaming_movies',
            'Contract': 'contract',
            'PaperlessBilling': 'paperless_billing',
            'PaymentMethod': 'payment_method',
            'MonthlyCharges': 'monthly_charges',
            'TotalCharges': 'total_charges',
            'Churn': 'churn'
        }
        
        # Rename columns if needed
        df = df.rename(columns=column_mapping)
        
        # Drop customer_id and churn
        df = df.drop(['customer_id', 'churn'], axis=1, errors='ignore')
        
        # Handle total_charges
        if 'total_charges' in df.columns:
            df['total_charges'] = pd.to_numeric(df['total_charges'], errors='coerce').fillna(0)
        
        # Encode categorical features
        for col in self.categorical_features:
            if col in df.columns:
                le = LabelEncoder()
                df[col] = le.fit_transform(df[col].astype(str))
        
        # Select features
        feature_df = df[self.feature_columns].copy()
        
        # Scale numerical features
        scaler = StandardScaler()
        feature_df[self.numerical_features] = scaler.fit_transform(feature_df[self.numerical_features])
        
        return feature_df
    
    def detect_drift(self, reference_data, current_data, preprocess=False):
        """
        Detect drift between reference and current data
        
        Args:
            reference_data: DataFrame with reference data (training data)
            current_data: DataFrame with current data (recent predictions)
            preprocess: If True, applies preprocessing (encoding, scaling)
        
        Returns:
            tuple: (has_drift: bool, drift_score: float, report: dict)
        """
        # Preprocess if raw data provided
        if preprocess:
            ref_df = self.preprocess_raw_data(reference_data.copy())
            curr_df = self.preprocess_raw_data(current_data.copy())
        else:
            # Ensure both datasets have same columns
            common_columns = list(set(reference_data.columns) & set(current_data.columns))
            
            if not common_columns:
                raise ValueError("No common columns between reference and current data")
            
            ref_df = reference_data[common_columns].copy()
            curr_df = current_data[common_columns].copy()
        
        # Use simple statistical drift (more reliable)
        return self.calculate_simple_drift(ref_df, curr_df)
    
    def calculate_simple_drift(self, reference_data, current_data):
        """
        Simple drift calculation using statistical tests
        
        Returns:
            tuple: (has_drift: bool, drift_score: float, report: dict)
        """
        
        
        drifted_features = []
        drift_details = []
        
        for col in self.feature_columns:
            if col not in reference_data.columns or col not in current_data.columns:
                continue
            
            ref_values = reference_data[col].dropna()
            curr_values = current_data[col].dropna()
            
            # Kolmogorov-Smirnov test
            statistic, p_value = stats.ks_2samp(ref_values, curr_values)
            
            # If p-value < 0.05, distributions are different
            if p_value < 0.05:
                drifted_features.append(col)
                drift_details.append({
                    'feature': col,
                    'p_value': float(p_value),
                    'statistic': float(statistic)
                })
        
        # Calculate drift share
        total_features = len(self.feature_columns)
        drift_score = len(drifted_features) / total_features if total_features > 0 else 0.0
        has_drift = drift_score > self.threshold
        
        # Prepare report
        report = {
            'drift_score': drift_score,
            'threshold': self.threshold,
            'number_of_drifted_columns': len(drifted_features),
            'number_of_columns': total_features,
            'dataset_drift': has_drift,
            'drifted_features': drifted_features[:10],  # First 10
            'drift_details': drift_details[:10]  # First 10
        }
        
        return has_drift, drift_score, report


if __name__ == '__main__':
    # Example usage
    detector = DriftDetector()
    
    # Create sample data
    np.random.seed(42)
    reference = pd.DataFrame({
        'tenure': np.random.randint(1, 72, 1000),
        'monthly_charges': np.random.uniform(20, 100, 1000),
        'total_charges': np.random.uniform(100, 5000, 1000)
    })
    
    # Simulate drift
    current = pd.DataFrame({
        'tenure': np.random.randint(1, 72, 500),
        'monthly_charges': np.random.uniform(40, 120, 500),  # Shifted distribution
        'total_charges': np.random.uniform(100, 5000, 500)
    })
    
    has_drift, score, report = detector.detect_drift(reference, current)
    print(f"Drift detected: {has_drift}")
    print(f"Drift score: {score:.4f}")
    print(f"Report: {report}")
