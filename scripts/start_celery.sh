#!/bin/bash

# DreamFast Django - Celery Worker Startup Script
# ================================================
# This script starts Celery workers for the DreamFast Django application
# It can be used for manual startup or integrated with system services

set -e  # Exit on any error

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
VENV_DIR="${PROJECT_DIR}/venv"
LOG_DIR="${PROJECT_DIR}/logs"
PID_FILE="${PROJECT_DIR}/celery_workers.pid"
LOG_FILE="${LOG_DIR}/celery_workers.log"

# Default settings
WORKERS=2
CONCURRENCY=1
LOG_LEVEL="info"
QUEUES="celery"
MAX_TASKS_PER_CHILD=1000
TIME_LIMIT=3600
SOFT_TIME_LIMIT=3300
DAEMON_MODE=false

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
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
DreamFast Django - Celery Worker Startup Script

Usage: $0 [OPTIONS]

OPTIONS:
    -w, --workers NUM          Number of worker processes (default: 2)
    -c, --concurrency NUM      Concurrency per worker (default: 1)
    -l, --loglevel LEVEL       Log level: debug, info, warning, error, critical (default: info)
    -q, --queues QUEUES        Comma-separated list of queues (default: celery)
    -d, --daemon               Run in daemon mode (background)
    -s, --stop                 Stop running workers
    -r, --restart              Restart workers
    -h, --help                 Show this help message

EXAMPLES:
    $0                          # Start workers in foreground
    $0 -d                       # Start workers in daemon mode
    $0 -w 4 -c 2 -d             # Start 4 workers with concurrency 2 in daemon mode
    $0 -s                       # Stop workers
    $0 -r                       # Restart workers

EOF
}

check_requirements() {
    log_info "Checking requirements..."
    
    # Check if we're in the right directory
    if [[ ! -f "${PROJECT_DIR}/manage.py" ]]; then
        log_error "manage.py not found. Please run this script from the project directory."
        exit 1
    fi
    
    # Check if virtual environment exists
    if [[ -d "$VENV_DIR" ]]; then
        log_info "Using virtual environment: $VENV_DIR"
        source "${VENV_DIR}/bin/activate"
    else
        log_warning "Virtual environment not found at $VENV_DIR"
        log_info "Using system Python installation"
    fi
    
    # Check if Celery is installed
    if ! command -v celery &> /dev/null; then
        log_error "Celery is not installed. Please install it with: pip install celery"
        exit 1
    fi
    
    # Create log directory
    mkdir -p "$LOG_DIR"
    
    log_success "Requirements check passed"
}

start_workers() {
    log_info "Starting Celery workers..."
    
    # Build Celery command
    CELERY_CMD=(
        celery
        -A dreamfast_django
        worker
        --loglevel="$LOG_LEVEL"
        --concurrency="$CONCURRENCY"
        --queues="$QUEUES"
        --max-tasks-per-child="$MAX_TASKS_PER_CHILD"
        --time-limit="$TIME_LIMIT"
        --soft-time-limit="$SOFT_TIME_LIMIT"
    )
    
    if [[ "$DAEMON_MODE" == true ]]; then
        CELERY_CMD+=(--detach --pidfile="$PID_FILE" --logfile="$LOG_FILE")
        log_info "Starting workers in daemon mode..."
    else
        log_info "Starting workers in foreground mode..."
        log_warning "Press Ctrl+C to stop workers"
    fi
    
    # Change to project directory
    cd "$PROJECT_DIR"
    
    # Start workers
    if [[ "$DAEMON_MODE" == true ]]; then
        "${CELERY_CMD[@]}"
        
        # Wait a moment for startup
        sleep 2
        
        # Check if workers started successfully
        if [[ -f "$PID_FILE" ]]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                log_success "Celery workers started successfully!"
                log_info "PID: $PID"
                log_info "PID file: $PID_FILE"
                log_info "Log file: $LOG_FILE"
                echo
                log_info "Management commands:"
                echo "  Stop workers: $0 -s"
                echo "  View logs: tail -f $LOG_FILE"
                echo "  Check status: celery -A dreamfast_django inspect active"
            else
                log_error "Workers failed to start properly"
                exit 1
            fi
        else
            log_error "PID file not created. Workers may have failed to start."
            exit 1
        fi
    else
        # Run in foreground
        "${CELERY_CMD[@]}"
    fi
}

stop_workers() {
    log_info "Stopping Celery workers..."
    
    if [[ -f "$PID_FILE" ]]; then
        PID=$(cat "$PID_FILE")
        log_info "Found worker PID: $PID"
        
        # Try graceful shutdown first
        if kill -TERM "$PID" 2>/dev/null; then
            log_info "Sent TERM signal, waiting for graceful shutdown..."
            
            # Wait for graceful shutdown
            for i in {1..10}; do
                if ! kill -0 "$PID" 2>/dev/null; then
                    log_success "Workers stopped gracefully"
                    rm -f "$PID_FILE"
                    return 0
                fi
                sleep 1
            done
            
            # Force kill if still running
            log_warning "Workers still running, sending KILL signal..."
            kill -KILL "$PID" 2>/dev/null || true
            rm -f "$PID_FILE"
            log_success "Workers stopped forcefully"
        else
            log_warning "Process not found or already stopped"
            rm -f "$PID_FILE"
        fi
    else
        log_warning "No PID file found, trying to stop all Celery processes..."
        
        # Try to stop all Celery processes for this project
        if pkill -f "celery.*dreamfast_django" 2>/dev/null; then
            log_success "Celery processes stopped"
        else
            log_warning "No Celery processes found to stop"
        fi
    fi
}

restart_workers() {
    log_info "Restarting Celery workers..."
    stop_workers
    sleep 2
    start_workers
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -w|--workers)
            WORKERS="$2"
            shift 2
            ;;
        -c|--concurrency)
            CONCURRENCY="$2"
            shift 2
            ;;
        -l|--loglevel)
            LOG_LEVEL="$2"
            shift 2
            ;;
        -q|--queues)
            QUEUES="$2"
            shift 2
            ;;
        -d|--daemon)
            DAEMON_MODE=true
            shift
            ;;
        -s|--stop)
            check_requirements
            stop_workers
            exit 0
            ;;
        -r|--restart)
            check_requirements
            restart_workers
            exit 0
            ;;
        -h|--help)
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
check_requirements
start_workers
