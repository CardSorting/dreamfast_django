#!/bin/bash

# DreamFast Django - Celery Auto-Start Installation Script
# ========================================================
# This script helps you install and configure Celery auto-start functionality

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
USER_NAME=$(whoami)
OS_TYPE=$(uname -s)

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

show_help() {
    cat << EOF
DreamFast Django - Celery Auto-Start Installation Script

Usage: $0 [OPTIONS]

OPTIONS:
    --django-only        Install only Django management command
    --bash-only          Install only bash script
    --systemd           Install systemd service (Linux only)
    --launchd           Install launchd service (macOS only)
    --all               Install all available options (default)
    --help              Show this help message

EXAMPLES:
    $0                  # Install all available options
    $0 --django-only    # Install only Django management command
    $0 --systemd        # Install systemd service on Linux
    $0 --launchd        # Install launchd service on macOS

EOF
}

check_requirements() {
    log_info "Checking requirements..."
    
    # Check if we're in the right directory
    if [[ ! -f "${PROJECT_DIR}/manage.py" ]]; then
        log_error "manage.py not found. Please run this script from the project directory."
        exit 1
    fi
    
    # Check if Python is available
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 is not installed or not in PATH."
        exit 1
    fi
    
    # Check if Django is available
    if ! python3 -c "import django" 2>/dev/null; then
        log_error "Django is not installed. Please install it first."
        exit 1
    fi
    
    # Check if Celery is available
    if ! python3 -c "import celery" 2>/dev/null; then
        log_error "Celery is not installed. Please install it first."
        exit 1
    fi
    
    log_success "Requirements check passed"
}

install_django_command() {
    log_info "Installing Django management command..."
    
    # The command is already in place, just verify it works
    if python3 manage.py start_celery_workers --help > /dev/null 2>&1; then
        log_success "Django management command is ready!"
        log_info "Usage: python manage.py start_celery_workers --help"
    else
        log_error "Django management command failed to load"
        exit 1
    fi
}

install_bash_script() {
    log_info "Installing bash script..."
    
    # Make script executable
    chmod +x "${SCRIPT_DIR}/start_celery.sh"
    
    # Test script
    if "${SCRIPT_DIR}/start_celery.sh" --help > /dev/null 2>&1; then
        log_success "Bash script is ready!"
        log_info "Usage: ${SCRIPT_DIR}/start_celery.sh --help"
    else
        log_error "Bash script failed to execute"
        exit 1
    fi
}

install_systemd_service() {
    if [[ "$OS_TYPE" != "Linux" ]]; then
        log_warning "Systemd service is only available on Linux systems"
        return
    fi
    
    log_info "Installing systemd service..."
    
    # Check if running as root
    if [[ $EUID -eq 0 ]]; then
        log_error "Please don't run this script as root. Run as your user account."
        exit 1
    fi
    
    # Create user systemd directory
    USER_SYSTEMD_DIR="$HOME/.config/systemd/user"
    mkdir -p "$USER_SYSTEMD_DIR"
    
    # Copy and customize service file
    SERVICE_FILE="$USER_SYSTEMD_DIR/dreamfast-celery.service"
    cp "${SCRIPT_DIR}/dreamfast-celery.service" "$SERVICE_FILE"
    
    # Replace placeholders
    sed -i "s|/opt/dreamfast|$PROJECT_DIR|g" "$SERVICE_FILE"
    sed -i "s|User=dreamfast|User=$USER_NAME|g" "$SERVICE_FILE"
    sed -i "s|Group=dreamfast|Group=$USER_NAME|g" "$SERVICE_FILE"
    
    # Reload systemd user daemon
    systemctl --user daemon-reload
    
    # Enable the service
    systemctl --user enable dreamfast-celery
    
    log_success "Systemd service installed successfully!"
    log_info "Service file: $SERVICE_FILE"
    log_info "Start service: systemctl --user start dreamfast-celery"
    log_info "Check status: systemctl --user status dreamfast-celery"
    log_info "View logs: journalctl --user -u dreamfast-celery -f"
}

install_launchd_service() {
    if [[ "$OS_TYPE" != "Darwin" ]]; then
        log_warning "Launchd service is only available on macOS systems"
        return
    fi
    
    log_info "Installing launchd service..."
    
    # Create LaunchAgents directory
    LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
    mkdir -p "$LAUNCH_AGENTS_DIR"
    
    # Copy and customize plist file
    PLIST_FILE="$LAUNCH_AGENTS_DIR/com.dreamfast.celery.plist"
    cp "${SCRIPT_DIR}/com.dreamfast.celery.plist" "$PLIST_FILE"
    
    # Replace placeholders
    sed -i '' "s|/Users/dreamfast/dreamfast_django|$PROJECT_DIR|g" "$PLIST_FILE"
    
    # Load the service
    launchctl load "$PLIST_FILE"
    
    log_success "Launchd service installed successfully!"
    log_info "Service file: $PLIST_FILE"
    log_info "Start service: launchctl start com.dreamfast.celery"
    log_info "Check status: launchctl list | grep dreamfast"
    log_info "View logs: tail -f $PROJECT_DIR/logs/celery_workers.log"
}

