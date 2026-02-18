# AD-Integrated CP-ABE File Encryption System

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)

## Overview

An enterprise-grade file encryption system that combines **Ciphertext-Policy Attribute-Based Encryption (CP-ABE)** with **Microsoft Active Directory** for fine-grained, policy-based access control.

### Key Features

- 🔐 **CP-ABE Encryption**: Policy-based encryption using BSW07 scheme
- 🏢 **Active Directory Integration**: Automatic attribute extraction from AD Security Groups
- 🔑 **Dual-Layer Security**: AES-256-GCM for data + CP-ABE for key encryption
- 🖥️ **Modern GUI**: Dark-mode PyQt6 interface with drag & drop support
- 📊 **Audit Trail**: Comprehensive logging with CSV export
- 🛡️ **Enterprise Security**: TLS communication, Windows DPAPI, secure memory handling
- ⚙️ **Flexible Policies**: Boolean expressions (AND, OR) for complex access rules

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Client Application                       │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │  AD Login   │→ │ File Manager │→ │ Policy Builder   │   │
│  └─────────────┘  └──────────────┘  └──────────────────┘   │
│         ↓                ↓                    ↓              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │          Encryption/Decryption Engine                │   │
│  │  • AES-256-GCM  • CP-ABE  • DPAPI Storage           │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────┬───────────────────────────────────┘
                          │ TLS
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                  Key Authority Server                        │
│  ┌──────────────────┐  ┌────────────────────────────────┐   │
│  │  Master Key Mgmt │  │  User Private Key Generator    │   │
│  └──────────────────┘  └────────────────────────────────┘   │
│             REST API: /generate-key, /public-key             │
└─────────────────────────────────────────────────────────────┘
```

## Encryption Flow

1. **User selects file** and defines access policy (e.g., `IT_ADMIN AND FINANCE`)
2. **System generates** random AES-256 key
3. **File encrypted** with AES-256-GCM → `file.enc`
4. **AES key encrypted** with CP-ABE using policy → `file.abe`
5. **Metadata saved** (policy, timestamp, version) → `metadata.json`

## Decryption Flow

1. **User authenticates** with Active Directory
2. **System extracts** AD Security Groups
3. **Request private key** from Key Authority (based on user's groups)
4. **Attempt CP-ABE decryption** of AES key
5. If **policy satisfied** → decrypt AES key → decrypt file ✓
6. If **policy not satisfied** → access denied ✗

## Prerequisites

### System Requirements
- **OS**: Windows 10/11 Enterprise (with AD domain join)
- **Python**: 3.11 or higher
- **RAM**: 4GB minimum, 8GB recommended
- **Network**: Access to Active Directory LDAP server

### Active Directory Requirements
- Domain-joined Windows machine OR network access to AD LDAP
- Valid AD user credentials
- Security Groups configured for access control

### Key Authority Server Requirements
- Windows Server 2016+ or Windows 10/11
- TLS certificate (self-signed for dev, CA-signed for production)
- Persistent storage for master key

## Installation

### 1. Clone Repository
```bash
cd C:\Users\ATECH STORE\Desktop
# Repository already at: ABE-CP\
```

### 2. Create Virtual Environment
```powershell
cd ABE-CP
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```powershell
# Upgrade pip
python -m pip install --upgrade pip

# Install requirements
pip install -r requirements.txt
```

**Note on charm-crypto**: If installation fails, see [SETUP.md](docs/SETUP.md) for Windows-specific instructions (may require Visual Studio Build Tools or WSL).

### 4. Configure Application
```powershell
# Copy configuration templates
cp client\config\client_config.yaml.example client\config\client_config.yaml
cp key_authority\config\server_config.yaml.example key_authority\config\server_config.yaml

# Edit with your AD and server details
notepad client\config\client_config.yaml
notepad key_authority\config\server_config.yaml
```

See [AD_INTEGRATION.md](docs/AD_INTEGRATION.md) for LDAP configuration details.

## Quick Start

### Start Key Authority Server
```powershell
cd key_authority
python server.py
# Server starts on https://localhost:5000
```

### Launch Client Application
```powershell
cd client
python main.py
```

1. **Login** with your AD credentials
2. **Encrypt a file**:
   - Go to "Encrypt" tab
   - Drag & drop file or click "Select File"
   - Build access policy using AD groups (e.g., `IT_ADMIN OR FINANCE`)
   - Click "Encrypt"
3. **Decrypt a file**:
   - Go to "Decrypt" tab
   - Select `.enc` file
   - Click "Decrypt"
   - If your groups satisfy the policy → File decrypted
   - If not → Access denied (logged in audit trail)

## Documentation

- **[SETUP.md](docs/SETUP.md)**: Detailed installation and configuration
- **[DEPLOYMENT.md](docs/DEPLOYMENT.md)**: Key Authority Server deployment guide
- **[AD_INTEGRATION.md](docs/AD_INTEGRATION.md)**: Active Directory setup and troubleshooting
- **[EXAMPLE_POLICIES.md](docs/EXAMPLE_POLICIES.md)**: Policy syntax and examples
- **[THREAT_MODEL.md](docs/THREAT_MODEL.md)**: Security architecture and threat analysis
- **[SCALABILITY.md](docs/SCALABILITY.md)**: Enterprise scaling recommendations

## Project Structure

```
ABE-CP/
├── client/                      # Client application
│   ├── main.py                  # Entry point
│   ├── config/                  # Configuration files
│   ├── ad_integration/          # AD authentication & group extraction
│   ├── core/                    # Encryption, decryption, policy validation
│   └── gui/                     # PyQt6 user interface
├── key_authority/               # Key Authority Server
│   ├── server.py                # Flask REST API
│   ├── key_manager.py           # CP-ABE key management
│   └── config/                  # Server configuration
├── crypto/                      # Cryptography modules
│   ├── charm_wrapper.py         # CP-ABE implementation
│   ├── aes_crypto.py            # AES-256-GCM encryption
│   └── secure_storage.py        # Windows DPAPI integration
├── tests/                       # Unit and integration tests
├── docs/                        # Documentation
└── requirements.txt             # Python dependencies
```

## Security Features

- ✅ **TLS 1.3** for client-server communication
- ✅ **Windows DPAPI** for local key storage
- ✅ **LDAP injection prevention**
- ✅ **Secure memory handling** (key cleanup)
- ✅ **Master key isolation** (never leaves server)
- ✅ **Comprehensive audit logging**
- ✅ **No hardcoded credentials**

## Example Policies

```python
# Single group
"IT_ADMIN"

# AND operation (both required)
"IT_ADMIN AND FINANCE"

# OR operation (either sufficient)
"HR_MANAGER OR CEO"

# Complex nested policy
"(IT_ADMIN AND SECURITY_TEAM) OR (FINANCE AND MANAGER)"
```

See [EXAMPLE_POLICIES.md](docs/EXAMPLE_POLICIES.md) for comprehensive examples.

## Troubleshooting

### charm-crypto Installation Issues
If `pip install charm-crypto` fails:
1. Install Visual Studio Build Tools 2022
2. Or use Windows Subsystem for Linux (WSL)
3. See detailed instructions in [SETUP.md](docs/SETUP.md)

### LDAP Connection Errors
- Verify domain controller address
- Check firewall rules (LDAP port 389/636)
- Validate AD credentials
- See [AD_INTEGRATION.md](docs/AD_INTEGRATION.md)

### TLS Certificate Warnings
- For development: Accept self-signed certificate
- For production: Use enterprise CA certificate
- See [DEPLOYMENT.md](docs/DEPLOYMENT.md)

## Testing

```powershell
# Run all tests
pytest tests/

# Run with coverage
pytest --cov=. tests/

# Run specific test module
pytest tests/test_encryption.py
```

## License

MIT License - See LICENSE file for details

## Authors

Enterprise Security Team

## Support

For issues and questions, see documentation in `docs/` folder or create an issue in the repository.

## Roadmap

- [ ] Multi-factor authentication
- [ ] Hardware Security Module (HSM) integration
- [ ] Distributed Key Authority (high availability)
- [ ] Web-based admin console
- [ ] Mobile client support
- [ ] Attribute revocation mechanisms
- [ ] Compliance reporting (GDPR, HIPAA)

---

**⚠️ Security Notice**: This system is designed for enterprise environments. Ensure proper network security, regular security audits, and follow your organization's security policies.
