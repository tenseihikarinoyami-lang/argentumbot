#!/bin/bash
################################################################################
# ARGENTUM Trading Bot - Universal Launcher (Linux/Mac)
# Runs ARGENTUM across all Linux and macOS platforms
################################################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script info
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo -e "${BLUE}================================================================================${NC}"
echo -e "${BLUE}ARGENTUM - Professional Trading Bot - Universal Launcher${NC}"
echo -e "${BLUE}================================================================================${NC}"
echo ""

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check Python version
check_python() {
    if ! command_exists python3; then
        echo -e "${RED}[ERROR] Python 3 is not installed${NC}"
        echo "Install Python 3.11+ from https://www.python.org/downloads/"
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    echo -e "${GREEN}[OK] Python $PYTHON_VERSION found${NC}"
}

# Function to check and create virtual environment
setup_venv() {
    if [ ! -d "$PROJECT_ROOT/venv" ]; then
        echo -e "${YELLOW}[INFO] Creating virtual environment...${NC}"
        python3 -m venv "$PROJECT_ROOT/venv"
        echo -e "${GREEN}[OK] Virtual environment created${NC}"
    fi
    
    # Activate virtual environment
    source "$PROJECT_ROOT/venv/bin/activate"
    echo -e "${GREEN}[OK] Virtual environment activated${NC}"
}

# Function to install dependencies
install_dependencies() {
    echo -e "${YELLOW}[INFO] Installing/updating dependencies...${NC}"
    
    # Upgrade pip
    python3 -m pip install --quiet --upgrade pip setuptools wheel
    
    # Install requirements
    if [ -f "$PROJECT_ROOT/requirements.txt" ]; then
        python3 -m pip install --quiet -r "$PROJECT_ROOT/requirements.txt"
        echo -e "${GREEN}[OK] Dependencies installed${NC}"
    else
        echo -e "${RED}[ERROR] requirements.txt not found${NC}"
        exit 1
    fi
}

# Function to verify integration
verify_integration() {
    echo -e "${YELLOW}[INFO] Verifying system integration...${NC}"
    
    if python3 "$PROJECT_ROOT/quick_integration_check.py" > /dev/null 2>&1; then
        echo -e "${GREEN}[OK] All modules integrated correctly${NC}"
    else
        echo -e "${RED}[ERROR] Integration check failed${NC}"
        exit 1
    fi
}

# Function to check if port is available
check_port() {
    PORT=5000
    if command_exists lsof; then
        if lsof -i :$PORT >/dev/null 2>&1; then
            echo -e "${YELLOW}[WARNING] Port $PORT is already in use${NC}"
            read -p "Continue anyway? (y/n) " -n 1 -r
            echo ""
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                exit 1
            fi
        fi
    fi
}

# Function to display final instructions
show_instructions() {
    echo ""
    echo -e "${GREEN}================================================================================${NC}"
    echo -e "${GREEN}ARGENTUM READY TO START${NC}"
    echo -e "${GREEN}================================================================================${NC}"
    echo ""
    echo -e "Dashboard URL:  ${BLUE}http://localhost:5000${NC}"
    echo -e "Bot Status:     ${GREEN}READY${NC}"
    echo -e "Mode:           MONITOR (default)"
    echo ""
    echo -e "${YELLOW}Press CTRL+C to stop the bot${NC}"
    echo ""
}

# Main execution
main() {
    cd "$PROJECT_ROOT"
    
    # Run checks
    check_python
    setup_venv
    install_dependencies
    verify_integration
    check_port
    
    show_instructions
    
    # Start the bot
    echo -e "${YELLOW}[INFO] Starting ARGENTUM...${NC}"
    echo ""
    
    python3 run_argentum.py
}

# Run main function
main "$@"
