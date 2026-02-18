# System Testing Guide

## Complete testing procedure for AD-Integrated CP-ABE File Encryption System

This guide covers testing all components from installation to full workflow.

---

## Prerequisites

### 1. Check Python Installation

```powershell
python --version
# Should show: Python 3.11.x or higher
```

### 2. Navigate to Project Directory

```powershell
cd C:\Users\ATECH STORE\Desktop\ABE-CP
```

### 3. Create Virtual Environment (Recommended)

```powershell
# Create virtual environment
python -m venv venv

# Activate it
.\venv\Scripts\Activate.ps1

# If you get execution policy error:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 4. Install Dependencies

```powershell
# Upgrade pip
python -m pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt
```

**Important: charm-crypto Installation**

If `charm-crypto` installation fails:

**Option 1: Install Visual Studio Build Tools**
- Download from: https://visualstudio.microsoft.com/downloads/
- Install "Desktop development with C++" workload
- Retry: `pip install charm-crypto`

**Option 2: Skip charm-crypto for now (mock testing)**
- Comment out `charm-crypto` in `requirements.txt`
- Test other components (AD, GUI, etc.)
- Note: Encryption/decryption will fail without charm-crypto

---

## Phase 1: Test Individual Components

### Test 1: Test AD Authentication (CRITICAL)

**Purpose**: Verify LDAP connection to Active Directory

**Prerequisites**: You need actual AD credentials and AD server access

```powershell
# Test AD authentication
python -c "from client.ad_integration.ad_auth import ADAuthenticator; auth = ADAuthenticator('dc.company.local', 'COMPANY.LOCAL', use_ssl=False); print(auth.test_connection('YOUR_USERNAME', 'YOUR_PASSWORD'))"
```

**Replace**:
- `dc.company.local` → Your AD server hostname
- `COMPANY.LOCAL` → Your AD domain
- `YOUR_USERNAME` → Your AD username
- `YOUR_PASSWORD` → Your AD password

**Expected Output**:
```
✓ Authentication successful
  User DN: CN=Your Name,OU=Users,DC=COMPANY,DC=LOCAL
```

**If Failed**:
- Verify AD server address: `ping dc.company.local`
- Check LDAP port: `Test-NetConnection -ComputerName dc.company.local -Port 389`
- Try different username formats: `username`, `username@domain.com`, `DOMAIN\username`

---

### Test 2: Test AD Group Extraction

**Purpose**: Verify security group retrieval

```powershell
python -c "from client.ad_integration.group_extractor import ADGroupExtractor; ext = ADGroupExtractor('dc.company.local', 'COMPANY.LOCAL'); groups = ext.get_user_groups('YOUR_USERNAME', 'YOUR_PASSWORD'); print(f'Found {len(groups)} groups:'); print('\n'.join(groups))"
```

**Expected Output**:
```
Found 5 groups:
DOMAIN_USERS
IT_ADMIN
FINANCE
VPN_USERS
REMOTE_ACCESS
```

**Note**: Your actual groups will differ based on your AD memberships.

---

### Test 3: Test Secure Storage (Windows DPAPI)

**Purpose**: Verify key storage works

```powershell
# Create test script
@"
from crypto.secure_storage import SecureStorage
import os

storage = SecureStorage()

# Test data protection
test_data = b"Secret test data 12345"
encrypted = storage.protect_data(test_data)
decrypted = storage.unprotect_data(encrypted)

assert decrypted == test_data
print("✓ DPAPI encryption/decryption works")

# Test key storage
test_key = "test_key_data_" + os.urandom(16).hex()
storage.save_private_key("testuser", test_key)
loaded = storage.load_private_key("testuser")

assert loaded == test_key
print("✓ Key storage works")

# Cleanup
storage.delete_private_key("testuser")
print("✓ All secure storage tests passed!")
"@ | python
```

**Expected Output**:
```
✓ DPAPI encryption/decryption works
✓ Key storage works
✓ All secure storage tests passed!
```

---

### Test 4: Test Policy Validator

**Purpose**: Verify policy syntax validation

```powershell
# Create test script
@"
from client.core.policy_validator import PolicyValidator

# Mock user groups
user_groups = ['IT_ADMIN', 'FINANCE', 'HR', 'MANAGER']
validator = PolicyValidator(user_groups)

# Test valid policies
test_cases = [
    ('IT_ADMIN', True),
    ('IT_ADMIN AND FINANCE', True),
    ('IT_ADMIN OR HR', True),
    ('(IT_ADMIN OR HR) AND MANAGER', True),
    ('INVALID_GROUP', False),
    ('IT_ADMIN AND', False),
    ('AND IT_ADMIN', False),
]

