"""
AD-Integrated CP-ABE File Encryption System - Client Application
Main entry point with simplified CLI interface

For full GUI implementation, see gui/ folder.
"""

import sys
import os
import logging
from pathlib import Path

# Add parent to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from client.ad_integration.ad_auth import ADAuthenticator
from client.ad_integration.group_extractor import ADGroupExtractor
from client.core.ka_client import KeyAuthorityClient
from client.core.policy_validator import PolicyValidator
from client.core.crypto_engine import EncryptionEngine, DecryptionEngine
from client.core.audit_logger import AuditLogger
from crypto.secure_storage import SecureStorage

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class ABEClient:
    """Main client application controller"""
    
    def __init__(self, ad_server: str, ad_domain: str, ka_server_url: str, ka_api_token: str = None):
        """
        Initialize ABE client
        
        Args:
            ad_server: Active Directory server address
            ad_domain: AD domain name
            ka_server_url: Key Authority server URL
            ka_api_token: API token for Key Authority
        """
        self.ad_auth = ADAuthenticator(ad_server, ad_domain, use_ssl=False)
        self.group_extractor = ADGroupExtractor(ad_server, ad_domain, use_ssl=False)
        self.ka_client = KeyAuthorityClient(ka_server_url, ka_api_token, verify_ssl=False)
        self.secure_storage = SecureStorage()
        self.audit_logger = AuditLogger()
        
        self.current_user = None
        self.user_groups = []
        self.public_key = None
        self.private_key = None
        
        logger.info("ABE Client initialized")
    
    def login(self, username: str, password: str) -> bool:
        """
        Authenticate user and retrieve keys
        
        Args:
            username: AD username
            password: Password
        
        Returns:
            True if login successful
        """
        try:
            logger.info(f"Logging in user: {username}")
            
            # Step 1: Authenticate with AD
            success, dn = self.ad_auth.authenticate(username, password)
            
            if not success:
                logger.error("Authentication failed")
                self.audit_logger.log_event('LOGIN', username=username, status='FAILED', details='Invalid credentials')
                return False
            
            self.current_user = username
            logger.info(f"Authentication successful: {dn}")
            
            # Step 2: Extract user groups
            self.user_groups = self.group_extractor.get_user_groups(username, password, include_nested=True)
            logger.info(f"Extracted {len(self.user_groups)} groups")
            
            # Step 3: Get public key from Key Authority
            self.public_key = self.ka_client.get_public_key()
            
            if not self.public_key:
                logger.error("Failed to retrieve public key")
                return False
            
            # Cache public key
            self.secure_storage.save_public_key(self.public_key)
            
            # Step 4: Get or generate private key
            cached_private_key = self.secure_storage.load_private_key(username)
            
            if cached_private_key:
                logger.info("Using cached private key")
                self.private_key = cached_private_key
            else:
                logger.info("Generating new private key")
                self.private_key = self.ka_client.generate_private_key(username, self.user_groups)
                
                if self.private_key:
                    self.secure_storage.save_private_key(username, self.private_key)
            
            # Log successful login
            self.audit_logger.log_event('LOGIN', username=username, status='SUCCESS')
            
            logger.info(f"Login complete for: {username}")
            return True
            
        except Exception as e:
            logger.error(f"Login failed: {e}")
            return False
    
    def encrypt_file(self, input_file: str, policy: str, output_dir: str = None) -> dict:
        """
        Encrypt file with access policy
        
        Args:
            input_file: File to encrypt
            policy: CP-ABE policy
            output_dir: Output directory
        
        Returns:
            Dict with encrypted file paths
        """
        try:
            if not self.current_user:
                raise Exception("Not logged in")
            
            logger.info(f"Encrypting file: {input_file}")
            logger.info(f"Policy: {policy}")
            
            # Validate policy
            validator = PolicyValidator(self.user_groups)
            valid, error = validator.validate(policy)
            
            if not valid:
                raise ValueError(f"Invalid policy: {error}")
            
            # Encrypt
            engine = EncryptionEngine()
            result = engine.encrypt_file(input_file, policy, self.public_key, output_dir)
            
            # Log
            self.audit_logger.log_event(
                'ENCRYPT',
                username=self.current_user,
                filename=Path(input_file).name,
                policy=policy,
                status='SUCCESS'
            )
            
            logger.info("Encryption successful")
            return result
            
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            self.audit_logger.log_event(
                'ENCRYPT',
                username=self.current_user,
                filename=Path(input_file).name if input_file else None,
                policy=policy if 'policy' in locals() else None,
                status='FAILED',
                details=str(e)
            )
            raise
    
    def decrypt_file(self, enc_file: str, abe_file: str, output_file: str = None) -> str:
        """
        Decrypt file if policy satisfied
        
        Args:
            enc_file: Encrypted file
            abe_file: ABE ciphertext file
            output_file: Output path
        
        Returns:
            Path to decrypted file
        """
        try:
            if not self.current_user or not self.private_key:
                raise Exception("Not logged in or private key not available")
            
            logger.info(f"Decrypting file: {enc_file}")
            
            # Decrypt
            engine = DecryptionEngine()
            result = engine.decrypt_file(enc_file, abe_file, self.public_key, self.private_key, output_file)
            
            # Log success
            self.audit_logger.log_event(
                'DECRYPT',
                username=self.current_user,
                filename=Path(enc_file).name,
                status='SUCCESS'
            )
            
            logger.info("Decryption successful")
            return result
            
        except ValueError as e:
            # Policy not satisfied
            logger.warning(f"Access denied: {e}")
            self.audit_logger.log_event(
                'DECRYPT',
                username=self.current_user,
                filename=Path(enc_file).name,
                status='ACCESS_DENIED',
                details=str(e)
            )
            raise
            
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            self.audit_logger.log_event(
                'DECRYPT',
                username=self.current_user,
                filename=Path(enc_file).name if enc_file else None,
                status='FAILED',
                details=str(e)
            )
            raise


