# AD Integration Guide

## Overview

This guide explains how to integrate the ABE-CP system with Microsoft Active Directory for authentication and attribute extraction.

## Prerequisites

### Active Directory Requirements
- Windows Server 2012 R2 or later
- Active Directory Domain Services (AD DS) installed
- LDAP or LDAPS enabled
- User accounts and security groups configured

### Network Requirements
- Network connectivity to domain controller
- LDAP port 389 (for LDAP) or 636 (for LDAPS) accessible
- DNS resolution for domain controller hostname

### Permissions Required
- Users need READ access to:
  - Their own user object
  - Group memberships (memberOf attribute)
  - Group objects (for nested group resolution)

## Configuration

### Client Configuration

Edit `client/config/client_config.yaml`:

```yaml
active_directory:
  server: "dc1.company.local"  # Domain controller FQDN or IP
  domain: "COMPANY.LOCAL"       # AD domain name
  use_ssl: false                # true for LDAPS
  port: 389                     # 389 for LDAP, 636 for LDAPS
```

### Finding Your Domain Controller

**Method 1: Using Command Prompt**
```cmd
nslookup -type=SRV _ldap._tcp.dc._msdcs.COMPANY.LOCAL
```

**Method 2: Using PowerShell**
```powershell
Get-ADDomainController -Discover
```

**Method 3: For domain-joined machine**
```cmd
echo %LOGONSERVER%
```

## Security Groups Setup

### Creating Security Groups

The system uses AD Security Groups as CP-ABE attributes.

**Using Active Directory Users and Computers:**

1. Open "Active Directory Users and Computers"
2. Navigate to desired OU
3. Right-click → New → Group
4. Set:
   - Group name: `IT_ADMIN` (use underscores, avoid spaces)
   - Group scope: Global or Universal
   - Group type: **Security** (not Distribution)
5. Click OK

**Using PowerShell:**
```powershell
New-ADGroup -Name "IT_ADMIN" -GroupScope Global -GroupCategory Security
New-ADGroup -Name "FINANCE" -GroupScope Global -GroupCategory Security
New-ADGroup -Name "HR_MANAGER" -GroupScope Global -GroupCategory Security
```

### Adding Users to Groups

**Using GUI:**
1. Right-click group → Properties
2. Members tab → Add
3. Enter usernames → OK

**Using PowerShell:**
```powershell
Add-ADGroupMember -Identity "IT_ADMIN" -Members "john.doe", "jane.smith"
```

### Group Naming Best Practices

**Recommended:**
- `IT_ADMIN`
- `FINANCE_TEAM`
- `HR_MANAGER`
- `SECURITY_OFFICER`

**Avoid:**
- `IT Admin` (spaces)
- `IT-Admin` (hyphens converted to underscores)
- `Finance (Department)` (special characters)

**Why?** The system normalizes group names:
- Converts to uppercase
- Replaces spaces/hyphens with underscores
- Removes special characters

## Testing AD Connection

### Test Authentication

```powershell
cd client
python -c "from ad_integration.ad_auth import test_ad_connection; test_ad_connection('dc.company.local', 'COMPANY.LOCAL', 'testuser', 'password')"
```

**Expected Output:**
```
✓ Authentication successful
  User DN: CN=Test User,OU=Users,DC=COMPANY,DC=LOCAL
```

### Test Group Extraction

```powershell
python -c "from ad_integration.group_extractor import test_group_extraction; test_group_extraction('dc.company.local', 'COMPANY.LOCAL', 'testuser', 'password')"
```

**Expected Output:**
```
✓ Group extraction successful for testuser
  Total groups: 5

  1. DOMAIN_USERS
  2. IT_ADMIN
  3. FINANCE
  4. VPN_USERS
  5. REMOTE_ACCESS
```

## LDAP vs LDAPS

### LDAP (Port 389)
- **Pro**: Easier to set up
- **Con**: Credentials sent in cleartext (if not using SASL)
- **Use**: Development/testing on trusted networks

### LDAPS (Port 636)
- **Pro**: Encrypted communication (TLS)
- **Con**: Requires SSL certificate on domain controller
- **Use**: Production environments