for policy, should_be_valid in test_cases:
    valid, error = validator.validate(policy)
    status = '✓' if valid == should_be_valid else '✗'
    print(f'{status} Policy: {policy:30} Valid: {valid}')

print('\n✓ Policy validator tests completed!')
"@ | python
```

**Expected Output**:
```
✓ Policy: IT_ADMIN                     Valid: True
✓ Policy: IT_ADMIN AND FINANCE         Valid: True
✓ Policy: IT_ADMIN OR HR               Valid: True
✓ Policy: (IT_ADMIN OR HR) AND MANAGER Valid: True
✓ Policy: INVALID_GROUP                Valid: False
✓ Policy: IT_ADMIN AND                 Valid: False
✓ Policy: AND IT_ADMIN                 Valid: False

✓ Policy validator tests completed!
```

---

## Phase 2: Test Key Authority Server

### Test 5: Start Key Authority Server

**Terminal 1** (Keep this running):

```powershell
cd key_authority
python server.py
```

**Expected Output**:
```
=== Key Authority Server Starting ===
Server: ABE-CP Key Authority v1.0.0
Host: 0.0.0.0:5000
TLS: Enabled

Initializing keys...
✓ Keys initialized successfully
  Public key version: 1
  Curve: SS512

 * Running on https://0.0.0.0:5000