def main():
    """Simple CLI interface for testing"""
    print("=== AD-Integrated CP-ABE File Encryption System ===\n")
    
    # Configuration (in production, use config file)
    AD_SERVER = "dc.company.local"  # Change to your AD server
    AD_DOMAIN = "COMPANY.LOCAL"  # Change to your domain
    KA_SERVER = "https://localhost:5000"  # Key Authority server URL
    KA_API_TOKEN = "your-api-token"  # Change in production
    
    client = ABEClient(AD_SERVER, AD_DOMAIN, KA_SERVER, KA_API_TOKEN)
    
    # Login
    print("Login to Active Directory:")
    username = input("Username: ")
    password = input("Password: ")
    
    if not client.login(username, password):
        print("Login failed!")
        return
    
    print(f"\n✓ Login successful!")
    print(f"Your groups: {', '.join(client.user_groups)}\n")
    
    # Main loop
    while True:
        print("\nOptions:")
        print("1. Encrypt file")
        print("2. Decrypt file")
        print("3. View audit logs")
        print("4. Exit")
        
        choice = input("\nChoice: ")
        
        if choice == '1':
            file_path = input("File to encrypt: ")
            policy = input("Access policy (e.g., IT_ADMIN AND FINANCE): ")
            
            try:
                result = client.encrypt_file(file_path, policy)
                print(f"\n✓ Encryption successful!")
                print(f"  Encrypted file: {result['encrypted_file']}")
                print(f"  ABE file: {result['abe_file']}")
                print(f"  Metadata: {result['metadata_file']}")
            except Exception as e:
                print(f"\n✗ Encryption failed: {e}")
        
        elif choice == '2':
            enc_file = input("Encrypted file (.enc): ")
            abe_file = input("ABE file (.abe): ")
            
            try:
                result = client.decrypt_file(enc_file, abe_file)
                print(f"\n✓ Decryption successful!")
                print(f"  Decrypted file: {result}")
            except ValueError as e:
                print(f"\n✗ Access Denied: {e}")
            except Exception as e:
                print(f"\n✗ Decryption failed: {e}")
        
        elif choice == '3':
            logs = client.audit_logger.get_logs(limit=10)
            print("\n=== Recent Audit Logs ===")
            for log in logs:
                print(f"{log['timestamp']} | {log['event_type']} | {log['username']} | {log['status']}")
        
        elif choice == '4':
            print("Goodbye!")
            break


if __name__ == '__main__':
    main()
