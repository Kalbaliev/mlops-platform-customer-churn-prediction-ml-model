"""
Data Preparation Module
"""
import pandas as pd
import psycopg2
from sqlalchemy import create_engine, text
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from pathlib import Path
import pickle
from config_loader import load_config_with_env


class DataPreparation:
    
    def __init__(self, config_path=None):
        if config_path is None:
            config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
        
        self.config = load_config_with_env(config_path)
        
        self.label_encoders = {}
        self.scaler = StandardScaler()
        self.feature_columns = None
        
    def load_data_from_postgres(self):
        
        db_config = self.config['database']
        
        # Use SQLAlchemy engine with connection
        connection_string = f"postgresql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['database']}"
        engine = create_engine(connection_string)
        
        # Wrap query in text() for SQLAlchemy 2.0 compatibility
        query = text(f"SELECT * FROM {db_config['table']}")
        
        # Use connection context for SQLAlchemy 2.0 compatibility
        with engine.connect() as conn:
            df = pd.read_sql(query, conn)
        
        engine.dispose()
        
        print(f"Loaded {len(df)} records from database")
        return df
    
    def preprocess_data(self, df):
        # Drop irrelevant columns
        df = df.drop(['customer_id', 'created_at'], axis=1, errors='ignore')
        
        # Handle missing values
        if df['total_charges'].dtype == 'object':
            df['total_charges'] = pd.to_numeric(df['total_charges'], errors='coerce')
        df['total_charges'] = df['total_charges'].fillna(0)
        
        # Get feature lists
        categorical_features = self.config['features']['categorical']
        numerical_features = self.config['features']['numerical']
        target_col = self.config['features']['target']
        
        # Encode target
        df[target_col] = df[target_col].map({'Yes': 1, 'No': 0})
        
        # Encode categorical features
        for col in categorical_features:
            if col in df.columns:
                le = LabelEncoder()
                df[col] = le.fit_transform(df[col].astype(str))
                self.label_encoders[col] = le
        
        # Separate features and target
        X = df[categorical_features + numerical_features].copy()
        y = df[target_col]
        
        # Scale numerical features using .loc to avoid SettingWithCopyWarning
        X.loc[:, numerical_features] = self.scaler.fit_transform(X[numerical_features])
        
        self.feature_columns = X.columns.tolist()
        
        return X, y
    
    def split_data(self, X, y):
        test_size = self.config['model']['test_size']
        random_state = self.config['model']['random_state']
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, 
            test_size=test_size, 
            random_state=random_state,
            stratify=y
        )
        
        print(f"Train: {len(X_train)}, Test: {len(X_test)}")
        return X_train, X_test, y_train, y_test
    
    def prepare(self):
        print("Data preparation started")
        
        # Load data
        df = self.load_data_from_postgres()
        
        # Preprocess
        X, y = self.preprocess_data(df)
        
        # Split
        X_train, X_test, y_train, y_test = self.split_data(X, y)
        
        print("Data preparation completed")
        return X_train, X_test, y_train, y_test
    
    def save_preprocessors(self, output_dir):
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        with open(output_dir / 'label_encoders.pkl', 'wb') as f:
            pickle.dump(self.label_encoders, f)
        
        with open(output_dir / 'scaler.pkl', 'wb') as f:
            pickle.dump(self.scaler, f)
        
        with open(output_dir / 'feature_columns.pkl', 'wb') as f:
            pickle.dump(self.feature_columns, f)


if __name__ == '__main__':
    prep = DataPreparation()
    X_train, X_test, y_train, y_test = prep.prepare()
    print(f"X_train shape: {X_train.shape}")
    print(f"X_test shape: {X_test.shape}")
