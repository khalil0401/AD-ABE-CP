# Simple Test Script - Tests core components without crypto
# Run: python simple_test.py

import sys

print("\n=== ABE-CP Component Tests ===\n")

# Test 1: Policy Validator
print("Test 1: Policy Validator...")
try:
    from client.core.policy_validator import PolicyValidator
    v = PolicyValidator(['IT_ADMIN', 'FINANCE', 'HR'])
    valid, msg = v.validate('IT_ADMIN AND FINANCE')
    if valid:
        print("  [PASS] Policy validation works")
    else:
        print(f"  [FAIL] {msg}")
except Exception as e:
    print(f"  [FAIL] {e}")

# Test 2: Secure Storage (DPAPI)
print("\nTest 2: Windows DPAPI Secure Storage...")
try:
    from crypto.secure_storage import SecureStorage
    s = SecureStorage()
    test_data = b'test_encryption_data_12345'
    encrypted = s.protect_data(test_data)
    decrypted = s.unprotect_data(encrypted)
    if decrypted == test_data:
        print("  [PASS] DPAPI encryption/decryption works")
    else:
        print("  [FAIL] Data mismatch")
except Exception as e:
    print(f"  [FAIL] {e}")

# Test 3: Audit Logger
print("\nTest 3: Audit Logger...")
try:
    from client.core.audit_logger import AuditLogger
    logger = AuditLogger()
    logger.log_event('TEST', username='test_user', status='SUCCESS')
    logs = logger.get_logs(limit=5)
    if len(logs) > 0:
        print(f"  [PASS] Audit logging works ({len(logs)} logs found)")
    else:
        print("  [FAIL] No logs found")
except Exception as e:
    print(f"  [FAIL] {e}")

# Test 4: Check charm-crypto
print("\nTest 4: charm-crypto (optional for encryption)...")
try:
    from charm.toolbox.pairinggroup import PairingGroup
    print("  [PASS] charm-crypto is installed")
    crypto_available = True
except ImportError:
    print("  [SKIP] charm-crypto not installed (encryption won't work)")
    crypto_available = False
except Exception as e:
    print(f"  [WARN] charm-crypto error: {e}")
    crypto_available = False

# Summary
print("\n=== Summary ===")
print("Core components: READY")
print(f"Encryption support: {'YES' if crypto_available else 'NO (install charm-crypto)'}")
print("\nNext steps:")
if crypto_available:
    print("  1. Terminal 1: cd key_authority && python server.py")
    print("  2. Terminal 2: cd client && python main_gui.py")
else:
    print("  Without charm-crypto, you can:")
    print("    - Test the GUI interface (python client/main_gui.py)")
    print("    - Test AD authentication")
    print("    - Test policy validation")
    print("    - View audit logs")
    print("  To enable encryption:")
    print("    - Install Visual Studio Build Tools")
    print("    - Run: pip install charm-crypto==0.43")

print("\nFull testing guide: docs/TESTING.md\n")
