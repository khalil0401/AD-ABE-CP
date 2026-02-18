"""
Key Authority Server - REST API

This Flask server provides CP-ABE key management services:
- Public key distribution
- User private key generation
- Health monitoring

Security Features:
- TLS/SSL encryption
- API token authentication
- Rate limiting
- Audit logging
- CORS support

Endpoints:
- GET  /health          - Server health check
- GET  /public-key      - Retrieve CP-ABE public key
- POST /generate-key    - Generate user private key (requires: username, attributes)
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from functools import wraps
from datetime import datetime
import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from key_authority.key_manager import KeyManager
import key_authority.config as config

# Initialize Flask app
app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# Configure CORS
if config.CORS_ENABLED:
    CORS(app, resources={r"/*": {"origins": config.CORS_ORIGINS}})

# Configure logging
log_path = Path(config.LOG_FILE)
log_path.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Add file handler
file_handler = RotatingFileHandler(
    config.LOG_FILE,
    maxBytes=10 * 1024 * 1024,  # 10 MB
    backupCount=5
)
file_handler.setFormatter(
    logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
)
app.logger.addHandler(file_handler)

logger = logging.getLogger(__name__)

# Initialize Key Manager
key_manager = KeyManager(storage_path=config.KEY_STORAGE_DIR, curve=config.CPABE_CURVE)

# Simple in-memory rate limiting (for production, use Redis)
request_counts = {}


def require_auth(f):
    """Decorator for API token authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not config.REQUIRE_AUTH:
            return f(*args, **kwargs)
        
        # Get token from header
        auth_header = request.headers.get('Authorization')
        
        if not auth_header:
            logger.warning(f"Missing authorization header from {request.remote_addr}")
            return jsonify({'error': 'Missing authorization header'}), 401
        
        # Expected format: "Bearer <token>"
        try:
            scheme, token = auth_header.split()
            if scheme.lower() != 'bearer':
                raise ValueError("Invalid scheme")
        except:
            logger.warning(f"Invalid authorization header from {request.remote_addr}")
            return jsonify({'error': 'Invalid authorization header'}), 401
        
        if token != config.API_TOKEN:
            logger.warning(f"Invalid API token from {request.remote_addr}")
            return jsonify({'error': 'Invalid API token'}), 403
        
        return f(*args, **kwargs)
    
    return decorated_function


def rate_limit_check():
    """Simple rate limiting check"""
    if not config.RATE_LIMIT_ENABLED:
        return True
    
    client_ip = request.remote_addr
    current_minute = datetime.now().strftime('%Y-%m-%d %H:%M')
    key = f"{client_ip}:{current_minute}"
    
    if key not in request_counts:
        request_counts[key] = 0
    
    request_counts[key] += 1
    
    # Check BEFORE cleaning (to avoid KeyError)
    is_allowed = request_counts[key] <= config.RATE_LIMIT_PER_MINUTE
    
    # Clean old entries
    for k in list(request_counts.keys()):
        if k.split(':')[1] != current_minute:
            del request_counts[k]
    
    return is_allowed


@app.before_request
def before_request():
    """Pre-request processing"""
    if not rate_limit_check():
        logger.warning(f"Rate limit exceeded for {request.remote_addr}")
        return jsonify({'error': 'Rate limit exceeded'}), 429


