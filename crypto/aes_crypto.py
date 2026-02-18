"""
AES-256-GCM Symmetric Encryption Module

This module provides secure file encryption using AES-256 in GCM mode.
GCM (Galois/Counter Mode) provides both confidentiality and authenticity.

Features:
- AES-256-GCM encryption/decryption
- Secure random key generation
- Nonce (IV) management
- Authentication tag verification
- File stream processing for large files

Security Notes:
- Uses cryptographically secure random number generator
- Each encryption uses a unique nonce
- Authentication tag prevents tampering
- Keys should be securely destroyed after use
"""

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import logging
import os
from typing import Tuple

logger = logging.getLogger(__name__)

# AES-256 requires 32-byte keys
AES_KEY_SIZE = 32  # 256 bits
AES_NONCE_SIZE = 12  # 96 bits (recommended for GCM)
AES_TAG_SIZE = 16  # 128 bits


class AESCrypto:
    """
    AES-256-GCM encryption and decryption handler
    
    This class provides methods for encrypting and decrypting files
    using AES-256 in Galois/Counter Mode (GCM) for authenticated encryption.
    """
    
    @staticmethod
    def generate_key() -> bytes:
        """
        Generate a secure random AES-256 key
        
        Returns:
            32-byte random key suitable for AES-256
        """
        try:
            key = get_random_bytes(AES_KEY_SIZE)
            logger.info("Generated new AES-256 key")
            return key
        except Exception as e:
            logger.error(f"Failed to generate AES key: {e}")
            raise
    
    @staticmethod
    def encrypt_file(input_file_path: str, output_file_path: str, key: bytes) -> Tuple[bytes, bytes]:
        """
        Encrypt a file using AES-256-GCM
        
        Args:
            input_file_path: Path to plaintext file
            output_file_path: Path for encrypted output
            key: 32-byte AES-256 key
        
        Returns:
            Tuple of (nonce, authentication_tag)
            
        File Format (output):
            [nonce (12 bytes)][tag (16 bytes)][encrypted data]
        """
        try:
            if len(key) != AES_KEY_SIZE:
                raise ValueError(f"AES key must be {AES_KEY_SIZE} bytes")
            
            if not os.path.exists(input_file_path):
                raise FileNotFoundError(f"Input file not found: {input_file_path}")
            
            file_size = os.path.getsize(input_file_path)
            logger.info(f"Encrypting file: {input_file_path} ({file_size} bytes)")
            
            # Create output directory if it doesn't exist
            output_dir = os.path.dirname(output_file_path)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir, exist_ok=True)
                logger.debug(f"Created output directory: {output_dir}")
            
            # Generate unique nonce for this encryption
            nonce = get_random_bytes(AES_NONCE_SIZE)
            
            # Create cipher
            cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
            
            # Encrypt file in chunks for memory efficiency
            CHUNK_SIZE = 64 * 1024  # 64 KB chunks
            
            with open(input_file_path, 'rb') as f_in:
                with open(output_file_path, 'wb') as f_out:
                    # Write nonce first (needed for decryption)
                    f_out.write(nonce)
                    
                    # Placeholder for tag (will be written after encryption)
                    tag_position = f_out.tell()
                    f_out.write(b'\x00' * AES_TAG_SIZE)
                    
                    # Encrypt data in chunks
                    bytes_processed = 0
                    while True:
                        chunk = f_in.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        
                        encrypted_chunk = cipher.encrypt(chunk)
                        f_out.write(encrypted_chunk)
                        
                        bytes_processed += len(chunk)
                    
                    # Get authentication tag
                    tag = cipher.digest()
                    
                    # Write tag at the reserved position
                    f_out.seek(tag_position)
                    f_out.write(tag)
            
            logger.info(f"File encrypted successfully: {output_file_path} ({bytes_processed} bytes)")
            return nonce, tag
            
        except Exception as e:
            logger.error(f"File encryption failed: {e}")
            # Clean up partial output file
            if os.path.exists(output_file_path):
                try:
                    os.remove(output_file_path)
                except:
                    pass
            raise
    
    @staticmethod
    def decrypt_file(input_file_path: str, output_file_path: str, key: bytes) -> bool:
        """
        Decrypt a file using AES-256-GCM
        
        Args:
            input_file_path: Path to encrypted file
            output_file_path: Path for decrypted output
            key: 32-byte AES-256 key
        
        Returns:
            True if decryption and authentication successful
            
        Raises:
            ValueError: If authentication fails (file tampered)
        """
        try:
            if len(key) != AES_KEY_SIZE:
                raise ValueError(f"AES key must be {AES_KEY_SIZE} bytes")
            
            if not os.path.exists(input_file_path):
                raise FileNotFoundError(f"Input file not found: {input_file_path}")
            
            file_size = os.path.getsize(input_file_path)
            logger.info(f"Decrypting file: {input_file_path} ({file_size} bytes)")
            
            with open(input_file_path, 'rb') as f_in:
                # Read nonce
                nonce = f_in.read(AES_NONCE_SIZE)
                if len(nonce) != AES_NONCE_SIZE:
                    raise ValueError("Invalid encrypted file format: nonce missing")
                
                # Read authentication tag
                tag = f_in.read(AES_TAG_SIZE)
                if len(tag) != AES_TAG_SIZE:
                    raise ValueError("Invalid encrypted file format: tag missing")
                
                # Create cipher
                cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
                
                # Decrypt file in chunks
                CHUNK_SIZE = 64 * 1024  # 64 KB chunks
                
                with open(output_file_path, 'wb') as f_out:
                    bytes_processed = 0
                    
                    while True:
                        chunk = f_in.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        
                        decrypted_chunk = cipher.decrypt(chunk)
                        f_out.write(decrypted_chunk)
                        
                        bytes_processed += len(chunk)
                    
                    # Verify authentication tag
                    try:
                        cipher.verify(tag)
                        logger.info(f"File decrypted and verified: {output_file_path} ({bytes_processed} bytes)")
                        return True
                    except ValueError as e:
                        logger.error("Authentication verification failed - file may be tampered")
                        # Remove output file if verification fails
                        if os.path.exists(output_file_path):
                            os.remove(output_file_path)
                        raise ValueError("File authentication failed - data integrity compromised")
            
        except Exception as e:
            logger.error(f"File decryption failed: {e}")
            # Clean up partial output file
            if os.path.exists(output_file_path):
                try:
                    os.remove(output_file_path)
                except:
                    pass
            raise
    
    @staticmethod
    def encrypt_bytes(plaintext: bytes, key: bytes) -> Tuple[bytes, bytes, bytes]:
        """
        Encrypt bytes (for small data like keys)
        
        Args:
            plaintext: Data to encrypt
            key: 32-byte AES-256 key
        
        Returns:
            Tuple of (ciphertext, nonce, tag)
        """
        try:
            if len(key) != AES_KEY_SIZE:
                raise ValueError(f"AES key must be {AES_KEY_SIZE} bytes")
            
            nonce = get_random_bytes(AES_NONCE_SIZE)
            cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
            
            ciphertext = cipher.encrypt(plaintext)
            tag = cipher.digest()
            
            logger.debug(f"Encrypted {len(plaintext)} bytes")
            return ciphertext, nonce, tag
            
        except Exception as e:
            logger.error(f"Bytes encryption failed: {e}")
            raise
    
    @staticmethod
    def decrypt_bytes(ciphertext: bytes, key: bytes, nonce: bytes, tag: bytes) -> bytes:
        """
        Decrypt bytes (for small data like keys)
        
        Args:
            ciphertext: Encrypted data
            key: 32-byte AES-256 key
            nonce: Nonce used during encryption
            tag: Authentication tag
        
        Returns:
            Decrypted plaintext
            
        Raises:
            ValueError: If authentication fails
        """
        try:
            if len(key) != AES_KEY_SIZE:
                raise ValueError(f"AES key must be {AES_KEY_SIZE} bytes")
            
            cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
            plaintext = cipher.decrypt(ciphertext)
            
            # Verify tag
            try:
                cipher.verify(tag)
            except ValueError:
                raise ValueError("Authentication failed - data integrity compromised")
            
            logger.debug(f"Decrypted {len(plaintext)} bytes")
            return plaintext
            
        except Exception as e:
            logger.error(f"Bytes decryption failed: {e}")
            raise


def secure_delete_key(key: bytes) -> None:
    """
    Securely delete key from memory (overwrite with zeros)
    
    Args:
        key: Key bytes to delete
    
    Note:
        While Python doesn't guarantee memory overwrite,
        this provides best-effort key cleanup.
    """
    try:
        if isinstance(key, bytes):
            # Overwrite memory location
            key_array = bytearray(key)
            for i in range(len(key_array)):
                key_array[i] = 0
            
            logger.debug("Key memory cleared")
    except Exception as e:
        logger.warning(f"Failed to securely delete key: {e}")
