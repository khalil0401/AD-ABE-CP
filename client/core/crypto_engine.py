"""
Encryption Engine

High-level file encryption workflow combining AES-256-GCM and CP-ABE.

Workflow:
file → AES encrypt → encrypt AES key with CP-ABE → save .enc, .abe, metadata
"""

import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from crypto.aes_crypto import AESCrypto
from crypto.charm_wrapper import CharmCPABE

logger = logging.getLogger(__name__)


class EncryptionEngine:
    """High-level file encryption using AES + CP-ABE"""
    
    def __init__(self):
        self.aes = AESCrypto()
        self.cpabe = CharmCPABE()
    
    def encrypt_file(self, input_file: str, policy: str, public_key_data: str, output_dir: Optional[str] = None) -> dict:
        """
        Encrypt file with CP-ABE policy
        
        Args:
            input_file: Path to plaintext file
            policy: CP-ABE access policy
            public_key_data: Serialized CP-ABE public key
            output_dir: Output directory (default: same as input)
        
        Returns:
            Dict with paths to encrypted files
        """
        try:
            input_path = Path(input_file)
            if not input_path.exists():
                raise FileNotFoundError(f"Input file not found: {input_file}")
            
            #Set output directory
            if output_dir is None:
                output_dir = input_path.parent
            else:
                output_dir = Path(output_dir)
                output_dir.mkdir(parents=True, exist_ok=True)
            
            base_name = input_path.stem
            
            # Output files
            enc_file = output_dir / f"{base_name}.enc"
            abe_file = output_dir / f"{base_name}.abe"
            meta_file = output_dir / f"{base_name}_metadata.json"
            
            logger.info(f"Encrypting: {input_file}")
            logger.info(f"Policy: {policy}")
            
            # Step 1: Generate AES key
            aes_key = self.aes.generate_key()
            
            # Step 2: Encrypt file with AES
            self.aes.encrypt_file(str(input_path), str(enc_file), aes_key)
            
            # Step 3: Use public key (already a dict, no need to deserialize)
            public_key = public_key_data if isinstance(public_key_data, dict) else self.cpabe.deserialize_key(public_key_data)
            
            # Step 4: Encrypt AES key with CP-ABE
            abe_ciphertext = self.cpabe.encrypt_aes_key(public_key, aes_key, policy)
            
            # Step 5: Save ABE ciphertext
            with open(abe_file, 'w') as f:
                f.write(abe_ciphertext)
            
            # Step 6: Create metadata
            metadata = {
                'original_file': input_path.name,
                'policy': policy,
                'encrypted_file': enc_file.name,
                'abe_file': abe_file.name,
                'timestamp': datetime.utcnow().isoformat(),
                'version': '1.0'
            }
            
            with open(meta_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Encryption complete: {enc_file}")
            
            return {
                'encrypted_file': str(enc_file),
                'abe_file': str(abe_file),
                'metadata_file': str(meta_file)
            }
            
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise


class DecryptionEngine:
    """High-level file decryption"""
    
    def __init__(self):
        self.aes = AESCrypto()
        self.cpabe = CharmCPABE()
    
    def decrypt_file(self, enc_file: str, abe_file: str, public_key_data: str, 
                    private_key_data: str, output_file: Optional[str] = None) -> str:
        """
        Decrypt file if policy satisfied
        
        Args:
            enc_file: Encrypted file path
            abe_file: ABE ciphertext file
            public_key_data: Serialized public key
            private_key_data: Serialized private key
            output_file: Output path (default: same dir as input)
        
        Returns:
            Path to decrypted file
        
        Raises:
            ValueError: If policy not satisfied
        """
        try:
            enc_path = Path(enc_file)
            abe_path = Path(abe_file)
            
            if not enc_path.exists():
                raise FileNotFoundError(f"Encrypted file not found: {enc_file}")
            if not abe_path.exists():
                raise FileNotFoundError(f"ABE file not found: {abe_file}")
            
            # Try to read metadata to get original filename
            meta_file = enc_path.parent / f"{enc_path.stem}_metadata.json"
            original_filename = None
            
            if meta_file.exists():
                try:
                    with open(meta_file, 'r') as f:
                        metadata = json.load(f)
                        original_filename = metadata.get('original_file')
                except:
                    pass
            
            if output_file is None:
                if original_filename:
                    # Use original filename for decrypted output
                    output_file = enc_path.parent / f"{Path(original_filename).stem}_decrypted{Path(original_filename).suffix}"
                else:
                    # Fallback: just remove .enc extension
                    output_file = enc_path.parent / enc_path.stem
            
            logger.info(f"Decrypting: {enc_file}")
            
            # Step 1: Read ABE ciphertext
            with open(abe_path, 'r') as f:
                abe_ciphertext = f.read()
            
            # Step 2: Deserialize keys (if needed)
            public_key = public_key_data if isinstance(public_key_data, dict) else self.cpabe.deserialize_key(public_key_data)
            private_key = private_key_data if isinstance(private_key_data, dict) else self.cpabe.deserialize_key(private_key_data)
            
            # Step 3: Decrypt AES key with CP-ABE
            try:
                aes_key = self.cpabe.decrypt_aes_key(public_key, private_key, abe_ciphertext)
            except Exception as e:
                raise ValueError(f"Policy not satisfied - Access Denied: {e}")
            
            # Step 4: Decrypt file with AES
            self.aes.decrypt_file(str(enc_path), str(output_file), aes_key)
            
            logger.info(f"Decryption successful: {output_file}")
            return str(output_file)
            
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise
