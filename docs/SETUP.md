# Setup Guide - AD-Integrated CP-ABE File Encryption System

## Prerequisites

### System Requirements
- **Operating System**: Windows 10/11 Pro/Enterprise (domain-joined or network access to AD)
- **Python**: 3.11 or higher
- **RAM**: 4GB minimum, 8GB recommended
- **Disk Space**: 500MB for application and dependencies

### Software Requirements
- Visual Studio Build Tools 2022 (for compiling charm-crypto)
- Git (for version control, optional)
- Active Directory access

## Installation Steps

### 1. Install Python 3.11+

Download from [python.org](https://www.python.org/downloads/) and install with "Add to PATH" option enabled.

Verify installation:
```powershell
python --version
# Should show: Python 3.11.x or higher
```

### 2. Install Visual Studio Build Tools

charm-crypto requires C++ compilation tools.

**Option A: Full Visual Studio **
- Download Visual Studio 2022 Community Edition
- Install with "Desktop development with C++" workload

**Option B: Build Tools Only** (Recommended)
```powershell
# Download from: https://visualstudio.microsoft.com/downloads/
# Install "C++ build tools" workload
```

### 3. Create Virtual Environment

```powershell
cd C:\Users\ATECH STORE\Desktop\ABE-CP
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If you get execution policy error:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 4. Upgrade pip

```powershell
python -m pip install --upgrade pip setuptools wheel
```

### 5. Install Dependencies

```powershell
pip install -r requirements.txt
```

#### Troubleshooting charm-crypto Installation

**If charm-crypto fails to install:**

**Method 1: Install from source**
```powershell
git clone https://github.com/JHUISI/charm.git
cd charm
pip install .
```

**Method 2: Use WSL (Windows Subsystem for Linux)**
```powershell
wsl --install
# After restart, install Ubuntu from Microsoft Store
# Then install charm-crypto in WSL
```

**Method 3: Use pre-built wheel** (if available for your Python version)
Check: https://github.com/JHUISI/charm/releases

### 6. Configure Application

#### Client Configuration

Create `client/config/client_config.yaml`:

```yaml
# Active Directory Configuration
active_directory:
  server: "dc.company.local"  # Your AD domain controller
  domain: "COMPANY.LOCAL"     # Your AD domain name
  use_ssl: false              # Set true for LDAPS (port 636)
  port: 389                   # 389 for LDAP, 636 for LDAPS

# Key Authority Server
key_authority:
  url: "https://localhost:5000"  # Key Authority server URL
  api_token: "your-secret-token"  # API token for authentication
  verify_ssl: false               # Set true in production with valid cert

# Client Settings
client:
  log_level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  cache_public_key: true
  auto_refresh_keys: true
```

#### Server Configuration

Create `key_authority/config/server_config.yaml`:

```yaml
# Server Settings
server:
  host: "0.0.0.0"
  port: 5000
  debug: false
  use_tls: true

# TLS Configuration
tls:
  cert_file: "certs/server.crt"
  key_file: "certs/server.key"

# API Authentication
api:
  require_auth: true
  token: "your-secret-token"  # Change this!

# Key Storage
keys:
  storage_dir: "keys"
  curve: "SS512"

# Logging
logging:
  level: "INFO"
  file: "logs/key_authority.log"
```

### 7. Generate TLS Certificates (Development)

```powershell
# Create certs directory
mkdir key_authority\certs

# Generate self-signed certificate (valid for 1 year)
openssl req -x509 -newkey rsa:4096 -nodes `
  -out key_authority\certs\server.crt `
  -keyout key_authority\certs\server.key `
  -days 365 `
  -subj "/CN=localhost"
```

For production, use certificates from your enterprise CA.

### 8. Test AD Connection

```powershell
python -c "from client.ad_integration.ad_auth import test_ad_connection; test_ad_connection('dc.company.local', 'COMPANY.LOCAL', 'your.username', 'your.password')"
```

If successful, you should see:
```
✓ Authentication successful
  User DN: CN=Your Name,OU=Users,DC=COMPANY,DC=LOCAL
```

## Running the Application

### Start Key Authority Server

```powershell
cd key_authority
python server.py
```

You should see:
```
=== Key Authority Server Starting ===
Server: ABE-CP Key Authority v1.0.0
...
* Running on https://0.0.0.0:5000
```

### Start Client Application

```powershell
cd client
python main.py
```

## Verification

### Test Encryption Flow

1. Login with AD credentials
2. Select a test file
3. Encrypt with policy: `YOUR_GROUP_NAME`
4. Check output files (.enc, .abe, _metadata.json)

### Test Decryption Flow

1. Use same user or different user with matching groups
2. Attempt decryption
3. Verify success or "Access Denied" based on policy

## Common Issues

### Issue: charm-crypto installation fails

**Solution**: Install Visual Studio Build Tools or use WSL

### Issue: LDAP connection timeout

**Solution**:
- Verify AD server address: `ping dc.company.local`
- Check firewall allows LDAP (port 389)
- Try LDAPS (port 636) if available

### Issue: TLS certificate error

**Solution**:
- For development: Set `verify_ssl: false` in config
- For production: Install valid CA certificate

### Issue: "Module not found" errors

**Solution**:
```powershell
# Ensure virtual environment is activated
.\venv\Scripts\Activate.ps1

# Reinstall dependencies
pip install -r requirements.txt
```

## Next Steps

- Read [AD_INTEGRATION.md](AD_INTEGRATION.md) for AD setup details
- Read [DEPLOYMENT.md](DEPLOYMENT.md) for production deployment
- Read [EXAMPLE_POLICIES.md](EXAMPLE_POLICIES.md) for policy examples

## Support

For issues, check the logs:
- Client logs: Console output
- Server logs: `key_authority/logs/key_authority.log`
- Audit logs: `%LOCALAPPDATA%\ABE-CP\audit.db`
