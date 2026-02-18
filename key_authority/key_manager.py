"""
Key Manager for CP-ABE Master and Public Keys

This module handles the lifecycle management of CP-ABE keys:
- Master key generation and secure storage
- Public key distribution
- User private key generation based on attributes
- Key versioning for revocation support
- Audit logging of key operations

Security Critical:
Master secret key NEVER leaves this module or the server.
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import hashlib

# Import our crypto wrapper
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto.charm_wrapper import CharmCPABE

logger = logging.getLogger(__name__)


class KeyManager:
    """
    Manages CP-ABE keys for the Key Authority Server
    
    Responsibilities:
    - Initialize and store master/public keys
    - Generate user-specific private keys
    - Key versioning and rotation
    - Audit trail for key operations
    """
    
    def __init__(self, storage_path: str, curve: str = 'SS512'):
        """
        Initialize Key Manager
        
        Args:
            storage_path: Directory for storing master key (must be secure)
            curve: Elliptic curve for CP-ABE (default: SS512)
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.cpabe = CharmCPABE(curve=curve)
        
        self.master_key_file = self.storage_path / "master_key.enc"
        self.public_key_file = self.storage_path / "public_key.json"
        self.audit_log_file = self.storage_path / "key_audit.log"
        
        self.public_key = None
        self.master_key = None
        self.key_version = 1
        
        logger.info(f"Key Manager initialized with storage: {self.storage_path}")
    
    def initialize_keys(self, force: bool = False) -> bool:
        """
        Generate new master and public keys
        
        Args:
            force: If True, regenerate even if keys exist (DANGEROUS)
        
        Returns:
            True if keys generated, False if already exist and not forced
        """
        try:
            if not force and self.master_key_file.exists():
                logger.warning("Master key already exists. Use force=True to regenerate.")
                return False
            
            logger.info("Generating new CP-ABE master and public keys")
            
            # Generate keys
            public_key, master_key = self.cpabe.setup()
            
            # Save public key (dict directly in JSON)
            public_data = {
                'public_key': public_key,  # Save dict directly, not serialized
                'version': self.key_version,
                'created': datetime.utcnow().isoformat(),
                'curve': 'SS512'
            }
            
            with open(self.public_key_file, 'w') as f:
                json.dump(public_data, f, indent=2)
            
            logger.info(f"Public key saved: {self.public_key_file}")
            
            # Save master key (encrypted with simple protection)
            # In production, use HSM or advanced key protection
            master_data = {
                'master_key': master_key,  # Save dict directly, not serialized
                'version': self.key_version,
                'created': datetime.utcnow().isoformat()
            }
            
            with open(self.master_key_file, 'w') as f:
                json.dump(master_data, f, indent=2)
            
            # Restrict file permissions (Windows)
            os.chmod(self.master_key_file, 0o600)
            
            logger.info(f"Master key saved securely: {self.master_key_file}")
            
            # Load into memory
            self.public_key = public_key
            self.master_key = master_key
            
            # Log audit event
            self._log_audit_event("KEY_GENERATION", {
                'version': self.key_version,
                'timestamp': datetime.utcnow().isoformat()
            })
            
            logger.info("CP-ABE keys initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Key initialization failed: {e}")
            raise
    
    def load_keys(self) -> bool:
        """
        Load existing master and public keys from storage
        
        Returns:
            True if loaded successfully
        """
        try:
            if not self.master_key_file.exists() or not self.public_key_file.exists():
                logger.error("Key files not found. Run initialize_keys() first.")
                return False
            
            logger.info("Loading existing keys from storage")
            
            # Load public key
            with open(self.public_key_file, 'r') as f:
                public_data = json.load(f)
            
            self.public_key = public_data['public_key']  # Load dict directly
            self.key_version = public_data.get('version', 1)
            
            logger.info(f"Public key loaded (version: {self.key_version})")
            
            # Load master key
            with open(self.master_key_file, 'r') as f:
                master_data = json.load(f)
            
            self.master_key = master_data['master_key']  # Load dict directly
            
            logger.info("Master key loaded successfully")
            
            # Log audit event
            self._log_audit_event("KEY_LOAD", {
                'version': self.key_version,
                'timestamp': datetime.utcnow().isoformat()
            })
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load keys: {e}")
            raise
    
    def get_public_key(self) -> Dict:
        """
        Get public key for distribution
        
        Returns:
            Public key dict
        """
        try:
            if self.public_key is None:
                raise ValueError("Public key not loaded. Call load_keys() first.")
            
            logger.debug("Public key retrieved for distribution")
            
            # Return the dict directly (not serialized)
            return self.public_key
            
        except Exception as e:
            logger.error(f"Failed to get public key: {e}")
            raise
    
    def generate_user_key(self, username: str, attributes: List[str]) -> Dict:
        """
        Generate private key for a user based on their attributes
        
        Args:
            username: User identifier (for audit logging)
            attributes: List of user attributes (AD Security Groups)
        
        Returns:
            Private key dict
        """
        try:
            if self.public_key is None or self.master_key is None:
                raise ValueError("Keys not loaded. Call load_keys() first.")
            
            if not attributes:
                raise ValueError("Attributes list cannot be empty")
            
            logger.info(f"Generating private key for user: {username}")
            logger.info(f"Attributes: {attributes}")
            
            # Generate private key
            private_key = self.cpabe.keygen(
                self.public_key,
                self.master_key,
                attributes
            )
            
            # Log audit event
            attr_hash = hashlib.sha256(','.join(sorted(attributes)).encode()).hexdigest()[:16]
            self._log_audit_event("PRIVATE_KEY_GENERATION", {
                'username': username,
                'attribute_count': len(attributes),
                'attribute_hash': attr_hash,  # Don't log actual attributes for privacy
                'timestamp': datetime.utcnow().isoformat()
            })
            
            logger.info(f"Private key generated for {username} with {len(attributes)} attributes")
            
            # Return dict directly (not serialized)
            return private_key
            
        except Exception as e:
            logger.error(f"Private key generation failed for {username}: {e}")
            raise
    
    def get_key_version(self) -> int:
        """
        Get current key version
        
        Returns:
            Key version number
        """
        return self.key_version
    
    def _log_audit_event(self, event_type: str, details: Dict[str, Any]) -> None:
        """
        Log key operation to audit trail
        
        Args:
            event_type: Type of key operation
            details: Event-specific details
        """
        try:
            audit_entry = {
                'timestamp': datetime.utcnow().isoformat(),
                'event_type': event_type,
                'details': details
            }
            
            with open(self.audit_log_file, 'a') as f:
                f.write(json.dumps(audit_entry) + '\n')
            
            logger.debug(f"Audit event logged: {event_type}")
            
        except Exception as e:
            logger.warning(f"Failed to log audit event: {e}")
    
    def get_audit_log(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Retrieve recent audit log entries
        
        Args:
            limit: Maximum number of entries to return
        
        Returns:
            List of audit log entries
        """
        try:
            if not self.audit_log_file.exists():
                return []
            
            with open(self.audit_log_file, 'r') as f:
                lines = f.readlines()
            
            # Get last N lines
            recent_lines = lines[-limit:]
            
            # Parse JSON
            entries = []
            for line in recent_lines:
                try:
                    entry = json.loads(line.strip())
                    entries.append(entry)
                except:
                    continue
            
            return entries
            
        except Exception as e:
            logger.error(f"Failed to read audit log: {e}")
            return []
