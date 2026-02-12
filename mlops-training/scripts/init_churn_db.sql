-- Churn Database Initialization Script
-- Run this to create churn database and tables
CREATE DATABASE churn_db;
-- Connect to churn_db
\c churn_db

-- Create churn_data table
CREATE TABLE IF NOT EXISTS churn_data (
    customer_id VARCHAR(50) PRIMARY KEY,
    gender VARCHAR(10),
    senior_citizen INTEGER,
    partner VARCHAR(3),
    dependents VARCHAR(3),
    tenure INTEGER,
    phone_service VARCHAR(3),
    multiple_lines VARCHAR(20),
    internet_service VARCHAR(20),
    online_security VARCHAR(20),
    online_backup VARCHAR(20),
    device_protection VARCHAR(20),
    tech_support VARCHAR(20),
    streaming_tv VARCHAR(20),
    streaming_movies VARCHAR(20),
    contract VARCHAR(20),
    paperless_billing VARCHAR(3),
    payment_method VARCHAR(50),
    monthly_charges DECIMAL(10,2),
    total_charges DECIMAL(10,2),
    churn VARCHAR(3),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Grant permissions to mlops_user
GRANT ALL PRIVILEGES ON DATABASE churn_db TO mlops_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO mlops_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO mlops_user;
