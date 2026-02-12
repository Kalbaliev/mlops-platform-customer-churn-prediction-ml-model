"""
Simple script to load CSV data to PostgreSQL
"""
import pandas as pd
import psycopg2
from pathlib import Path


def load_csv_to_postgres(csv_path, db_config):
    """Load CSV data to PostgreSQL table"""
    
    # Read CSV
    df = pd.read_csv(csv_path)
    
    # Column mapping
    df.columns = [
        'customer_id', 'gender', 'senior_citizen', 'partner', 'dependents',
        'tenure', 'phone_service', 'multiple_lines', 'internet_service',
        'online_security', 'online_backup', 'device_protection',
        'tech_support', 'streaming_tv', 'streaming_movies',
        'contract', 'paperless_billing', 'payment_method',
        'monthly_charges', 'total_charges', 'churn'
    ]
    
    # Clean total_charges
    df['total_charges'] = pd.to_numeric(df['total_charges'], errors='coerce').fillna(0)
    
    # Connect to database
    conn = psycopg2.connect(**db_config)
    cursor = conn.cursor()
    
    # Clear existing data
    cursor.execute("DELETE FROM churn_data")
    
    # Insert data
    for _, row in df.iterrows():
        cursor.execute("""
            INSERT INTO churn_data (
                customer_id, gender, senior_citizen, partner, dependents,
                tenure, phone_service, multiple_lines, internet_service,
                online_security, online_backup, device_protection,
                tech_support, streaming_tv, streaming_movies,
                contract, paperless_billing, payment_method,
                monthly_charges, total_charges, churn
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                      %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, tuple(row))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    return len(df)


if __name__ == '__main__':
    # Load training data (5K records) for setup
    csv_path = Path(__file__).parent.parent / 'data' / 'raw_data_train.csv'
    
    db_config = {
        'host': 'localhost',
        'port': 5432,
        'database': 'churn_db',
        'user': 'mlops_user',
        'password': 'mlops2024'
    }
    
    print("="*60)
    print("Loading Training Data to Database")
    print("="*60)
    print(f"\nSource: {csv_path.name}")
    print("This will OVERWRITE existing data in churn_db")
    
    count = load_csv_to_postgres(csv_path, db_config)
    
    print(f"\n✓ Successfully loaded {count} records to churn_db")
    print("="*60)
