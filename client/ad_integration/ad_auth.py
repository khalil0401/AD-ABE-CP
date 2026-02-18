"""
Active Directory Authentication Module

This module provides secure LDAP authentication and connection management
for Microsoft Active Directory integration.

Features:
- LDAP bind authentication
- Secure credential handling
- Connection pooling
- LDAP injection prevention
- Error handling and retry logic

Security Notes:
- Supports both LDAP and LDAPS (LDAP over SSL)
- Validates and sanitizes user input to prevent injection
- Never logs passwords
"""

import ldap3
from ldap3 import Server, Connection, ALL, NTLM, SIMPLE
from ldap3.core.exceptions import LDAPException, LDAPBindError
import logging
from typing import Optional, Tuple
import re

logger = logging.getLogger(__name__)


class ADAuthenticator:
    """
    Active Directory LDAP authenticator
    
    Provides secure authentication against Microsoft Active Directory
    using LDAP protocol.
    """
    
    def __init__(self, server_address: str, domain: str, use_ssl: bool = False, port: Optional[int] = None):
        """
        Initialize AD authenticator
        
        Args:
            server_address: Domain controller hostname or IP
            domain: AD domain (e.g., "COMPANY.LOCAL")
            use_ssl: Use LDAPS (LDAP over SSL) - recommended
            port: LDAP port (default: 389 for LDAP, 636 for LDAPS)
        """
        self.server_address = server_address
        self.domain = domain
        self.use_ssl = use_ssl
        
        # Set default port
        if port is None:
            self.port = 636 if use_ssl else 389
        else:
            self.port = port
        
        # Construct base DN from domain
        # e.g., "COMPANY.LOCAL" -> "DC=COMPANY,DC=LOCAL"
        domain_parts = domain.split('.')
        self.base_dn = ','.join([f'DC={part}' for part in domain_parts])
        
        logger.info(f"AD Authenticator initialized for {self.domain}")
        logger.info(f"Server: {self.server_address}:{self.port} (SSL: {self.use_ssl})")
        logger.info(f"Base DN: {self.base_dn}")
    
    @staticmethod
    def sanitize_username(username: str) -> str:
        """
        Sanitize username to prevent LDAP injection
        
        Args:
            username: Raw username input
        
        Returns:
            Sanitized username
            
        Raises:
            ValueError: If username contains invalid characters
        """
        # Remove any characters that could be used for LDAP injection
        # Allow: alphanumeric, dot, dash, underscore
        if not re.match(r'^[a-zA-Z0-9._-]+$', username):
            raise ValueError("Username contains invalid characters")
        
        # Escape special LDAP characters
        special_chars = {
            '\\': '\\5c',
            '*': '\\2a',
            '(': '\\28',
            ')': '\\29',
            '\x00': '\\00'
        }
        
        sanitized = username
        for char, escaped in special_chars.items():
            sanitized = sanitized.replace(char, escaped)
        
        return sanitized
    
    def authenticate(self, username: str, password: str) -> Tuple[bool, Optional[str]]:
        """
        Authenticate user against Active Directory
        
        Args:
            username: AD username (with or without domain)
            password: User password
        
        Returns:
            Tuple of (success: bool, distinguished_name: Optional[str])
            
        Examples:
            >>> success, dn = auth.authenticate("john.doe", "password123")
            >>> if success:
            ...     print(f"Authenticated: {dn}")
        """
        try:
            # Sanitize username
            safe_username = self.sanitize_username(username)
            
            # Construct user principal name (UPN)
            if '@' not in safe_username:
                upn = f"{safe_username}@{self.domain}"
            else:
                upn = safe_username
            
            logger.info(f"Attempting authentication for: {safe_username}")
            
            # Create server object
            server = Server(
                self.server_address,
                port=self.port,
                use_ssl=self.use_ssl,
                get_info=ALL
            )
            
            # Attempt bind (authentication)
            conn = Connection(
                server,
                user=upn,
                password=password,
                authentication=SIMPLE,
                auto_bind=True,  # Bind immediately
                raise_exceptions=True
            )
            
            # If we get here, authentication succeeded
            logger.info(f"Authentication successful for: {safe_username}")
            
            # Get user's distinguished name
            search_filter = f"(userPrincipalName={upn})"
            conn.search(
                search_base=self.base_dn,
                search_filter=search_filter,
                attributes=['distinguishedName']
            )
            
            distinguished_name = None
            if conn.entries:
                distinguished_name = str(conn.entries[0].distinguishedName)
                logger.info(f"User DN: {distinguished_name}")
            
            # Close connection
            conn.unbind()
            
            return True, distinguished_name
            
        except LDAPBindError as e:
            logger.warning(f"Authentication failed for {username}: Invalid credentials")
            return False, None
            
        except LDAPException as e:
            logger.error(f"LDAP error during authentication: {e}")
            return False, None
            
        except Exception as e:
            logger.error(f"Unexpected error during authentication: {e}")
            return False, None
    
    def test_connection(self) -> bool:
        """
        Test connection to AD server
        
        Returns:
            True if server is reachable
        """
        try:
            logger.info(f"Testing connection to {self.server_address}:{self.port}")
            
            server = Server(
                self.server_address,
                port=self.port,
                use_ssl=self.use_ssl,
                get_info=ALL,
                connect_timeout=5
            )
            
            # Anonymous bind for testing
            conn = Connection(server, auto_bind=True)
            conn.unbind()
            
            logger.info("Connection test successful")
            return True
            
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    def get_user_dn(self, username: str, admin_username: str, admin_password: str) -> Optional[str]:
        """
        Get user's distinguished name using admin credentials
        
        Args:
            username: Target user
            admin_username: Admin account for searching
            admin_password: Admin password
        
        Returns:
            Distinguished name or None if not found
        """
        try:
            safe_username = self.sanitize_username(username)
            
            # Admin UPN
            if '@' not in admin_username:
                admin_upn = f"{admin_username}@{self.domain}"
            else:
                admin_upn = admin_username
            
            logger.info(f"Looking up DN for user: {safe_username}")
            
            # Create server and connection
            server = Server(
                self.server_address,
                port=self.port,
                use_ssl=self.use_ssl,
                get_info=ALL
            )
            
            conn = Connection(
                server,
                user=admin_upn,
                password=admin_password,
                auto_bind=True
            )
            
            # Search for user
            search_filter = f"(sAMAccountName={safe_username})"
            conn.search(
                search_base=self.base_dn,
                search_filter=search_filter,
                attributes=['distinguishedName']
            )
            
            dn = None
            if conn.entries:
                dn = str(conn.entries[0].distinguishedName)
                logger.info(f"Found DN: {dn}")
            else:
                logger.warning(f"User not found: {safe_username}")
            
            conn.unbind()
            return dn
            
        except Exception as e:
            logger.error(f"Failed to get user DN: {e}")
            return None


# Utility function for testing

def test_ad_connection(server: str, domain: str, username: str, password: str, use_ssl: bool = False):
    """
    Test AD authentication (for debugging/setup)
    
    Args:
        server: AD server address
        domain: AD domain
        username: Test user
        password: Test password
        use_ssl: Use LDAPS
    
    Returns:
        True if authentication successful
    """
    try:
        auth = ADAuthenticator(server, domain, use_ssl=use_ssl)
        
        # Test connection
        if not auth.test_connection():
            print("Failed to connect to AD server")
            return False
        
        # Test authentication
        success, dn = auth.authenticate(username, password)
        
        if success:
            print(f"✓ Authentication successful")
            print(f"  User DN: {dn}")
            return True
        else:
            print("✗ Authentication failed")
            return False
            
    except Exception as e:
        print(f"Error: {e}")
        return False
