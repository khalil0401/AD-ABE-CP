"""
Key Authority Server Configuration

This module defines configuration parameters for the Key Authority Server.
In production, use environment variables or secure configuration management.
"""

import os
from pathlib import Path

# Server Configuration
HOST = os.getenv('KA_HOST', '0.0.0.0')
PORT = int(os.getenv('KA_PORT', 5000))
DEBUG = os.getenv('KA_DEBUG', 'False').lower() == 'true'

# TLS/SSL Configuration
USE_TLS = os.getenv('KA_USE_TLS', 'True').lower() == 'true'
TLS_CERT_FILE = os.getenv('KA_TLS_CERT', 'certs/server.crt')
TLS_KEY_FILE = os.getenv('KA_TLS_KEY', 'certs/server.key')

# Key Storage
KEY_STORAGE_DIR = os.getenv('KA_KEY_STORAGE', 'keys')

# CP-ABE Parameters
CPABE_CURVE = os.getenv('KA_CPABE_CURVE', 'SS512')

# API Authentication (Simple token-based)
# In production, use proper authentication (OAuth2, JWT, etc.)
API_TOKEN = os.getenv('KA_API_TOKEN', 'CHANGE_ME_IN_PRODUCTION')
REQUIRE_AUTH = os.getenv('KA_REQUIRE_AUTH', 'True').lower() == 'true'

# Logging
LOG_LEVEL = os.getenv('KA_LOG_LEVEL', 'INFO')
LOG_FILE = os.getenv('KA_LOG_FILE', 'logs/key_authority.log')

# Rate Limiting
RATE_LIMIT_ENABLED = os.getenv('KA_RATE_LIMIT', 'True').lower() == 'true'
RATE_LIMIT_PER_MINUTE = int(os.getenv('KA_RATE_LIMIT_PER_MIN', 60))

# CORS (for web clients)
CORS_ENABLED = os.getenv('KA_CORS_ENABLED', 'True').lower() == 'true'
CORS_ORIGINS = os.getenv('KA_CORS_ORIGINS', '*').split(',')

# Server Information
SERVER_NAME = "ABE-CP Key Authority"
VERSION = "1.0.0"


def validate_config():
    """Validate configuration and create necessary directories"""
    
    # Create directories
    Path(KEY_STORAGE_DIR).mkdir(parents=True, exist_ok=True)
    Path(LOG_FILE).parent.mkdir(parents=True, exist_ok=True)
    
    # Validate TLS if enabled
    if USE_TLS:
        if not Path(TLS_CERT_FILE).exists():
            print(f"WARNING: TLS certificate not found: {TLS_CERT_FILE}")
            print("Generate with: openssl req -x509 -newkey rsa:4096 -nodes -out server.crt -keyout server.key -days 365")
        
        if not Path(TLS_KEY_FILE).exists():
            print(f"WARNING: TLS key not found: {TLS_KEY_FILE}")
    
    # Validate API token
    if REQUIRE_AUTH and API_TOKEN == 'CHANGE_ME_IN_PRODUCTION':
        print("WARNING: Using default API token. Change KA_API_TOKEN environment variable!")
    
    return True
