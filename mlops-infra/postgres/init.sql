-- MLOps Project Database Initialization Script
-- This script runs automatically when PostgreSQL container starts for the first time

-- ========================================
-- Gitea Database and User
-- ========================================
CREATE DATABASE gitea;
CREATE USER gitea_user WITH PASSWORD 'gitea2024';
GRANT ALL PRIVILEGES ON DATABASE gitea TO gitea_user;

-- Switch to gitea database and grant schema privileges
\c gitea
GRANT ALL ON SCHEMA public TO gitea_user;
ALTER DATABASE gitea OWNER TO gitea_user;

-- ========================================
-- MLflow Database
-- ========================================
-- MLflow database is already created as POSTGRES_DB in docker-compose
-- Just ensure the main user has proper permissions
\c mlflow
GRANT ALL ON SCHEMA public TO mlops_user;



-- ========================================
-- Display created databases
-- ========================================
\c postgres
\l
