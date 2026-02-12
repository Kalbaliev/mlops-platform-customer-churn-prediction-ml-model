#!/bin/bash

set -e

echo "Starting MLOps Serving API..."

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Virtual environment not found!"
    echo "Please run: ./setup_venv.sh"
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
source .venv/bin/activate

# Set MLflow S3 environment variables (for MinIO)
export MLFLOW_S3_ENDPOINT_URL=http://localhost:9000
export AWS_ACCESS_KEY_ID=mlops_key
export AWS_SECRET_ACCESS_KEY=mlops_secret

# Start server
echo "Starting FastAPI server..."
cd src

# Find available port
PORT=8000
while lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null ; do
    echo "Port $PORT is already in use!"
    PORT=$((PORT + 1))
done

echo "✓ Using port $PORT"
echo "API will be available at: http://localhost:$PORT"
echo "API docs at: http://localhost:$PORT/docs"
echo ""
uvicorn main:app --host 0.0.0.0 --port $PORT --reload
