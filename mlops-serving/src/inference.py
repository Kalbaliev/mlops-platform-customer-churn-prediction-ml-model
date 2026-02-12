"""
Simple Inference Module - Loads preprocessors from MLflow
"""
import mlflow
from mlflow.tracking import MlflowClient
import pandas as pd
import pickle
import tempfile
from pathlib import Path
import yaml
import os


class ModelInference:
    """
    Simple inference using model and preprocessors from MLflow
    """
    
    def __init__(self, config_path=None):
        if config_path is None:
            config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
        
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        mlflow.set_tracking_uri(self.config['mlflow']['tracking_uri'])
        self.client = MlflowClient()
        
        self.model = None
        self.model_name = self.config['mlflow']['model_name']
        self.model_version = None
        self.model_stage = None
        self.label_encoders = None
        self.scaler = None
        self.feature_columns = None

        # MLflow S3 (MinIO) ayarları
        os.environ['MLFLOW_S3_ENDPOINT_URL'] = 'http://172.28.0.9:9000'
        os.environ['AWS_ACCESS_KEY_ID'] = 'mlops_key'
        os.environ['AWS_SECRET_ACCESS_KEY'] = 'mlops_secret'
    
    def load_model_and_preprocessors(self, model_stage="Production"):
        """
        Load model and preprocessors from MLflow
        
        Args:
            model_stage: Model stage (Production, Staging, None)
        
        Returns:
            bool: True if loaded successfully
        """
        try:
            model_name = self.config['mlflow']['model_name']
            
            # Get model version
            versions = self.client.get_latest_versions(model_name, stages=[model_stage])
            if not versions:
                print(f"No model found in stage '{model_stage}'")
                return False
            
            latest = versions[0]
            self.model_version = latest.version
            self.model_stage = model_stage
            run_id = latest.run_id
            
            print(f"Loading model version {self.model_version} from stage '{model_stage}'")
            
            # Load XGBoost model directly (not pyfunc wrapper) to access predict_proba
            self.model = mlflow.xgboost.load_model(f"models:/{model_name}/{model_stage}")
            
            # Download and load preprocessor artifacts
            with tempfile.TemporaryDirectory() as tmpdir:
                artifact_path = self.client.download_artifacts(run_id, "", tmpdir)
                artifact_dir = Path(artifact_path)
                
                # Load label encoders
                with open(artifact_dir / 'label_encoders.pkl', 'rb') as f:
                    self.label_encoders = pickle.load(f)
                
                # Load scaler
                with open(artifact_dir / 'scaler.pkl', 'rb') as f:
                    self.scaler = pickle.load(f)
                
                # Load feature columns
                with open(artifact_dir / 'feature_columns.pkl', 'rb') as f:
                    self.feature_columns = pickle.load(f)
            
            print(f"✓ Model and preprocessors loaded successfully")
            return True
            
        except Exception as e:
            print(f"✗ Error loading model/preprocessors: {e}")
            return False
    
    def preprocess(self, df):
        """
        Preprocess data using loaded preprocessors
        
        Args:
            df: Raw DataFrame
        
        Returns:
            pd.DataFrame: Preprocessed data ready for prediction
        """
        if self.label_encoders is None or self.scaler is None:
            raise RuntimeError("Preprocessors not loaded. Call load_model_and_preprocessors() first")
        
        df = df.copy()
        
        # Column mapping (CSV format -> database format)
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
        
        # Rename columns
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        # Drop irrelevant columns
        df = df.drop(['customer_id', 'churn', 'created_at'], axis=1, errors='ignore')
        
        # Handle total_charges
        if 'total_charges' in df.columns:
            if df['total_charges'].dtype == 'object':
                df['total_charges'] = pd.to_numeric(df['total_charges'], errors='coerce')
            df['total_charges'] = df['total_charges'].fillna(0)
        
        # Encode categorical features using loaded encoders
        categorical_features = self.config['features']['categorical']
        for col in categorical_features:
            if col in df.columns and col in self.label_encoders:
                le = self.label_encoders[col]
                df[col] = df[col].astype(str).apply(
                    lambda x: le.transform([x])[0] if x in le.classes_ else -1
                )
        
        # Select features
        numerical_features = self.config['features']['numerical']
        X = df[categorical_features + numerical_features].copy()
        
        # Scale numerical features using loaded scaler
        # Fix FutureWarning by explicitly converting to float64
        scaled_values = self.scaler.transform(X[numerical_features])
        X[numerical_features] = scaled_values.astype('float64')
        
        return X
    
    def predict(self, df):
        """
        Make predictions on raw data
        
        Args:
            df: Raw DataFrame with customer data
        
        Returns:
            tuple: (predictions, probabilities)
        """
        if self.model is None:
            raise RuntimeError("Model not loaded. Call load_model_and_preprocessors() first")
        
        # Preprocess
        X = self.preprocess(df)
        
        # Get probabilities and predictions
        probabilities = self.model.predict_proba(X)[:, 1]
        predictions = self.model.predict(X)
        
        return predictions, probabilities


if __name__ == '__main__':
    # Example usage
    inference = ModelInference()
    
    # Load model and preprocessors
    if inference.load_model_and_preprocessors(model_stage="Production"):
        # Create sample data
        sample_data = {
            'customerID': ['TEST-001'],
            'gender': ['Female'],
            'SeniorCitizen': [0],
            'Partner': ['Yes'],
            'Dependents': ['No'],
            'tenure': [12],
            'PhoneService': ['Yes'],
            'MultipleLines': ['No'],
            'InternetService': ['Fiber optic'],
            'OnlineSecurity': ['No'],
            'OnlineBackup': ['Yes'],
            'DeviceProtection': ['No'],
            'TechSupport': ['No'],
            'StreamingTV': ['Yes'],
            'StreamingMovies': ['No'],
            'Contract': ['Month-to-month'],
            'PaperlessBilling': ['Yes'],
            'PaymentMethod': ['Electronic check'],
            'MonthlyCharges': [70.35],
            'TotalCharges': [840.20]
        }
        
        df = pd.DataFrame(sample_data)
        
        # Make prediction
        predictions, probabilities = inference.predict(df)
        
        print(f"\nPrediction Results:")


