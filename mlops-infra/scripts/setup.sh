#!/bin/bash

# ========================================
# MLOps Project Setup Script
# ========================================
# This script initializes the entire MLOps infrastructure
# Run this after creating .env file

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored messages
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# ========================================
# Pre-flight Checks
# ========================================
print_info "Starting MLOps Project Setup..."
echo ""

# Check Docker
if ! command_exists docker; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi
print_success "Docker is installed"

# Check Docker Compose
if ! command_exists docker-compose && ! docker compose version >/dev/null 2>&1; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi
print_success "Docker Compose is installed"

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_error ".env file not found. Please create .env file first."
    exit 1
fi
print_success ".env file found"

# Check if Docker daemon is running
if ! docker info >/dev/null 2>&1; then
    print_error "Docker daemon is not running. Please start Docker."
    exit 1
fi
print_success "Docker daemon is running"

echo ""
print_info "All pre-flight checks passed!"
echo ""

# ========================================
# Check existing installation
# ========================================
print_info "Checking for existing containers..."
if docker ps -a | grep -q "mlops_"; then
    print_warning "Found existing MLOps containers."
    read -p "Do you want to remove them? This will preserve volumes (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Stopping and removing containers (keeping volumes)..."
        docker-compose down 2>/dev/null || true
        print_success "Containers removed, volumes preserved"
    else
        print_info "Keeping existing containers. Will restart services."
    fi
fi
echo ""

# ========================================
# Build Docker Images
# ========================================
print_info "Building custom Docker images..."
echo ""

print_info "Building Jenkins image with Ansible and kubectl..."
docker-compose build jenkins
print_success "Jenkins image built"

print_info "Building MLflow image..."
docker-compose build mlflow
print_success "MLflow image built"

print_info "Building Test server image..."
docker-compose build test
print_success "Test server image built"

print_info "Building Prod server image..."
docker-compose build prod
print_success "Prod server image built"

print_info "Building MLOps App UI..."
docker-compose build mlops-app-ui
print_success "MLOps App UI built"

print_info "Building MLOps Platform UI..."
docker-compose build mlops-platform-ui
print_success "MLOps Platform UI built"

echo ""
print_success "All images built successfully!"
echo ""

# ========================================
# Start Infrastructure Services
# ========================================
print_info "Starting infrastructure services..."
echo ""

# Start PostgreSQL first
print_info "Starting PostgreSQL database..."
docker-compose up -d postgres
sleep 10

# Wait for PostgreSQL to be healthy
print_info "Waiting for PostgreSQL to be ready..."
until docker exec mlops_postgres pg_isready -U mlops_user -d mlflow >/dev/null 2>&1; do
    echo -n "."
    sleep 2
done
echo ""
print_success "PostgreSQL is ready"

# Start MinIO
print_info "Starting MinIO object storage..."
docker-compose up -d minio
sleep 5

# Wait for MinIO to be healthy
print_info "Waiting for MinIO to be ready..."
until docker exec mlops_minio curl -f http://localhost:9000/minio/health/live >/dev/null 2>&1; do
    echo -n "."
    sleep 2
done
echo ""
print_success "MinIO is ready"

# Create MinIO bucket
print_info "Creating MLflow artifacts bucket..."
docker-compose up mc
print_success "MinIO bucket created"

# Start MLflow
print_info "Starting MLflow server..."
docker-compose up -d mlflow
sleep 10
print_success "MLflow is starting"

# Start Gitea
print_info "Starting Gitea Git server..."
docker-compose up -d gitea
sleep 10
print_success "Gitea is starting"

# Start pgAdmin
print_info "Starting pgAdmin..."
docker-compose up -d pgadmin
sleep 5
print_success "pgAdmin is starting"

# Start Docker Registry
print_info "Starting Docker Registry..."
docker-compose up -d registry
sleep 5
print_success "Docker Registry is starting"

# Start Registry UI
print_info "Starting Registry UI..."
docker-compose up -d registry-ui
sleep 5
print_success "Registry UI is starting"

# Start Jenkins
print_info "Starting Jenkins CI/CD server..."
docker-compose up -d jenkins
sleep 15
print_success "Jenkins is starting"

# Start Test and Prod servers
print_info "Starting Test environment server..."
docker-compose up -d test
sleep 10
print_success "Test server is starting"

print_info "Starting Prod environment server..."
docker-compose up -d prod
sleep 10
print_success "Prod server is starting"

print_info "Starting MLOps App UI..."
docker-compose up -d mlops-app-ui
sleep 5
print_success "MLOps App UI is starting"

print_info "Starting MLOps Platform UI..."
docker-compose up -d mlops-platform-ui
sleep 5
print_success "MLOps Platform UI is starting"

echo ""
print_success "All services started successfully!"
echo ""

# ========================================
# Display Service URLs and Credentials
# ========================================
print_info "=========================================="
print_info "Service URLs and Access Information"
print_info "=========================================="
echo ""

print_info "Management Services:"
echo "  - Jenkins:       http://localhost:8080"
echo "  - Gitea:         http://localhost:3000"
echo "  - Registry UI:   http://localhost:8090"
echo "  - Registry API:  http://localhost:5002"
echo "  - MLflow:        http://localhost:5001"
echo "  - MinIO Console: http://localhost:9001"
echo "  - pgAdmin:       http://localhost:5050"
echo ""

print_info "UI Applications:"
echo "  - MLOps App UI:      http://localhost:3001"
echo "  - MLOps Platform UI: http://localhost:3002"
echo ""

print_info "Environment Servers (SSH):"
echo "  - Test Server:   ssh test_user@localhost -p 2223"
echo "  - Prod Server:   ssh prod_user@localhost -p 2222"
echo ""

print_info "Default Credentials:"
echo "  - pgAdmin:       admin@example.com / admin2024"
echo "  - MinIO:         mlops_key / mlops_secret"
echo "  - Registry:      No authentication (local only)"
echo "  - Test Server:   test_user / test2024"
echo "  - Prod Server:   prod_user / prod2024"
echo ""

print_warning "Jenkins Initial Admin Password:"
print_info "Run this command to get Jenkins initial password:"
echo "  docker exec mlops_jenkins cat /var/jenkins_home/secrets/initialAdminPassword"
echo ""


print_success "Setup completed successfully!"
print_info "Check service health: docker-compose ps"
print_info "View logs: docker-compose logs -f [service_name]"
echo ""
