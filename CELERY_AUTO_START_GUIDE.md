# DreamFast Django - Celery Auto-Start Guide

This guide provides multiple methods to automatically start Celery workers when your DreamFast Django server starts up. Choose the method that best fits your deployment environment.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Django Management Command](#django-management-command)
3. [Bash Script Method](#bash-script-method)
4. [Systemd Service (Linux)](#systemd-service-linux)
5. [Launchd Service (macOS)](#launchd-service-macos)
6. [Docker Integration](#docker-integration)
7. [Configuration Options](#configuration-options)
8. [Monitoring and Troubleshooting](#monitoring-and-troubleshooting)

## Quick Start

The fastest way to start Celery workers is using the Django management command:

```bash
# Start workers in foreground (for development)
python manage.py start_celery_workers

# Start workers in background (for production)
python manage.py start_celery_workers --detach

# Stop workers
python manage.py start_celery_workers --stop
```

## Django Management Command

### Features

- ✅ Easy to use with familiar Django commands
- ✅ Configurable worker settings
- ✅ Built-in daemon mode support
- ✅ Graceful shutdown handling
- ✅ PID file management
- ✅ Comprehensive logging

### Usage

```bash
# Basic usage
python manage.py start_celery_workers

# With custom settings
python manage.py start_celery_workers \
    --workers 4 \
    --concurrency 2 \
    --loglevel info \
    --queues "celery,image_generation" \
    --detach

# Stop workers
python manage.py start_celery_workers --stop
```

### Available Options

| Option | Default | Description |
|--------|---------|-------------|
| `--workers` | 2 | Number of worker processes |
| `--concurrency` | 1 | Concurrency per worker |
| `--loglevel` | info | Log level (debug, info, warning, error, critical) |
| `--queues` | celery | Comma-separated list of queues |
| `--hostname` | auto | Custom hostname for workers |
| `--max-tasks-per-child` | 1000 | Max tasks per child before restart |
| `--time-limit` | 3600 | Hard time limit per task (seconds) |
| `--soft-time-limit` | 3300 | Soft time limit per task (seconds) |
| `--detach` | False | Run in background (daemon mode) |
| `--pidfile` | auto | PID file path for daemon mode |
| `--logfile` | auto | Log file path for daemon mode |
| `--stop` | False | Stop running workers |

## Bash Script Method

### Features

- ✅ Cross-platform compatibility
- ✅ Rich command-line interface
- ✅ Automatic environment detection
- ✅ Virtual environment support
- ✅ Process management
- ✅ Colored output

### Usage

```bash
# Make script executable (first time only)
chmod +x scripts/start_celery.sh

# Start workers in foreground
./scripts/start_celery.sh

# Start workers in daemon mode
./scripts/start_celery.sh --daemon

# With custom settings
./scripts/start_celery.sh \
    --workers 4 \
    --concurrency 2 \
    --daemon \
    --loglevel info

# Stop workers
./scripts/start_celery.sh --stop

# Restart workers
./scripts/start_celery.sh --restart
```

### Available Options

| Option | Default | Description |
|--------|---------|-------------|
| `-w, --workers` | 2 | Number of worker processes |
| `-c, --concurrency` | 1 | Concurrency per worker |
| `-l, --loglevel` | info | Log level |
| `-q, --queues` | celery | Comma-separated list of queues |
| `-d, --daemon` | False | Run in daemon mode |
| `-s, --stop` | False | Stop running workers |
| `-r, --restart` | False | Restart workers |
| `-h, --help` | - | Show help message |

## Systemd Service (Linux)

### Features

- ✅ Automatic startup on boot
- ✅ Service management with systemctl
- ✅ Automatic restart on failure
- ✅ Security hardening
- ✅ Resource limits
- ✅ Logging integration

### Installation

1. **Copy the service file:**
   ```bash
   sudo cp scripts/dreamfast-celery.service /etc/systemd/system/
   ```

2. **Edit the service file for your environment:**
   ```bash
   sudo nano /etc/systemd/system/dreamfast-celery.service
   ```
   
   Update these paths in the service file:
   - `User=dreamfast` → Your username
   - `Group=dreamfast` → Your group
   - `WorkingDirectory=/opt/dreamfast` → Your project path
   - `ExecStart=/opt/dreamfast/scripts/start_celery.sh` → Your script path
   - `EnvironmentFile=/opt/dreamfast/.env` → Your environment file

3. **Reload systemd and enable the service:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable dreamfast-celery
   sudo systemctl start dreamfast-celery
   ```

### Management Commands

```bash
# Start service
sudo systemctl start dreamfast-celery

# Stop service
sudo systemctl stop dreamfast-celery

# Restart service
sudo systemctl restart dreamfast-celery

# Check status
sudo systemctl status dreamfast-celery

# View logs
sudo journalctl -u dreamfast-celery -f

# Disable auto-start
sudo systemctl disable dreamfast-celery
```

## Launchd Service (macOS)

### Features

- ✅ Automatic startup on boot
- ✅ LaunchAgent management
- ✅ Automatic restart on failure
- ✅ Resource limits
- ✅ Logging integration

### Installation

1. **Copy the plist file:**
   ```bash
   cp scripts/com.dreamfast.celery.plist ~/Library/LaunchAgents/
   ```

2. **Edit the plist file for your environment:**
   ```bash
   nano ~/Library/LaunchAgents/com.dreamfast.celery.plist
   ```
   
   Update these paths in the plist file:
   - `/Users/dreamfast/dreamfast_django` → Your project path
   - `/Users/dreamfast/dreamfast_django/scripts/start_celery.sh` → Your script path

3. **Load and start the service:**
   ```bash
   launchctl load ~/Library/LaunchAgents/com.dreamfast.celery.plist
   launchctl start com.dreamfast.celery
   ```

### Management Commands

```bash
# Start service
launchctl start com.dreamfast.celery

# Stop service
launchctl stop com.dreamfast.celery

# Unload service
launchctl unload ~/Library/LaunchAgents/com.dreamfast.celery.plist

# Check if service is loaded
launchctl list | grep dreamfast

# View logs
tail -f /Users/dreamfast/dreamfast_django/logs/celery_workers.log
```

## Docker Integration

### Dockerfile Example

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create startup script
RUN echo '#!/bin/bash\n\
set -e\n\
python manage.py migrate\n\
python manage.py start_celery_workers --detach --workers 2\n\
python manage.py runserver 0.0.0.0:8000' > /app/start.sh && \
    chmod +x /app/start.sh

EXPOSE 8000

CMD ["/app/start.sh"]
```

### Docker Compose Example

```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DEBUG=False
    depends_on:
      - celery

  celery:
    build: .
    command: python manage.py start_celery_workers --detach --workers 2
    environment:
      - DEBUG=False
    volumes:
      - ./logs:/app/logs
      - ./media:/app/media

  celery-beat:
    build: .
    command: celery -A dreamfast_django beat --loglevel=info
    environment:
      - DEBUG=False
    depends_on:
      - celery
```

## Configuration Options

### Environment Variables

You can configure Celery workers using environment variables in your `.env` file:

```bash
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
```

### Queue Configuration

The system supports multiple queues for different types of tasks:

- `celery` - Default queue for general tasks
- `image_generation` - For AI image generation tasks
- `image_processing` - For image enhancement tasks (Waifu2x)

### Resource Limits

Configure resource limits based on your server capacity:

```bash
# For a 4-core server with 8GB RAM
--workers 2 --concurrency 2

# For a 8-core server with 16GB RAM
--workers 4 --concurrency 2

# For a high-performance server
--workers 8 --concurrency 1
```

## Monitoring and Troubleshooting

### Health Checks

```bash
# Check if workers are running
celery -A dreamfast_django inspect active

# Check worker statistics
celery -A dreamfast_django inspect stats

# Check registered tasks
celery -A dreamfast_django inspect registered

# Check worker status
celery -A dreamfast_django inspect ping
```

### Log Files

- **Django Management Command**: `logs/celery_workers.log`
- **Bash Script**: `logs/celery_workers.log`
- **Systemd Service**: `journalctl -u dreamfast-celery`
- **Launchd Service**: `logs/celery_workers.log`

### Common Issues

#### Workers Not Starting

1. **Check Python environment:**
   ```bash
   which python
   which celery
   ```

2. **Check Django settings:**
   ```bash
   python manage.py check
   ```

3. **Check Celery configuration:**
   ```bash
   python manage.py shell
   >>> from django.conf import settings
   >>> print(settings.CELERY_BROKER_URL)
   ```

#### Workers Stopping Unexpectedly

1. **Check memory usage:**
   ```bash
   ps aux | grep celery
   ```

2. **Check log files for errors:**
   ```bash
   tail -f logs/celery_workers.log
   ```

3. **Reduce concurrency if memory issues:**
   ```bash
   python manage.py start_celery_workers --concurrency 1
   ```

#### Performance Issues

1. **Monitor task execution time:**
   ```bash
   celery -A dreamfast_django events
   ```

2. **Check queue lengths:**
   ```bash
   celery -A dreamfast_django inspect active_queues
   ```

3. **Adjust worker count:**
   ```bash
   python manage.py start_celery_workers --workers 4
   ```

### Maintenance Commands

```bash
# Restart workers (useful after code changes)
python manage.py start_celery_workers --stop
python manage.py start_celery_workers --detach

# Clear all tasks from queues
celery -A dreamfast_django purge

# Reset worker statistics
celery -A dreamfast_django control reset

# Graceful shutdown
python manage.py start_celery_workers --stop
```

## Best Practices

1. **Development Environment:**
   - Use foreground mode for debugging
   - Set `CELERY_TASK_ALWAYS_EAGER=True` for testing
   - Use low concurrency (1-2 workers)

2. **Production Environment:**
   - Use daemon mode or system services
   - Set appropriate resource limits
   - Monitor worker health regularly
   - Use multiple queues for different task types

3. **Security:**
   - Run workers with limited privileges
   - Use environment files for sensitive configuration
   - Enable security features in systemd/launchd services

4. **Monitoring:**
   - Set up log rotation
   - Monitor memory and CPU usage
   - Set up alerts for worker failures
   - Regular health checks

## Support

For issues or questions:

1. Check the log files first
2. Verify your configuration
3. Test with minimal settings
4. Check the Django and Celery documentation
5. Create an issue in the project repository

---

**Note**: This guide assumes you have already set up your DreamFast Django project with Celery. If you haven't, please refer to the main project documentation first.
