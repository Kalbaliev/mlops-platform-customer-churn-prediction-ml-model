#!/bin/bash

# ========================================
# Gitea Users Creation Script
# ========================================
# This script creates additional Gitea users

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

# ========================================
# Check Prerequisites
# ========================================
print_info "Starting Gitea user creation..."
echo ""

# Check if Gitea container is running
if ! docker ps | grep -q mlops_gitea; then
    print_error "Gitea container is not running. Please run setup.sh first."
    exit 1
fi

print_success "Gitea container is running"
echo ""

# Wait for Gitea to be fully ready
print_info "Waiting for Gitea to be fully initialized..."
sleep 5

# ========================================
# Create User: ali_kalbaliyev
# ========================================
print_info "Creating user: ali_kalbaliyev"

docker exec -u git mlops_gitea gitea admin user create \
  --username ali_kalbaliyev \
  --password Ali2024! \
  --email ali.kalbaliyev@mlops.local \
  --admin=true \
  --must-change-password=false 2>/dev/null

if [ $? -eq 0 ]; then
    print_success "User 'ali_kalbaliyev' created successfully"
    echo "  Username: ali_kalbaliyev"
    echo "  Password: Ali2024!"
    echo "  Email: ali.kalbaliyev@mlops.local"
else
    print_warning "User 'ali_kalbaliyev' may already exist or creation failed"
fi
echo ""

# ========================================
# Create User: bakhtiyar_valijanov
# ========================================
print_info "Creating user: bakhtiyar_valijanov"

docker exec -u git mlops_gitea gitea admin user create \
  --username bakhtiyar_valijanov \
  --password Bakhtiyar2024! \
  --email bakhtiyar.valijanov@mlops.local \
  --admin=false \
  --must-change-password=false 2>/dev/null

if [ $? -eq 0 ]; then
    print_success "User 'bakhtiyar_valijanov' created successfully"
    echo "  Username: bakhtiyar_valijanov"
    echo "  Password: Bakhtiyar2024!"
    echo "  Email: bakhtiyar.valijanov@mlops.local"
else
    print_warning "User 'bakhtiyar_valijanov' may already exist or creation failed"
fi
echo ""

# ========================================
# Display Summary
# ========================================
print_info "=========================================="
print_info "Gitea Users Summary"
print_info "=========================================="
echo ""

print_info "Access Gitea: http://localhost:3000"
echo ""

print_info "Created Users:"
echo "  1. ali_kalbaliyev / Ali2024!"
echo "  2. bakhtiyar_valijanov / Bakhtiyar2024!"
echo ""

print_info "Users can now:"
echo "  - Login to Gitea"
echo "  - Create repositories"
echo "  - Clone/push code"
echo "  - Collaborate on projects"
echo ""

print_success "User creation completed!"
echo ""
