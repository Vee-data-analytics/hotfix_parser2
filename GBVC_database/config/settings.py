"""
Application Settings for Django-integrated Dash App.
"""

import os
from pathlib import Path

class Settings:
    """Dash application configuration."""
    
    # Django Integration
    DATA_SOURCE = "django"
    
    # App Configuration
    DEBUG = os.getenv("DEBUG", "True").lower() == "true"
    HOST = "127.0.0.1"
    PORT = 8050
    SECRET_KEY = os.getenv("SECRET_KEY", "dash-secret-key-change-in-production")
    
    # URL Configuration
    URL_BASE_PATHNAME = "/dash/analytics/"
    REQUESTS_PATHNAME_PREFIX = URL_BASE_PATHNAME
    
    # Cache Configuration
    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 300  # 5 minutes
    
    # Auto-Refresh (disabled by default)
    AUTO_REFRESH_ENABLED = False
    AUTO_REFRESH_INTERVAL = 300000  # 5 minutes in ms
    
    # Logging
    LOG_LEVEL = "INFO"
    
    # Authentication
    REQUIRE_LOGIN = True
    
    @classmethod
    def validate(cls):
        """Validate settings."""
        return True