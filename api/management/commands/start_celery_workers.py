"""
Django management command to start Celery workers automatically
"""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings


class Command(BaseCommand):
    help = 'Start Celery workers with automatic configuration'

    def add_arguments(self, parser):
        parser.add_argument(
            '--workers',
            type=int,
            default=2,
            help='Number of worker processes (default: 2)'
        )
        parser.add_argument(
            '--concurrency',
            type=int,
            default=1,
            help='Concurrency per worker (default: 1)'
        )
        parser.add_argument(
            '--loglevel',
            type=str,
            default='info',
            choices=['debug', 'info', 'warning', 'error', 'critical'],
            help='Log level (default: info)'
        )
        parser.add_argument(
            '--queues',
            type=str,
            default='celery',
            help='Comma-separated list of queues to consume (default: celery)'
        )
        parser.add_argument(
            '--hostname',
            type=str,
            default=None,
            help='Custom hostname for workers (default: auto-generated)'
        )
        parser.add_argument(
            '--max-tasks-per-child',
            type=int,
            default=1000,
            help='Maximum tasks per child process before restart (default: 1000)'
        )
        parser.add_argument(
            '--time-limit',
            type=int,
            default=3600,
            help='Hard time limit per task in seconds (default: 3600)'
        )
        parser.add_argument(
            '--soft-time-limit',
            type=int,
            default=3300,
            help='Soft time limit per task in seconds (default: 3300)'
        )
        parser.add_argument(
            '--detach',
            action='store_true',
            help='Run workers in background (daemon mode)'
        )
        parser.add_argument(
            '--pidfile',
            type=str,
            default=None,
            help='PID file path for daemon mode'
        )
        parser.add_argument(
            '--logfile',
            type=str,
            default=None,
            help='Log file path for daemon mode'
        )
        parser.add_argument(
            '--stop',
            action='store_true',
            help='Stop running Celery workers'
        )

    def handle(self, *args, **options):
        if options['stop']:
            self.stop_workers()
            return

        self.start_workers(options)

    def start_workers(self, options):
        """Start Celery workers with the specified options"""
        self.stdout.write(
            self.style.SUCCESS('🚀 Starting Celery workers...')
        )

        # Build Celery command
        cmd = self.build_celery_command(options)
        
        self.stdout.write(f'Command: {" ".join(cmd)}')
        
        try:
            if options['detach']:
                # Run in background
                self.run_daemon(cmd, options)
            else:
                # Run in foreground
                self.run_foreground(cmd)
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING('\n⚠️  Received interrupt signal, stopping workers...')
            )
            self.stop_workers()
        except Exception as e:
            raise CommandError(f'Failed to start Celery workers: {e}')

    def build_celery_command(self, options):
        """Build the Celery worker command"""
        cmd = [
            'celery',
            '-A', 'dreamfast_django',
            'worker',
            '--loglevel', options['loglevel'],
            '--concurrency', str(options['concurrency']),
            '--queues', options['queues'],
            '--max-tasks-per-child', str(options['max_tasks_per_child']),
            '--time-limit', str(options['time_limit']),
            '--soft-time-limit', str(options['soft_time_limit']),
        ]

        # Add hostname if specified
        if options['hostname']:
            cmd.extend(['--hostname', options['hostname']])

        # Add daemon options if detaching
        if options['detach']:
            cmd.append('--detach')
            
            if options['pidfile']:
                cmd.extend(['--pidfile', options['pidfile']])
            else:
                # Default PID file
                pidfile = Path(settings.BASE_DIR) / 'celery_workers.pid'
                cmd.extend(['--pidfile', str(pidfile)])
                
            if options['logfile']:
                cmd.extend(['--logfile', options['logfile']])
            else:
                # Default log file
                logfile = Path(settings.BASE_DIR) / 'logs' / 'celery_workers.log'
                logfile.parent.mkdir(exist_ok=True)
                cmd.extend(['--logfile', str(logfile)])

        return cmd

    def run_foreground(self, cmd):
        """Run Celery workers in foreground"""
        self.stdout.write(
            self.style.SUCCESS('✅ Starting workers in foreground mode...')
        )
        self.stdout.write(
            self.style.WARNING('Press Ctrl+C to stop workers')
        )
        
        # Start the process
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )
        
        # Stream output
        try:
            for line in iter(process.stdout.readline, ''):
                if line:
                    self.stdout.write(line.rstrip())
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING('\n⚠️  Stopping workers...')
            )
            process.terminate()
            process.wait()
            
        return process.returncode

    def run_daemon(self, cmd, options):
        """Run Celery workers as daemon"""
        self.stdout.write(
            self.style.SUCCESS('✅ Starting workers in daemon mode...')
        )
        
        # Start the daemon process
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            self.stdout.write(
                self.style.SUCCESS('✅ Celery workers started successfully!')
            )
            
            # Show PID file location
            pidfile = options.get('pidfile') or str(Path(settings.BASE_DIR) / 'celery_workers.pid')
            if os.path.exists(pidfile):
                with open(pidfile, 'r') as f:
                    pid = f.read().strip()
                self.stdout.write(f'Worker PID: {pid}')
                self.stdout.write(f'PID file: {pidfile}')
            
            # Show log file location
            logfile = options.get('logfile') or str(Path(settings.BASE_DIR) / 'logs' / 'celery_workers.log')
            self.stdout.write(f'Log file: {logfile}')
            
            self.stdout.write(
                self.style.SUCCESS('\n📋 Management commands:')
            )
            self.stdout.write(f'  Stop workers: python manage.py start_celery_workers --stop')
            self.stdout.write(f'  View logs: tail -f {logfile}')
            self.stdout.write(f'  Check status: celery -A dreamfast_django inspect active')
            
        else:
            self.stdout.write(
                self.style.ERROR('❌ Failed to start Celery workers!')
            )
            if result.stderr:
                self.stdout.write(f'Error: {result.stderr}')
            raise CommandError('Celery worker startup failed')

    def stop_workers(self):
        """Stop running Celery workers"""
        self.stdout.write(
            self.style.WARNING('🛑 Stopping Celery workers...')
        )
        
        # Try to stop using PID file
        pidfile = Path(settings.BASE_DIR) / 'celery_workers.pid'
        if pidfile.exists():
            try:
                with open(pidfile, 'r') as f:
                    pid = int(f.read().strip())
                
                self.stdout.write(f'Found worker PID: {pid}')
                
                # Send TERM signal
                os.kill(pid, signal.SIGTERM)
                
                # Wait for graceful shutdown
                time.sleep(2)
                
                # Check if still running
                try:
                    os.kill(pid, 0)  # Check if process exists
                    self.stdout.write('Process still running, sending KILL signal...')
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    self.stdout.write('Process stopped gracefully')
                
                # Remove PID file
                pidfile.unlink()
                
                self.stdout.write(
                    self.style.SUCCESS('✅ Celery workers stopped successfully!')
                )
                
            except (ValueError, ProcessLookupError, FileNotFoundError) as e:
                self.stdout.write(
                    self.style.ERROR(f'❌ Error stopping workers: {e}')
                )
        else:
            self.stdout.write(
                self.style.WARNING('⚠️  No PID file found, trying to stop all Celery processes...')
            )
            
            # Try to stop all Celery processes
            try:
                result = subprocess.run(
                    ['pkill', '-f', 'celery.*dreamfast_django'],
                    capture_output=True,
                    text=True
                )
                
                if result.returncode == 0:
                    self.stdout.write(
                        self.style.SUCCESS('✅ Celery processes stopped!')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('⚠️  No Celery processes found to stop')
                    )
                    
            except FileNotFoundError:
                self.stdout.write(
                    self.style.ERROR('❌ pkill command not found. Please stop workers manually.')
                )
