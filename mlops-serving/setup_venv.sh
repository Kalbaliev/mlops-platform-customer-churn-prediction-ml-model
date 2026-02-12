#!/bin/bash
# Setup virtual environment with uv for Python 3.11

set -e

echo "=========================================="
echo "Setting up Virtual Environment"
echo "=========================================="

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "Error: uv is not installed"
    echo "Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Remove old venv if exists
if [ -d ".venv" ]; then
    echo "Removing old virtual environment..."
    rm -rf .venv
fi

# Create virtual environment with Python 3.11
echo ""
echo "Creating virtual environment with Python 3.11..."
uv venv --python 3.11.13 .venv --clear

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source .venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
python -m ensurepip
./.venv/bin/python -m pip install --upgrade pip

# Install requirements
echo ""
echo "Installing requirements..."
./.venv/bin/python -m pip install -r requirements.txt 

echo ""
echo "=========================================="
echo "Virtual Environment Setup Complete!"
echo "=========================================="
echo ""
echo "To activate the environment:"
echo "  source .venv/bin/activate"
echo ""
echo "Python version:"
python --version
echo ""
echo "Installed packages:"
pip list | head -20
