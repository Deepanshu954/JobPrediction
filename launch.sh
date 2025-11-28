#!/bin/bash

# JobFinder - Launch Script
# This script sets up and launches the JobFinder application

echo "=========================================="
echo "    JobFinder - AI Job Recommendation     "
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Python 3 is installed
echo -e "${YELLOW}Checking Python installation...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed. Please install Python 3.7 or higher.${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version)
echo -e "${GREEN}Found: $PYTHON_VERSION${NC}"

# Check if pip is installed
echo -e "${YELLOW}Checking pip installation...${NC}"
if ! command -v pip3 &> /dev/null; then
    echo -e "${RED}Error: pip3 is not installed. Please install pip.${NC}"
    exit 1
fi

echo -e "${GREEN}pip3 is installed${NC}"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo -e "${RED}Error: Failed to create virtual environment${NC}"
        exit 1
    fi
    echo -e "${GREEN}Virtual environment created${NC}"
else
    echo -e "${GREEN}Virtual environment already exists${NC}"
fi

# Activate virtual environment
echo -e "${YELLOW}Activating virtual environment...${NC}"
source venv/bin/activate
if [ $? -ne 0 ]; then
    echo -e "${RED}Error: Failed to activate virtual environment${NC}"
    exit 1
fi

# Check if .env exists, if not copy from .env.example
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        echo -e "${YELLOW}Creating .env from .env.example...${NC}"
        cp .env.example .env
        echo -e "${GREEN}.env created. Please update it with your database credentials if needed.${NC}"
    else
        echo -e "${YELLOW}Warning: .env.example not found. Creating empty .env...${NC}"
        touch .env
    fi
fi

# Check if requirements.txt exists
if [ ! -f "requirements.txt" ]; then
    echo -e "${RED}Error: requirements.txt not found${NC}"
    exit 1
fi

# Install/upgrade dependencies
echo -e "${YELLOW}Installing/updating dependencies...${NC}"
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo -e "${RED}Error: Failed to install dependencies${NC}"
    exit 1
fi
echo -e "${GREEN}Dependencies installed successfully${NC}"

# Check if app.py exists
if [ ! -f "app.py" ]; then
    echo -e "${RED}Error: app.py not found${NC}"
    exit 1
fi

echo ""
echo -e "${GREEN}=========================================="
echo "   Setup Complete! Starting Flask App..."
echo -e "==========================================${NC}"
echo ""

# Check if port 5000 is in use (common on macOS due to AirPlay Receiver)
if lsof -ti:5000 > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Port 5000 is already in use.${NC}"
    echo -e "${YELLOW}   This is common on macOS due to AirPlay Receiver.${NC}"
    echo -e "${YELLOW}   The application will use port 5001 instead.${NC}"
    echo ""
    export PORT=5001
else
    export PORT=5000
fi

echo -e "${YELLOW}Application will be available at:${NC}"
echo -e "${GREEN}   http://localhost:${PORT}${NC}"
echo -e "${GREEN}   http://127.0.0.1:${PORT}${NC}"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop the server${NC}"
echo ""

# Run the Flask application
echo -e "${GREEN}Starting Flask application on port $PORT...${NC}"
python3 app.py

