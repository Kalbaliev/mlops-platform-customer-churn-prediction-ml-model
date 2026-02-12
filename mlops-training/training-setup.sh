#!/bin/bash
set -e

echo "ML Training Setup"

# Check PostgreSQL
if ! docker ps | grep -q mlops_postgres; then
    echo "Error: PostgreSQL not running"
    exit 1
fi
echo "PostgreSQL: OK"

# Check MLflow
if ! docker ps | grep -q mlops_mlflow; then
    echo "Error: MLflow not running"
    exit 1
fi
echo "MLflow: OK"

# Check MinIO
if ! docker ps | grep -q mlops_minio; then
    echo "Error: MinIO not running"
    exit 1
fi
echo "MinIO: OK"

# Initialize database
echo "Initializing database..."
docker exec -i mlops_postgres psql -U mlops_user -d postgres < scripts/init_churn_db.sql

# Load data
echo "Loading data..."
.venv/bin/python scripts/load_data.py

echo ""
echo "Setup completed"
echo ""
echo "To run training with proper S3 configuration:"
echo "  export MLFLOW_S3_ENDPOINT_URL=http://localhost:9000"
echo "  export AWS_ACCESS_KEY_ID=mlops_key"
echo "  export AWS_SECRET_ACCESS_KEY=mlops_secret"
echo "  .venv/bin/python src/training.py"
echo ""
echo "Or simply run:"
echo "  .venv/bin/python src/training.py"
echo "(Environment variables will be set automatically)"