@app.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint
    
    Returns:
        Server status and basic info
    """
    try:
        status = {
            'status': 'healthy',
            'server': config.SERVER_NAME,
            'version': config.VERSION,
            'timestamp': datetime.utcnow().isoformat(),
            'keys_loaded': key_manager.public_key is not None
        }
        
        return jsonify(status), 200
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500


@app.route('/public-key', methods=['GET'])
def get_public_key():
    """
    Get CP-ABE public key
    
    Returns:
        JSON with serialized public key and metadata
    """
    try:
        logger.info(f"Public key request from {request.remote_addr}")
        
        if key_manager.public_key is None:
            logger.error("Public key not loaded")
            return jsonify({'error': 'Public key not available'}), 500
        
        public_key_data = key_manager.get_public_key()
        
        response = {
            'public_key': public_key_data,
            'version': key_manager.get_key_version(),
            'curve': config.CPABE_CURVE,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Public key sent to {request.remote_addr}")
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"Public key retrieval failed: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/generate-key', methods=['POST'])
@require_auth
def generate_user_key():
    """
    Generate user private key based on attributes
    
    Request Body (JSON):
        {
            "username": "john.doe",
            "attributes": ["IT_ADMIN", "FINANCE", "MANAGER"]
        }
    
    Returns:
        JSON with serialized private key
    """
    try:
        # Parse request
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Invalid JSON'}), 400
        
        username = data.get('username')
        attributes = data.get('attributes')
        
        # Validate input
        if not username:
            return jsonify({'error': 'Missing username'}), 400
        
        if not attributes or not isinstance(attributes, list):
            return jsonify({'error': 'Missing or invalid attributes'}), 400
        
        if len(attributes) == 0:
            return jsonify({'error': 'Attributes list cannot be empty'}), 400
        
        logger.info(f"Private key generation request for user: {username} from {request.remote_addr}")
        logger.info(f"Attributes: {attributes}")
        
        # Generate private key
        private_key_data = key_manager.generate_user_key(username, attributes)
        
        response = {
            'private_key': private_key_data,
            'username': username,
            'attribute_count': len(attributes),
            'version': key_manager.get_key_version(),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Private key generated and sent for: {username}")
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"Private key generation failed: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/audit-log', methods=['GET'])
@require_auth
def get_audit_log():
    """
    Get recent audit log entries (admin only)
    
    Query Parameters:
        limit: Number of entries to return (default: 100)
    
    Returns:
        JSON array of audit log entries
    """
    try:
        limit = request.args.get('limit', 100, type=int)
        limit = min(limit, 1000)  # Max 1000 entries
        
        logger.info(f"Audit log request from {request.remote_addr}")
        
        entries = key_manager.get_audit_log(limit=limit)
        
        response = {
            'entries': entries,
            'count': len(entries),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"Audit log retrieval failed: {e}")
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


def initialize_server():
    """Initialize server and keys"""
    try:
        logger.info("=== Key Authority Server Starting ===")
        logger.info(f"Server: {config.SERVER_NAME} v{config.VERSION}")
        logger.info(f"Host: {config.HOST}:{config.PORT}")
        logger.info(f"TLS Enabled: {config.USE_TLS}")
        logger.info(f"Authentication Required: {config.REQUIRE_AUTH}")
        
        # Validate configuration
        config.validate_config()
        
        # Load or initialize keys
        if not key_manager.load_keys():
            logger.warning("Keys not found. Initializing new keys...")
            key_manager.initialize_keys()
            logger.info("New keys generated successfully")
        else:
            logger.info("Existing keys loaded successfully")
        
        logger.info("=== Server Initialization Complete ===")
        
    except Exception as e:
        logger.error(f"Server initialization failed: {e}")
        raise


if __name__ == '__main__':
    try:
        # Initialize server
        initialize_server()
        
        # Prepare SSL context
        ssl_context = None
        if config.USE_TLS:
            if Path(config.TLS_CERT_FILE).exists() and Path(config.TLS_KEY_FILE).exists():
                ssl_context = (config.TLS_CERT_FILE, config.TLS_KEY_FILE)
                logger.info("TLS enabled with certificate and key")
            else:
                logger.warning("TLS enabled but certificate/key not found. Running without TLS.")
                logger.warning("Generate with: openssl req -x509 -newkey rsa:4096 -nodes -out certs/server.crt -keyout certs/server.key -days 365")
        
        # Start server
        logger.info(f"Starting Flask server on {config.HOST}:{config.PORT}")
        
        app.run(
            host=config.HOST,
            port=config.PORT,
            debug=config.DEBUG,
            ssl_context=ssl_context
        )
        
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server failed to start: {e}")
        raise
