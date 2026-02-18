"""
Secure Storage Module using Windows Data Protection API (DPAPI)

This module provides secure storage for sensitive data (private keys)
using Windows DPAPI for encryption at rest.

DPAPI automatically uses the user's Windows credentials to encrypt/decrypt data,
providing OS-level protection without requiring additional password management.

Features:
- Encrypt sensitive data using user's Windows credentials
- Decrypt data (only accessible by the same user on the same machine)
- File-based storage for encrypted keys
- Automatic key protection without user interaction

Security Notes:
- Data can only be decrypted by the same Windows user on the same machine
- Provides protection against offline attacks and disk theft
- Does NOT protect against attacks by the logged-in user
- Backup/restore requires the user's Windows password
"""

import win32crypt
import logging
import os
import json
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class SecureStorage:
    """
    Windows DPAPI-based secure storage for sensitive data
    
    This class provides methods to encrypt and store sensitive information
    (like CP-ABE private keys) using Windows Data Protection API.
    """
    
    def __init__(self, storage_dir: Optional[str] = None):
        """
        Initialize secure storage
        
        Args:
            storage_dir: Directory for storing encrypted data
                        Default: %LOCALAPPDATA%\\ABE-CP\\keys
        """
        if storage_dir is None:
            # Use Windows local app data folder
            local_app_data = os.getenv('LOCALAPPDATA')
            storage_dir = os.path.join(local_app_data, 'ABE-CP', 'keys')
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Secure storage initialized: {self.storage_dir}")
    
    def protect_data(self, plaintext: bytes, description: str = "ABE-CP Protected Data") -> bytes:
        """
        Encrypt data using Windows DPAPI
        
        Args:
            plaintext: Data to encrypt
            description: Optional description (for Windows credential manager)
        
        Returns:
            Encrypted data (can only be decrypted by same user on this machine)
        """
        try:
            if not plaintext:
                raise ValueError("Plaintext cannot be empty")
            
            logger.debug(f"Protecting {len(plaintext)} bytes with DPAPI")
            
            # Use DPAPI to encrypt
            encrypted_data = win32crypt.CryptProtectData(
                plaintext,
                description,
                None,  # Optional entropy (additional secret)
                None,  # Reserved
                None,  # Prompt struct (for UI prompts)
                0      # Flags (0 = current user)
            )
            
            logger.debug(f"Data protected, encrypted size: {len(encrypted_data)} bytes")
            return encrypted_data
            
        except Exception as e:
            logger.error(f"DPAPI encryption failed: {e}")
            raise
    
    def unprotect_data(self, encrypted_data: bytes) -> bytes:
        """
        Decrypt data using Windows DPAPI
        
        Args:
            encrypted_data: DPAPI-encrypted data
        
        Returns:
            Decrypted plaintext
            
        Raises:
            Exception: If decryption fails (wrong user, wrong machine, corrupted data)
        """
        try:
            if not encrypted_data:
                raise ValueError("Encrypted data cannot be empty")
            
            logger.debug(f"Unprotecting {len(encrypted_data)} bytes with DPAPI")
            
            # Use DPAPI to decrypt
            description, decrypted_data = win32crypt.CryptUnprotectData(
                encrypted_data,
                None,  # Optional entropy (must match encryption)
                None,  # Reserved
                None,  # Prompt struct
                0      # Flags
            )
            
            logger.debug(f"Data unprotected, plaintext size: {len(decrypted_data)} bytes")
            return decrypted_data
            
        except Exception as e:
            logger.error(f"DPAPI decryption failed: {e}")
            raise
    
    def save_private_key(self, username: str, private_key_data: str) -> None:
        """
        Save user's CP-ABE private key securely
        
        Args:
            username: User identifier (typically AD username)
            private_key_data: Serialized private key (base64 string)
        """
        try:
            logger.info(f"Saving private key for user: {username}")
            
            # Create key metadata
            key_info = {
                'username': username,
                'private_key': private_key_data,
                'version': '1.0'
            }
            
            # Serialize to JSON
            json_data = json.dumps(key_info, indent=2)
            plaintext_bytes = json_data.encode('utf-8')
            
            # Encrypt with DPAPI
            encrypted_data = self.protect_data(
                plaintext_bytes,
                description=f"ABE-CP Private Key for {username}"
            )
            
            # Save to file
            key_file = self.storage_dir / f"{username}.key"
            with open(key_file, 'wb') as f:
                f.write(encrypted_data)
            
            # Set restrictive file permissions (Windows)
            # Only the current user can read
            os.chmod(key_file, 0o600)
            
            logger.info(f"Private key saved securely: {key_file}")
            
        except Exception as e:
            logger.error(f"Failed to save private key: {e}")
            raise
    
    def load_private_key(self, username: str) -> Optional[str]:
        """
        Load user's CP-ABE private key
        
        Args:
            username: User identifier
        
        Returns:
            Serialized private key (base64 string) or None if not found
        """
        try:
            key_file = self.storage_dir / f"{username}.key"
            
            if not key_file.exists():
                logger.warning(f"Private key not found for user: {username}")
                return None
            
            logger.info(f"Loading private key for user: {username}")
            
            # Read encrypted file
            with open(key_file, 'rb') as f:
                encrypted_data = f.read()
            
            # Decrypt with DPAPI
            plaintext_bytes = self.unprotect_data(encrypted_data)
            
            # Deserialize JSON
            json_data = plaintext_bytes.decode('utf-8')
            key_info = json.loads(json_data)
            
            # Validate
            if key_info.get('username') != username:
                raise ValueError("Username mismatch in stored key")
            
            private_key = key_info.get('private_key')
            if not private_key:
                raise ValueError("Invalid key file format")
            
            logger.info(f"Private key loaded successfully for: {username}")
            return private_key
            
        except FileNotFoundError:
            logger.warning(f"Private key file not found: {username}")
            return None
        except Exception as e:
            logger.error(f"Failed to load private key: {e}")
            raise
    
    def delete_private_key(self, username: str) -> bool:
        """
        Delete user's private key
        
        Args:
            username: User identifier
        
        Returns:
            True if deleted, False if not found
        """
        try:
            key_file = self.storage_dir / f"{username}.key"
            
            if not key_file.exists():
                logger.warning(f"Key file not found for deletion: {username}")
                return False
            
            # Secure delete (overwrite before removing)
            file_size = key_file.stat().st_size
            with open(key_file, 'wb') as f:
                f.write(b'\x00' * file_size)
            
            key_file.unlink()
            
            logger.info(f"Private key deleted securely: {username}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete private key: {e}")
            raise
    
    def list_stored_keys(self) -> list[str]:
        """
        List all usernames with stored keys
        
        Returns:
            List of usernames
        """
        try:
            key_files = self.storage_dir.glob("*.key")
            usernames = [f.stem for f in key_files]
            
            logger.info(f"Found {len(usernames)} stored keys")
            return usernames
            
        except Exception as e:
            logger.error(f"Failed to list keys: {e}")
            return []
    
    def save_public_key(self, public_key_data: str) -> None:
        """
        Save CP-ABE public key (cached from Key Authority)
        
        Args:
            public_key_data: Serialized public key
        """
        try:
            logger.info("Saving public key")
            
            # Public key doesn't need DPAPI protection (it's public)
            # But we store it in our secure directory for organization
            pk_file = self.storage_dir / "public_key.json"
            
            with open(pk_file, 'w') as f:
                json.dump({'public_key': public_key_data, 'version': '1.0'}, f, indent=2)
            
            logger.info(f"Public key saved: {pk_file}")
            
        except Exception as e:
            logger.error(f"Failed to save public key: {e}")
            raise
    
    def load_public_key(self) -> Optional[str]:
        """
        Load cached public key
        
        Returns:
            Serialized public key or None if not found
        """
        try:
            pk_file = self.storage_dir / "public_key.json"
            
            if not pk_file.exists():
                logger.warning("Cached public key not found")
                return None
            
            with open(pk_file, 'r') as f:
                data = json.load(f)
            
            public_key = data.get('public_key')
            logger.info("Public key loaded from cache")
            return public_key
            
        except Exception as e:
            logger.error(f"Failed to load public key: {e}")
            return None


# Utility function for secure string cleanup

def secure_delete_string(secret: str) -> None:
    """
    Attempt to securely delete sensitive string from memory
    
    Args:
        secret: Sensitive string to clear
    
    Note:
        Python strings are immutable, so this is best-effort.
        For truly sensitive data, use bytes instead.
    """
    try:
        # This won't actually overwrite the string in memory (immutable)
        # but it's a good practice to delete the reference
        del secret
        logger.debug("Secret reference deleted")
    except Exception as e:
        logger.warning(f"Failed to delete secret: {e}")
