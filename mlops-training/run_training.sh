#!/bin/bash

# ========================================
# ML Training Runner Script
# ========================================
# This script sets up the environment and runs training

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}ML Training Pipeline${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo -e "${YELLOW}Virtual environment not found. Run setup_venv.sh first.${NC}"
    exit 1
fi

# Set environment variables for MinIO/S3
echo -e "${GREEN}Setting up environment variables...${NC}"
export MLFLOW_S3_ENDPOINT_URL=http://localhost:9000
export AWS_ACCESS_KEY_ID=mlops_key
export AWS_SECRET_ACCESS_KEY=mlops_secret

echo "  MLFLOW_S3_ENDPOINT_URL: $MLFLOW_S3_ENDPOINT_URL"
echo "  AWS_ACCESS_KEY_ID: $AWS_ACCESS_KEY_ID"
echo ""

# Check if services are running
echo -e "${GREEN}Checking services...${NC}"

if ! docker ps | grep -q mlops_postgres; then
    echo -e "${YELLOW}Warning: PostgreSQL not running${NC}"
    echo "Start infrastructure: cd ../mlops-infra && ./scripts/setup.sh"
    exit 1
fi
echo "  PostgreSQL: OK"

if ! docker ps | grep -q mlops_mlflow; then
    echo -e "${YELLOW}Warning: MLflow not running${NC}"
    exit 1
fi
echo "  MLflow: OK"

if ! docker ps | grep -q mlops_minio; then
    echo -e "${YELLOW}Warning: MinIO not running${NC}"
    exit 1
fi
echo "  MinIO: OK"

echo ""
echo -e "${GREEN}Starting training...${NC}"
echo ""

# Run training
.venv/bin/python src/training.py

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Training completed!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "View results at: http://localhost:5001"
