#!/bin/bash

# Radiology Summarizer - Quick Start Script
# This script helps you get up and running quickly

set -e  # Exit on error

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║     Radiology Summarizer - Quick Start Setup             ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed. Please install Python 3.10 or higher.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python 3 found${NC}"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo ""
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${YELLOW}⚠ Virtual environment already exists${NC}"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate || . venv/Scripts/activate
echo -e "${GREEN}✓ Virtual environment activated${NC}"

# Install requirements
echo ""
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo -e "${GREEN}✓ Dependencies installed${NC}"

# Check for .env file
if [ ! -f ".env" ]; then
    echo ""
    echo -e "${YELLOW}⚠ .env file not found${NC}"
    echo "Creating .env from template..."
    cp .env.example .env
    echo -e "${GREEN}✓ .env file created${NC}"
    echo ""
    echo -e "${YELLOW}⚠ IMPORTANT: Edit .env and add your API keys!${NC}"
    echo "You need:"
    echo "  - GEMINI_API_KEY (from https://makersuite.google.com)"
    echo "  - ELEVENLABS_API_KEY (from https://elevenlabs.io)"
    echo "  - DATADOG_API_KEY (from https://app.datadoghq.com)"
    echo "  - DATADOG_APP_KEY (from https://app.datadoghq.com)"
    echo ""
    read -p "Press Enter after you've added your API keys to .env..."
else
    echo -e "${GREEN}✓ .env file found${NC}"
fi

# Run tests
echo ""
echo "Running component tests..."
python test_components.py

if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}╔═══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║              Setup Complete! 🎉                           ║${NC}"
    echo -e "${GREEN}╚═══════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Run the app: streamlit run app.py"
    echo "2. Setup Datadog dashboard: python setup_datadog.py"
    echo "3. Deploy to Cloud: See SETUP.md for deployment instructions"
    echo ""
    echo "To run the app now, execute:"
    echo "  streamlit run app.py"
else
    echo ""
    echo -e "${RED}╔═══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${RED}║              Tests Failed ❌                              ║${NC}"
    echo -e "${RED}╚═══════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo "Please fix the errors above before running the app."
    echo "Common issues:"
    echo "  - API keys not set correctly in .env"
    echo "  - Network connectivity issues"
    echo "  - API service outages"
fi
