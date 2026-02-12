#!/bin/bash

# ========================================
# SSH Key Setup Script
# ========================================
# This script configures SSH access from Jenkins to Test/Prod servers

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
print_info "Starting SSH setup..."
echo ""

# Check if containers are running
if ! docker ps | grep -q mlops_jenkins; then
    print_error "Jenkins container is not running. Please run setup.sh first."
    exit 1
fi

if ! docker ps | grep -q test_server; then
    print_error "Test server container is not running. Please run setup.sh first."
    exit 1
fi

if ! docker ps | grep -q prod_server; then
    print_error "Prod server container is not running. Please run setup.sh first."
    exit 1
fi

print_success "All required containers are running"
echo ""

# ========================================
# Generate SSH Key in Jenkins Container
# ========================================
print_info "Generating SSH key pair in Jenkins container..."

# Check if key already exists
if docker exec mlops_jenkins test -f /var/jenkins_home/.ssh/id_rsa; then
    print_info "SSH key already exists in Jenkins - using existing key"
fi

# Generate new key if it doesn't exist
if ! docker exec mlops_jenkins test -f /var/jenkins_home/.ssh/id_rsa; then
    docker exec -u jenkins mlops_jenkins ssh-keygen -t rsa -b 4096 -f /var/jenkins_home/.ssh/id_rsa -N "" -C "jenkins@mlops"
    print_success "SSH key pair generated"
else
    print_success "Using existing SSH key pair"
fi

# Fix ownership of SSH keys to jenkins user
docker exec mlops_jenkins chown -R jenkins:jenkins /var/jenkins_home/.ssh
docker exec mlops_jenkins chmod 700 /var/jenkins_home/.ssh
docker exec mlops_jenkins chmod 600 /var/jenkins_home/.ssh/id_rsa
docker exec mlops_jenkins chmod 644 /var/jenkins_home/.ssh/id_rsa.pub

# Get the public key
print_info "Retrieving public key..."
PUBLIC_KEY=$(docker exec mlops_jenkins cat /var/jenkins_home/.ssh/id_rsa.pub)
print_success "Public key retrieved"
echo ""

# ========================================
# Configure Test Server
# ========================================
print_info "Configuring SSH access to Test server..."

# Wait for SSH service to be ready
print_info "Waiting for Test server SSH to be ready..."
sleep 5

# Add public key to test server
docker exec test_server bash -c "mkdir -p /home/test_user/.ssh && chmod 700 /home/test_user/.ssh"
docker exec test_server bash -c "echo '$PUBLIC_KEY' >> /home/test_user/.ssh/authorized_keys"
docker exec test_server bash -c "chmod 600 /home/test_user/.ssh/authorized_keys"
docker exec test_server bash -c "chown -R test_user:test_user /home/test_user/.ssh"

print_success "SSH key added to Test server"

# Test SSH connection
print_info "Testing SSH connection to Test server..."
docker exec -u jenkins mlops_jenkins bash -c "ssh-keyscan -H 172.28.0.8 >> /var/jenkins_home/.ssh/known_hosts 2>/dev/null"
if docker exec -u jenkins mlops_jenkins ssh -o StrictHostKeyChecking=no -o BatchMode=yes test_user@172.28.0.8 "echo 'SSH test successful'" 2>/dev/null; then
    print_success "SSH connection to Test server verified"
else
    print_warning "SSH connection test failed, but key is configured. Try manually: docker exec -u jenkins mlops_jenkins ssh test_user@172.28.0.8"
fi
echo ""

# ========================================
# Configure Prod Server
# ========================================
print_info "Configuring SSH access to Prod server..."

# Wait for SSH service to be ready
print_info "Waiting for Prod server SSH to be ready..."
sleep 5

# Add public key to prod server
docker exec prod_server bash -c "mkdir -p /home/prod_user/.ssh && chmod 700 /home/prod_user/.ssh"
docker exec prod_server bash -c "echo '$PUBLIC_KEY' >> /home/prod_user/.ssh/authorized_keys"
docker exec prod_server bash -c "chmod 600 /home/prod_user/.ssh/authorized_keys"
docker exec prod_server bash -c "chown -R prod_user:prod_user /home/prod_user/.ssh"

print_success "SSH key added to Prod server"

# Test SSH connection
print_info "Testing SSH connection to Prod server..."
docker exec -u jenkins mlops_jenkins bash -c "ssh-keyscan -H 172.28.0.7 >> /var/jenkins_home/.ssh/known_hosts 2>/dev/null"
if docker exec -u jenkins mlops_jenkins ssh -o StrictHostKeyChecking=no -o BatchMode=yes prod_user@172.28.0.7 "echo 'SSH test successful'" 2>/dev/null; then
    print_success "SSH connection to Prod server verified"
else
    print_warning "SSH connection test failed, but key is configured. Try manually: docker exec -u jenkins mlops_jenkins ssh prod_user@172.28.0.7"
fi
echo ""

# ========================================
# Display Connection Information
# ========================================
print_info "=========================================="
print_info "SSH Configuration Summary"
print_info "=========================================="
echo ""

print_info "From Jenkins container, you can now SSH to:"
echo "  - Test Server: ssh test_user@172.28.0.8"
echo "  - Prod Server: ssh prod_user@172.28.0.7"
echo ""

print_info "From host machine, you can SSH using ports:"
echo "  - Test Server: ssh test_user@localhost -p 2223 (password: test2024)"
echo "  - Prod Server: ssh prod_user@localhost -p 2222 (password: prod2024)"
echo ""

print_info "To test from Jenkins container:"
echo "  docker exec -it -u jenkins mlops_jenkins bash"
echo "  ssh test_user@172.28.0.8"
echo ""

print_success "SSH setup completed successfully!"
echo ""
