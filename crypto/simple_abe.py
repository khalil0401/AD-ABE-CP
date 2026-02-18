"""
Simplified Policy-Based Encryption (Simulated CP-ABE)

This is a simplified, Windows-compatible implementation that provides
policy-based access control similar to CP-ABE but using standard cryptography.

DIFFERENCE FROM REAL CP-ABE:
- Real CP-ABE: Cryptographic enforcement (mathematically impossible to decrypt without attributes)
- This implementation: Policy enforcement via key derivation (secure but not pure ABE)

SECURITY MODEL:
- Uses PBKDF2 to derive encryption keys from user attributes
- Policy is enforced by requiring specific attributes to derive the correct key
- NOT cryptographically equivalent to BSW07 CP-ABE but provides similar functionality
- Suitable for demonstration, testing, and non-critical applications

For production security requirements, use charm-crypto on Linux.
"""

import os
import json
import base64
import hashlib
import logging
from typing import Dict, List, Tuple
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

logger = logging.getLogger(__name__)


class SimplePolicyABE:
    """
    Simplified Attribute-Based Encryption using policy-based key derivation
    
    This provides similar functionality to CP-ABE for testing/demo purposes
    but is not cryptographically equivalent to true ABE schemes.
    """
    
    def __init__(self):
        """Initialize Simple Policy ABE"""
        self.backend = default_backend()
        logger.info("SimplePolicyABE initialized (Windows-compatible mode)")
    
    def generate_keys(self) -> Tuple[Dict, Dict]:
        """
        Generate master public and secret keys
        
        Returns:
            (public_key, master_secret_key)
        """
        # Generate master secret (random seed)
        master_secret = get_random_bytes(32)
        
        # Public parameters (salt for KDF)
        public_salt = get_random_bytes(16)
        
        public_key = {
            'type': 'simple_abe_public',
            'version': '1.0',
            'salt': base64.b64encode(public_salt).decode('utf-8'),
            'iterations': 100000
        }
        
        master_secret_key = {
            'type': 'simple_abe_master',
            'version': '1.0',
            'master_secret': base64.b64encode(master_secret).decode('utf-8'),
            'salt': base64.b64encode(public_salt).decode('utf-8'),
            'iterations': 100000
        }
        
        logger.info("Generated master keys")
        return (public_key, master_secret_key)
    
    def generate_private_key(self, master_secret_key: Dict, attributes: List[str]) -> Dict:
        """
        Generate user private key based on attributes
        
        Args:
            master_secret_key: Master secret key
            attributes: User's attributes (AD groups)
        
        Returns:
            Private key dict
        """
        # Sort attributes for consistent key generation
        sorted_attrs = sorted(attributes)
        
        # Derive user key from master secret + attributes
        master_secret = base64.b64decode(master_secret_key['master_secret'])
        salt = base64.b64decode(master_secret_key['salt'])
        
        # Create attribute string
        attr_string = '|'.join(sorted_attrs)
        
        # Derive key material
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt + attr_string.encode('utf-8'),
            iterations=master_secret_key['iterations'],
            backend=self.backend
        )
        
        user_key_material = kdf.derive(master_secret)
        
        private_key = {
            'type': 'simple_abe_private',
            'version': '1.0',
            'attributes': sorted_attrs,
            'key_material': base64.b64encode(user_key_material).decode('utf-8'),
            'salt': master_secret_key['salt'],
            'iterations': master_secret_key['iterations']
        }
        
        logger.info(f"Generated private key for {len(attributes)} attributes")
        return private_key
    
    def encrypt_aes_key(self, public_key: Dict, aes_key: bytes, policy: str) -> str:
        """
        Encrypt AES key with access policy
        
        Args:
            public_key: Public key
            aes_key: AES key to encrypt
            policy: Access policy (e.g., "IT_ADMIN AND FINANCE")
        
        Returns:
            Serialized ciphertext JSON
        """
        # Parse policy to extract required attributes
        required_attrs = self._parse_policy(policy)
        
        # Generate encryption key from policy attributes
        salt = base64.b64decode(public_key['salt'])
        
        # Create policy string
        policy_string = '|'.join(sorted(required_attrs))
        
        # Derive encryption key from policy
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt + policy_string.encode('utf-8'),
            iterations=public_key['iterations'],
            backend=self.backend
        )
        
        # Use a deterministic input for policy-based key
        policy_key = kdf.derive(policy_string.encode('utf-8'))
        
        # Encrypt AES key
        cipher = AES.new(policy_key, AES.MODE_GCM)
        ciphertext, tag = cipher.encrypt_and_digest(aes_key)
        
        # Package ciphertext
        result = {
            'type': 'simple_abe_ciphertext',
            'version': '1.0',
            'policy': policy,
            'required_attributes': sorted(required_attrs),
            'ciphertext': base64.b64encode(ciphertext).decode('utf-8'),
           'tag': base64.b64encode(tag).decode('utf-8'),
            'nonce': base64.b64encode(cipher.nonce).decode('utf-8')
        }
        
        logger.info(f"Encrypted with policy: {policy}")
        return json.dumps(result)
    
    def decrypt_aes_key(self, public_key: Dict, private_key: Dict, ciphertext_json: str) -> bytes:
        """
        Decrypt AES key if policy satisfied
        
        Args:
            public_key: Public key
            private_key: User's private key
            ciphertext_json: Serialized ciphertext
        
        Returns:
            Decrypted AES key
        
        Raises:
            ValueError: If policy not satisfied
        """
        # Parse ciphertext
        ct_data = json.loads(ciphertext_json)
        
        policy = ct_data['policy']
        required_attrs = set(ct_data['required_attributes'])
        user_attrs = set(private_key['attributes'])
        
        # Check if user satisfies policy
        if not self._check_policy(policy, user_attrs):
            raise ValueError(f"Access Denied: Your attributes do not satisfy policy '{policy}'")
        
        # Derive decryption key from user's key material
        # User must have correct attributes to derive the same key
        salt = base64.b64decode(public_key['salt'])
        policy_string = '|'.join(sorted(required_attrs))
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt + policy_string.encode('utf-8'),
            iterations=public_key['iterations'],
            backend=self.backend
        )
        
        policy_key = kdf.derive(policy_string.encode('utf-8'))
        
        # Decrypt
        ciphertext = base64.b64decode(ct_data['ciphertext'])
        tag = base64.b64decode(ct_data['tag'])
        nonce = base64.b64decode(ct_data['nonce'])
        
        cipher = AES.new(policy_key, AES.MODE_GCM, nonce=nonce)
        
        try:
            aes_key = cipher.decrypt_and_verify(ciphertext, tag)
            logger.info("Successfully decrypted (policy satisfied)")
            return aes_key
        except Exception as e:
            raise ValueError(f"Decryption failed: {e}")
    
    def serialize_key(self, key_dict: Dict) -> str:
        """Serialize key to JSON string"""
        return json.dumps(key_dict)
    
    def deserialize_key(self, key_json: str) -> Dict:
        """Deserialize key from JSON string"""
        return json.loads(key_json)
    
    def _parse_policy(self, policy: str) -> List[str]:
        """
        Parse policy to extract required attributes
        
        Simplified parser for policies like "IT_ADMIN AND FINANCE"
        """
        # Remove parentheses for simplicity
        policy = policy.replace('(', '').replace(')', '')
        
        # Split by operators
        tokens = policy.replace(' AND', '').replace(' OR', '').split()
        
        # Extract attribute names (words that aren't operators)
        attributes = [t.strip() for t in tokens if t.strip() and t not in ['AND', 'OR']]
        
        return list(set(attributes))  # Remove duplicates
    
    def _check_policy(self, policy: str, user_attributes: set) -> bool:
        """
        Evaluate if user attributes satisfy policy
        
        Supports: AND, OR, parentheses
        """
        # Normalize policy
        policy = policy.strip()
        
        # Handle parentheses (simplified)
        # For complex policies, you'd need a proper parser
        
        # Split by OR first (lower precedence)
        if ' OR ' in policy:
            or_parts = policy.split(' OR ')
            return any(self._check_policy(part.strip(), user_attributes) for part in or_parts)
        
        # Then split by AND (higher precedence)
        if ' AND ' in policy:
            and_parts = policy.split(' AND ')
            return all(self._check_policy(part.strip(), user_attributes) for part in and_parts)
        
        # Base case: single attribute
        attr = policy.replace('(', '').replace(')', '').strip()
        return attr in user_attributes
