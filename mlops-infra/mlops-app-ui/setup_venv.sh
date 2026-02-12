#!/bin/bash

echo "Setting up virtual environment for Churn Predictor App..."

# Create virtual environment
python3 -m venv venv

# Activate and install dependencies
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "Setup complete!"
echo ""
echo "To run the Churn Predictor App:"
echo "  ./run.sh"
echo ""