```

**If Error**: "charm.toolbox not found"
- charm-crypto is not installed
- See Prerequisites section for installation

**Leave this terminal running!**

---

### Test 6: Test Key Authority Health Check

**Terminal 2** (New terminal):

```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Test health endpoint
python -c "import requests; import urllib3; urllib3.disable_warnings(); r = requests.get('https://localhost:5000/health', verify=False); print(r.json())"
```

**Expected Output**:
```python
{'status': 'healthy', 'version': '1.0.0', 'timestamp': '2026-02-16T21:30:00Z'}
```

---

### Test 7: Test Public Key Retrieval

```powershell
python -c "from client.core.ka_client import KeyAuthorityClient; client = KeyAuthorityClient('https://localhost:5000', verify_ssl=False); pk = client.get_public_key(); print('✓ Public key retrieved' if pk else '✗ Failed')"
```

**Expected Output**:
```
✓ Public key retrieved
```

---

### Test 8: Test Private Key Generation

**Note**: Requires API token (default: check `key_authority/config.py`)

```powershell
python -c "from client.core.ka_client import KeyAuthorityClient; client = KeyAuthorityClient('https://localhost:5000', 'your-api-token', verify_ssl=False); sk = client.generate_private_key('testuser', ['IT_ADMIN', 'FINANCE']); print('✓ Private key generated' if sk else '✗ Failed')"
```

**Expected Output**:
```
✓ Private key generated
```

---

## Phase 3: Test CLI Application

### Test 9: Run CLI Interface

**Terminal 2**:

```powershell
cd client
python main.py
```

**Follow the prompts**:

1. **Login**:
   ```
   Username: your.username
   Password: ********
   ```

2. **Expected**:
   ```
   ✓ Login successful!
   Your groups: IT_ADMIN, FINANCE, HR, ...
   ```

3. **Choose Option 1 (Encrypt)**:
   ```
   File to encrypt: C:\path\to\test.txt
   Access policy: IT_ADMIN AND FINANCE
   ```

4. **Verify Output**:
   - Check for `.enc`, `.abe`, and `_metadata.json` files
   - All three should be created

5. **Choose Option 2 (Decrypt)**:
   ```
   Encrypted file (.enc): test.enc
   ABE file (.abe): test.abe
   ```

6. **Expected**:
   - ✓ Decryption successful (if your groups satisfy policy)
   - OR ✗ Access Denied (if policy not satisfied)

7. **Choose Option 3 (View Logs)**:
   - Should show LOGIN, ENCRYPT, DECRYPT events

---

## Phase 4: Test GUI Application

### Test 10: Start GUI Application

**Terminal 2** (or new terminal):

```powershell
cd client
python main_gui.py
```

**Expected**: Login dialog appears with dark theme

---

### Test 11: GUI Login Process

1. **Enter Credentials**:
   - Username: `your.username`
   - Password: (your AD password)
   - AD Server: `dc.company.local`
   - Domain: `COMPANY.LOCAL`

2. **Click Login**

3. **Expected**:
   - Progress indicator
   - Welcome message with your groups
   - Main window opens with 3 tabs

**If Failed**:
- Check Terminal 1 (Key Authority still running?)
- Check AD credentials
- Review error messages in console

---

### Test 12: Test Encryption Tab (GUI)

1. **Create Test File**:
   ```powershell
   echo "This is a test file for encryption" > test_document.txt
   ```

2. **In GUI**:
   - **Encrypt Tab** (first tab)
   - Drag `test_document.txt` onto drop zone
   - OR click **Browse...** and select it

3. **Build Policy**:
   - Select a group from dropdown
   - Click **Add Group**
   - Or type manually: `IT_ADMIN`

4. **Validate**:
   - Should show: ✓ Policy valid

5. **Encrypt**:
   - Click **Encrypt File**
   - Confirm dialog
   - Progress bar appears
   - Success message with file paths

6. **Verify Output Files**:
   ```powershell
   ls test_document.*
   ```
   - Should see: `test_document.enc`, `test_document.abe`, `test_document_metadata.json`

---

### Test 13: Test Decryption Tab (GUI)

1. **Switch to Decrypt Tab** (second tab)

2. **Select Files**:
   - Click **Browse...** for .enc file → select `test_document.enc`
   - ABE file should auto-detect → shows `test_document.abe`

3. **Decrypt**:
   - Click **Decrypt File**
   - Confirm dialog
   - Progress bar appears

4. **Expected Results**:
   - ✓ **Success**: "Decryption successful" (if you encrypted with your own groups)
   - Shows decrypted file path
   
   - ✗ **Access Denied**: If you test with a file encrypted by someone else with different policy

5. **Verify Decrypted File**:
   ```powershell
   cat test_document_decrypted
   ```
   - Should show: "This is a test file for encryption"

---

### Test 14: Test Logs Tab (GUI)

1. **Switch to Audit Logs Tab** (third tab)

2. **Verify Logs**:
   - Should see recent LOGIN, ENCRYPT, DECRYPT events
   - Color-coded: Green (SUCCESS), Red (DENIED)

3. **Test Filtering**:
   - Change **Event Type** dropdown to "ENCRYPT"
   - Click **Refresh**
   - Should show only encryption events

4. **Test Export**:
   - Click **Export to CSV**
   - Choose save location
   - Open CSV file in Excel/Notepad
   - Verify log entries

---

## Phase 5: End-to-End Workflow Testing

### Test 15: Multi-User Access Control Scenario

**Scenario**: Simulate files accessible only to specific groups

#### Step 1: Create Test File

```powershell
echo "Confidential Finance Report 2024" > finance_report.txt
```

#### Step 2: Encrypt with Restrictive Policy

**In GUI (or CLI)**:
- File: `finance_report.txt`
- Policy: `FINANCE AND MANAGER`
- Encrypt

#### Step 3: Test Access (Same User)

If you have both FINANCE and MANAGER groups:
- **Result**: ✓ Can decrypt

If you're missing one:
- **Result**: ✗ Access Denied

#### Step 4: Simulate Different User (Optional)

**If you have access to a different AD account**:
1. Logout (close application)
2. Login with different credentials
3. Try to decrypt `finance_report.enc`
4. Should get Access Denied if groups don't match

---

### Test 16: Complex Policy Testing

**Test different policy combinations**:

```powershell
# Test in CLI or GUI
```

| File | Policy | Your Groups | Expected Result |
|------|--------|-------------|-----------------|
| file1.txt | `IT_ADMIN` | IT_ADMIN, HR | ✓ Granted |
| file2.txt | `IT_ADMIN AND FINANCE` | IT_ADMIN | ✗ Denied |
| file3.txt | `HR OR FINANCE` | HR, IT_ADMIN | ✓ Granted |
| file4.txt | `(IT_ADMIN OR HR) AND MANAGER` | IT_ADMIN | ✗ Denied (no MANAGER) |

---

## Phase 6: Stress Testing

### Test 17: Large File Encryption

**Create large test file**:

```powershell
# Create 10MB file
fsutil file createnew large_test.bin 10485760

# Encrypt it
# Time the operation
```

**Expected**: Should complete within reasonable time (varies by CPU)

---

### Test 18: Multiple Files

**Test encrypting several files in sequence**:

```powershell
# Create test files
for ($i=1; $i -le 5; $i++) {
    echo "Test file $i" > "test_file_$i.txt"
}
```

**Encrypt all 5 files** (using GUI or CLI)

**Verify**:
- All produce `.enc` and `.abe` files
- All audit log entries present
- No errors or crashes

---

## Troubleshooting Common Issues

### Issue 1: charm-crypto Not Installing

**Symptoms**: `pip install charm-crypto` fails

**Solutions**:
1. Install Visual Studio Build Tools with C++ development
2. Use WSL (Windows Subsystem for Linux)
3. Try pre-built wheel: https://github.com/JHUISI/charm/releases

**Alternative for testing**:
- Test all non-crypto components (AD, GUI, logging)
- Use mocked encryption for workflow testing

---

### Issue 2: Key Authority Server Won't Start

**Symptoms**: `ImportError: No module named charm`

**Solution**:
```powershell
# Ensure charm-crypto installed
pip install charm-crypto

