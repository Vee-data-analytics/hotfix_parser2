#!/bin/bash

# Activate virtual environment
source /path/to/your/venv/bin/activate

# Navigate to Dash app directory
cd /path/to/GBVC_Dash_app/dash-charcoal-analytics

# Set environment variables
export DJANGO_SETTINGS_MODULE='main.settings'
export DJANGO_PROJECT_PATH='main'

# Run Dash server
python app.py