### Enabling LDAPS

1. Install certificate on domain controller
2. Restart "Active Directory Domain Services"
3. Test: `ldp.exe` → Connection → Connect → Port 636, SSL

## Troubleshooting

### Error: "Cannot connect to LDAP server"

**Possible Causes:**
1. Wrong server address
2. Firewall blocking LDAP ports
3. Domain controller offline

**Solutions:**
```powershell
# Test connectivity
Test-NetConnection -ComputerName dc.company.local -Port 389

# Check DNS resolution
nslookup dc.company.local

# Verify LDAP service
Get-Service -Name NTDS -ComputerName dc.company.local
```

### Error: "Authentication failed"

**Possible Causes:**
1. Wrong username/password
2. Account locked or disabled
3. Invalid domain name

**Solutions:**
```powershell
# Verify account status
Get-ADUser -Identity testuser | Select-Object Enabled, LockedOut

# Test with different username format
# Try: "testuser" or "testuser@COMPANY.LOCAL" or "COMPANY\testuser"
```

### Error: "No groups found"

**Possible Causes:**
1. User not in any security groups
2. Permission issues

**Solutions:**
```powershell
# Check user's groups
Get-ADPrincipalGroupMembership -Identity testuser | Select-Object Name

# Ensure groups are Security type (not Distribution)
Get-ADGroup -Filter * | Where-Object {$_.GroupCategory -eq 'Security'}
```

### Error: "SSL/TLS certificate error"

**For Development:**
Set `use_ssl: false` in config

**For Production:**
Install proper SSL certificate on DC or import DC's certificate to client's trust store

## Nested Groups

The system automatically resolves nested group memberships.

**Example:**
```
john.doe → Member of: "IT_STAFF"
IT_STAFF → Member of: "IT_ALL"
IT_ALL   → Member of: "COMPANY_EMPLOYEES"
```

**Result:** john.doe gets attributes:
- `IT_STAFF`
- `IT_ALL`
- `COMPANY_EMPLOYEES`

## Performance Optimization

### Group Caching
The system caches group information for 1 hour to reduce LDAP queries.

To force refresh:
```python
group_extractor.clear_cache()
```

### Connection Pooling
Consider implementing LDAP connection pooling for high-traffic scenarios (not included in current implementation).

## Security Considerations

### LDAP Injection Prevention
The system automatically sanitizes usernames to prevent LDAP injection attacks.

**Blocked characters:**
- `*`, `(`, `)`, `\`, `\x00`

### Credential Handling
- Passwords never logged
- Use LDAPS in production
- Consider certificate-based authentication

### Least Privilege
Service accounts used for group queries should have minimal permissions:
- READ access to user and group objects only
- No write or admin rights

## Sample AD Structure

```
COMPANY.LOCAL
├── Users
│   ├── john.doe (Member of: IT_ADMIN, FINANCE)
│   ├── jane.smith (Member of: HR_MANAGER)
│   └── bob.jones (Member of: IT_ADMIN, SECURITY_TEAM)
│
└── Security Groups
    ├── IT_ADMIN
    ├── FINANCE
    ├── HR_MANAGER
    ├── SECURITY_TEAM
    └── EXECUTIVES
```

## Production Checklist

- [ ] LDAPS enabled on domain controller
- [ ] SSL certificate installed and valid
- [ ] Firewall rules allow LDAP/LDAPS traffic
- [ ] Security groups created and users assigned
- [ ] Group naming follows conventions (uppercase, underscores)
- [ ] Test authentication and group extraction
- [ ] Service account created (if needed) with minimal permissions
- [ ] Connection pooling configured (for high traffic)
- [ ] Monitoring and logging enabled

## References

- [Microsoft LDAP Documentation](https://docs.microsoft.com/en-us/windows-server/identity/ad-ds/get-started/)
- [ldap3 Python Library](https://ldap3.readthedocs.io/)
- Active Directory Users and Computers (dsa.msc)
- LDAP client: ldp.exe (built into Windows Server)