create_env_example() {
    log_info "Creating environment configuration example..."
    
    ENV_EXAMPLE="$PROJECT_DIR/.env.celery.example"
    cat > "$ENV_EXAMPLE" << EOF
# DreamFast Django - Celery Configuration
# ======================================
# Copy this file to .env and customize for your environment

# Celery Worker Configuration
CELERY_WORKER_CONCURRENCY=1
CELERY_WORKER_MAX_TASKS_PER_CHILD=1000
CELERY_TASK_TIME_LIMIT=3600
CELERY_TASK_SOFT_TIME_LIMIT=3300

# Celery Broker Configuration
CELERY_BROKER_URL=db+sqlite:///db.sqlite3
CELERY_RESULT_BACKEND=db+sqlite:///db.sqlite3

# Development vs Production
CELERY_TASK_ALWAYS_EAGER=False  # Set to True for testing

# Logging
CELERY_WORKER_LOG_FORMAT=[%(asctime)s: %(levelname)s/%(processName)s] %(message)s
CELERY_WORKER_TASK_LOG_FORMAT=[%(asctime)s: %(levelname)s/%(processName)s][%(task_name)s(%(task_id)s)] %(message)s
EOF
    
    log_success "Environment example created: $ENV_EXAMPLE"
}

show_summary() {
    log_success "Installation completed successfully!"
    echo
    log_info "Available startup methods:"
    echo "  1. Django Management Command:"
    echo "     python manage.py start_celery_workers --help"
    echo
    echo "  2. Bash Script:"
    echo "     ${SCRIPT_DIR}/start_celery.sh --help"
    echo
    
    if [[ "$OS_TYPE" == "Linux" ]]; then
        echo "  3. Systemd Service (User):"
        echo "     systemctl --user start dreamfast-celery"
        echo "     systemctl --user status dreamfast-celery"
        echo
    elif [[ "$OS_TYPE" == "Darwin" ]]; then
        echo "  3. Launchd Service:"
        echo "     launchctl start com.dreamfast.celery"
        echo "     launchctl list | grep dreamfast"
        echo
    fi
    
    log_info "Documentation:"
    echo "  - Full guide: CELERY_AUTO_START_GUIDE.md"
    echo "  - Environment config: .env.celery.example"
    echo
    log_info "Quick test:"
    echo "  python manage.py start_celery_workers --detach"
    echo "  python manage.py start_celery_workers --stop"
}

# Parse command line arguments
INSTALL_DJANGO=false
INSTALL_BASH=false
INSTALL_SYSTEMD=false
INSTALL_LAUNCHD=false
INSTALL_ALL=true

while [[ $# -gt 0 ]]; do
    case $1 in
        --django-only)
            INSTALL_DJANGO=true
            INSTALL_ALL=false
            shift
            ;;
        --bash-only)
            INSTALL_BASH=true
            INSTALL_ALL=false
            shift
            ;;
        --systemd)
            INSTALL_SYSTEMD=true
            INSTALL_ALL=false
            shift
            ;;
        --launchd)
            INSTALL_LAUNCHD=true
            INSTALL_ALL=false
            shift
            ;;
        --all)
            INSTALL_ALL=true
            shift
            ;;
        --help)
            show_help
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

# Main execution
log_info "DreamFast Django - Celery Auto-Start Installation"
log_info "Project directory: $PROJECT_DIR"
log_info "User: $USER_NAME"
log_info "OS: $OS_TYPE"
echo

check_requirements

if [[ "$INSTALL_ALL" == true ]]; then
    install_django_command
    install_bash_script
    install_systemd_service
    install_launchd_service
else
    if [[ "$INSTALL_DJANGO" == true ]]; then
        install_django_command
    fi
    if [[ "$INSTALL_BASH" == true ]]; then
        install_bash_script
    fi
    if [[ "$INSTALL_SYSTEMD" == true ]]; then
        install_systemd_service
    fi
    if [[ "$INSTALL_LAUNCHD" == true ]]; then
        install_launchd_service
    fi
fi

create_env_example
show_summary
