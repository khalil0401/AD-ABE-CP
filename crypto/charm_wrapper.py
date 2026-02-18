"""
CP-ABE Wrapper - Windows Compatible Version

Uses SimplePolicyABE (standard cryptography) instead of charm-crypto.
Provides API-compatible interface with the original charm_wrapper.
"""

import logging
from typing import Tuple, Dict, List

# Use simple ABE implementation (Windows-compatible)
from crypto.simple_abe import SimplePolicyABE

logger = logging.getLogger(__name__)

# For API compatibility
CHARM_AVAILABLE = True  # Now using simple_abe instead


class CharmCPABE:
    """CP-ABE wrapper using SimplePolicyABE (Windows-compatible)"""
    
    def __init__(self, curve: str = 'SS512'):
        """
        Initialize CP-ABE
        
        Args:
            curve: Ignored (for API compatibility with charm version)
        """
        self.abe = SimplePolicyABE()
        logger.info("CP-ABE initialized with SimplePolicyABE (Windows-compatible)")
    
    def generate_keys(self) -> Tuple[Dict, Dict]:
        """
        Generate master public and secret keys
        
        Returns:
            (public_key, master_secret_key)
        """
        return self.abe.generate_keys()
    
    def generate_private_key(self, master_secret_key: Dict, attributes: List[str]) -> Dict:
        """
        Generate user private key from attributes
        
        Args:
            master_secret_key: Master secret key
            attributes: List of user attributes (AD groups)
        
        Returns:
            User private key
        """
        return self.abe.generate_private_key(master_secret_key, attributes)
    
    def encrypt_aes_key(self, public_key: Dict, aes_key: bytes, policy: str) -> str:
        """
        Encrypt AES key with access policy
        
        Args:
            public_key: Public key
            aes_key: AES key to encrypt
            policy: Access policy string
        
        Returns:
            Serialized ciphertext
        """
        return self.abe.encrypt_aes_key(public_key, aes_key, policy)
    
    def decrypt_aes_key(self, public_key: Dict, private_key: Dict, ciphertext: str) -> bytes:
        """
        Decrypt AES key if policy satisfied
        
        Args:
            public_key: Public key
            private_key: User's private key
            ciphertext: Encrypted ciphertext
        
        Returns:
            Decrypted AES key
        
        Raises:
            ValueError: If policy not satisfied
        """
        return self.abe.decrypt_aes_key(public_key, private_key, ciphertext)
    
    def setup(self) -> Tuple[Dict, Dict]:
        """
        Generate master public and secret keys (API compatibility method)
        
        Returns:
            (public_key, master_secret_key)
        """
        return self.generate_keys()
    
    def keygen(self, public_key: Dict, master_secret_key: Dict, attributes: List[str]) -> Dict:
        """
        Generate user private key from attributes (API compatibility method)
        
        Args:
            public_key: Public key (not used in simple_abe)
            master_secret_key: Master secret key
            attributes: List of user attributes (AD groups)
        
        Returns:
            User private key
        """
        return self.generate_private_key(master_secret_key, attributes)
    
    def serialize_key(self, key: Dict) -> str:
        """Serialize key to string"""
        return self.abe.serialize_key(key)
    
    def deserialize_key(self, key_str: str) -> Dict:
        """Deserialize key from string"""
        return self.abe.deserialize_key(key_str)
