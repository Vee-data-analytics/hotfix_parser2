import multiprocessing
import os

# Server socket settings - bind to all interfaces for deployment
bind = '0.0.0.0:8000'

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = 'sync'
worker_connections = 1000

# Timeout settings
timeout = 120
graceful_timeout = 60
keepalive = 5

# Logging
accesslog = '-'  # Log to stdout
errorlog = '-'   # Log to stderr
loglevel = 'info'
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s"'

# Process naming
proc_name = 'django_app'

# Django WSGI application path - fix the module name
wsgi_module = 'main.wsgi:application'

# Security settings
limit_request_line = 4094
limit_request_fields = 100
limit_request_field_size = 8190

# Production settings
reload = False  # Don't auto-reload in production
preload_app = True  # Preload application for better performance
max_requests = 1000  # Restart workers after serving this many requests
max_requests_jitter = 100  # Add randomness to max_requests