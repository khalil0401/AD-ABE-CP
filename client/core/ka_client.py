"""
Key Authority REST API Client

This module provides a client interface for communicating with the
Key Authority Server to retrieve public keys and user private keys.

Features:
- Public key retrieval and caching
- Private key request
- TLS certificate verification
- Automatic retry logic
- Error handling

Security:
- TLS/SSL communication
- Certificate validation
- API token authentication
"""

import requests
import logging
from typing import Optional, Tuple
import time
import json

logger = logging.getLogger(__name__)


class KeyAuthorityClient:
    """
    Client for Key Authority Server REST API
    
    Handles communication with the Key Authority to retrieve
    CP-ABE keys.
    """
    
    def __init__(self, server_url: str, api_token: Optional[str] = None, verify_ssl: bool = True):
        """
        Initialize Key Authority client
        
        Args:
            server_url: Base URL of Key Authority Server (e.g., https://ka.company.com:5000)
            api_token: API authentication token
            verify_ssl: Verify SSL certificates (disable only for self-signed certs in dev)
        """
        self.server_url = server_url.rstrip('/')
        self.api_token = api_token
        self.verify_ssl = verify_ssl
        
        # Disable SSL warnings if verification is disabled
        if not verify_ssl:
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            logger.warning("SSL verification disabled - use only in development!")
        
        # Request timeout
        self.timeout = 30  # seconds
        
        # Retry configuration
        self.max_retries = 3
        self.retry_delay = 2  # seconds
        
        logger.info(f"KA Client initialized: {self.server_url}")
    
    def _get_headers(self) -> dict:
        """Get HTTP headers for requests"""
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        if self.api_token:
            headers['Authorization'] = f'Bearer {self.api_token}'
        
        return headers
    
    def _make_request(self, method: str, endpoint: str, data: Optional[dict] = None) -> Tuple[bool, dict]:
        """
        Make HTTP request with retry logic
        
        Args:
            method: HTTP method (GET, POST)
            endpoint: API endpoint (e.g., '/public-key')
            data: Request body (for POST)
        
        Returns:
            Tuple of (success, response_data)
        """
        url = f"{self.server_url}{endpoint}"
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Request: {method} {url} (attempt {attempt + 1}/{self.max_retries})")
                
                if method == 'GET':
                    response = requests.get(
                        url,
                        headers=self._get_headers(),
                        timeout=self.timeout,
                        verify=self.verify_ssl
                    )
                elif method == 'POST':
                    response = requests.post(
                        url,
                        headers=self._get_headers(),
                        json=data,
                        timeout=self.timeout,
                        verify=self.verify_ssl
                    )
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
                
                # Check HTTP status
                if response.status_code == 200:
                    logger.debug(f"Request successful: {method} {url}")
                    return True, response.json()
                else:
                    logger.warning(f"Request failed with status {response.status_code}: {response.text}")
                    
                    # Don't retry on client errors (4xx)
                    if 400 <= response.status_code < 500:
                        return False, {'error': response.text}
                    
                    # Retry on server errors (5xx)
                    if attempt < self.max_retries - 1:
                        time.sleep(self.retry_delay)
                        continue
                    
                    return False, {'error': f'HTTP {response.status_code}: {response.text}'}
                
            except requests.exceptions.Timeout:
                logger.warning(f"Request timeout: {url}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                return False, {'error': 'Request timeout'}
                
            except requests.exceptions.ConnectionError as e:
                logger.error(f"Connection error: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                return False, {'error': f'Connection error: {str(e)}'}
                
            except Exception as e:
                logger.error(f"Unexpected error during request: {e}")
                return False, {'error': str(e)}
        
        return False, {'error': 'Max retries exceeded'}
    
    def health_check(self) -> bool:
        """
        Check if Key Authority Server is healthy
        
        Returns:
            True if server is healthy
        """
        try:
            logger.info("Checking Key Authority health")
            success, data = self._make_request('GET', '/health')
            
            if success and data.get('status') == 'healthy':
                logger.info("Key Authority is healthy")
                return True
            else:
                logger.warning("Key Authority health check failed")
                return False
                
        except Exception as e:
            logger.error(f"Health check error: {e}")
            return False
    
    def get_public_key(self) -> Optional[str]:
        """
        Retrieve CP-ABE public key from Key Authority
        
        Returns:
            Serialized public key or None on failure
        """
        try:
            logger.info("Requesting public key from Key Authority")
            success, data = self._make_request('GET', '/public-key')
            
            if not success:
                logger.error(f"Failed to get public key: {data.get('error')}")
                return None
            
            public_key = data.get('public_key')
            if not public_key:
                logger.error("Public key not found in response")
                return None
            
            logger.info("Public key retrieved successfully")
            logger.debug(f"Key version: {data.get('version')}")
            
            return public_key
            
        except Exception as e:
            logger.error(f"Error retrieving public key: {e}")
            return None
    
    def generate_private_key(self, username: str, attributes: list[str]) -> Optional[str]:
        """
        Request private key generation from Key Authority
        
        Args:
            username: User identifier
            attributes: List of user attributes (AD groups)
        
        Returns:
            Serialized private key or None on failure
        """
        try:
            logger.info(f"Requesting private key for user: {username}")
            logger.info(f"Attributes: {attributes}")
            
            request_data = {
                'username': username,
                'attributes': attributes
            }
            
            success, data = self._make_request('POST', '/generate-key', data=request_data)
            
            if not success:
                error_msg = data.get('error', 'Unknown error')
                logger.error(f"Failed to generate private key: {error_msg}")
                return None
            
            private_key = data.get('private_key')
            if not private_key:
                logger.error("Private key not found in response")
                return None
            
            logger.info(f"Private key generated successfully for {username}")
            logger.debug(f"Attribute count: {data.get('attribute_count')}")
            
            return private_key
            
        except Exception as e:
            logger.error(f"Error generating private key: {e}")
            return None