# Or check virtual environment is activated
.\venv\Scripts\Activate.ps1
pip install charm-crypto
```

---

### Issue 3: AD Connection Timeout

**Symptoms**: "Cannot connect to LDAP server"

**Diagnosis**:
```powershell
# Check AD server reachable
ping dc.company.local

# Check LDAP port open
Test-NetConnection -ComputerName dc.company.local -Port 389
```

**Solutions**:
- Verify AD server hostname/IP
- Check firewall allows LDAP (port 389)
- Try LDAPS (port 636) if available

---

### Issue 4: GUI Not Starting

**Symptoms**: `ModuleNotFoundError: No module named 'PyQt6'`

**Solution**:
```powershell
pip install PyQt6
```

---

### Issue 5: Access Denied on Decryption

**This is EXPECTED behavior** if:
- Your groups don't satisfy the policy
- You encrypted with different user's groups
- AD groups changed since encryption

**Verify**:
```powershell
# Check your current groups in GUI: Help → User Information
# Compare with policy in metadata file
cat test_file_metadata.json
```

---

## Testing Checklist

Use this checklist to track your testing progress:

- [ ] Python 3.11+ installed
- [ ] Virtual environment created and activated
- [ ] All dependencies installed (or charm-crypto skipped)
- [ ] AD authentication works
- [ ] AD group extraction works
- [ ] Secure storage (DPAPI) works
- [ ] Policy validator works
- [ ] Key Authority Server starts successfully
- [ ] Health check endpoint responds
- [ ] Public key retrieval works
- [ ] Private key generation works
- [ ] CLI application runs and shows login
- [ ] CLI encryption creates all 3 files (.enc, .abe, .json)
- [ ] CLI decryption works (for valid policy)
- [ ] CLI shows audit logs
- [ ] GUI application starts
- [ ] GUI login works
- [ ] GUI encryption tab works
- [ ] GUI decryption tab works
- [ ] GUI logs tab shows events
- [ ] CSV export works
- [ ] Access control enforced (denied when policy not satisfied)
- [ ] Large file encryption works
- [ ] Multiple file workflow works

---

## Next Steps After Testing

1. **If all tests pass**:
   - Configure for your production environment
   - Update AD server/domain in config
   - Generate proper TLS certificates
   - Deploy Key Authority Server
   - Train users on GUI

2. **If some tests fail**:
   - Review error messages
   - Check prerequisites
   - Consult `docs/SETUP.md`
   - Review individual component logs

3. **Production Deployment**:
   - See `PROJECT_COMPLETION.md → Production Readiness Checklist`
   - Implement proper TLS certificates
   - Secure API tokens
   - Set up backup for Key Authority master key

---

## Quick Test Script

**For automated quick testing** (requires working charm-crypto and AD):

```powershell
# Save as test_all.ps1
Write-Host "=== ABE-CP System Test ===" -ForegroundColor Cyan

# Test 1: Imports
Write-Host "`nTest 1: Checking imports..." -ForegroundColor Yellow
python -c "import sys; sys.path.append('client'); from ad_integration.ad_auth import ADAuthenticator; print('✓ Imports OK')"

# Test 2: Policy Validator
Write-Host "`nTest 2: Policy validator..." -ForegroundColor Yellow
python -c "from client.core.policy_validator import PolicyValidator; v = PolicyValidator(['IT_ADMIN']); print('✓ Validator OK' if v.validate('IT_ADMIN')[0] else '✗ Failed')"

# Test 3: Secure Storage
Write-Host "`nTest 3: Secure storage..." -ForegroundColor Yellow
python -c "from crypto.secure_storage import SecureStorage; s = SecureStorage(); d = s.protect_data(b'test'); print('✓ DPAPI OK' if s.unprotect_data(d) == b'test' else '✗ Failed')"

Write-Host "`n=== Basic Tests Complete ===" -ForegroundColor Green
Write-Host "Run full tests: See docs/TESTING.md" -ForegroundColor Cyan
```

Run it:
```powershell
.\test_all.ps1
```

---

## Support

If you encounter issues during testing:

1. **Check logs**:
   - Server: `key_authority/logs/key_authority.log`
   - Audit: `%LOCALAPPDATA%\ABE-CP\audit.db`
   - Console output

2. **Review documentation**:
   - `docs/SETUP.md` - Installation
   - `docs/AD_INTEGRATION.md` - AD configuration
   - `docs/GUI_GUIDE.md` - GUI usage
   - `PROJECT_COMPLETION.md` - Known limitations

3. **Common fixes**:
   - Restart Key Authority Server
   - Restart application (for updated AD groups)
   - Check virtual environment activated
   - Verify dependencies installed

Good luck with testing! 🚀
