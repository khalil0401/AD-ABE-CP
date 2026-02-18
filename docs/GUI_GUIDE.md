# GUI User Guide

## Running the GUI Application

### Start the Application

```powershell
cd C:\Users\ATECH STORE\Desktop\ABE-CP\client
python main_gui.py
```

**Prerequisites:**
- Key Authority Server must be running
- PyQt6 installed (`pip install PyQt6`)
- Network access to AD and Key Authority

---

## Login Screen

![Login Dialog](../docs/screenshots/login.png)

### Fields

1. **Username**: Your AD username (e.g., `john.doe` or `john.doe@company.local`)
2. **Password**: Your AD password
3. **AD Server**: Domain controller hostname (default: `dc.company.local`)
4. **Domain**: AD domain name (default: `COMPANY.LOCAL`)
5. **Use LDAPS (SSL)**: Enable for secure LDAP connection (port 636)

### Process

1. Enter credentials
2. Configure server settings (if different from defaults)
3. Click **Login**
4. Application authenticates with AD
5. Extracts your security groups
6. Retrieves encryption keys from Key Authority
7. Opens main window

**Troubleshooting:**
- **"Authentication failed"**: Check username/password
- **Connection timeout**: Verify AD server is reachable
- **Key retrieval failed**: Ensure Key Authority Server is running

---

## Main Window

The main window has three tabs:

### 1. 🔒 Encrypt Tab

**Purpose**: Encrypt files with access control policies

#### Steps to Encrypt:

1. **Select File**:
   - Drag & drop file onto the drop zone, OR
   - Click **Browse...** to select file

2. **Define Access Policy**:
   - **Manual**: Type policy directly (e.g., `IT_ADMIN AND FINANCE`)
   - **Quick Build**: 
     - Select group from dropdown
     - Click **Add Group** to insert
     - Use **AND** / **OR** buttons to build complex policies

3. **Validate Policy**:
   - Real-time validation shows ✓ if valid, ✗ with error if invalid
   - Only valid policies can be encrypted

4. **Encrypt**:
   - Click **Encrypt File**
   - Confirm the operation
   - Progress bar shows encryption status
   - Success message displays output file locations

#### Output Files:
- `filename.enc` - Encrypted file (AES-256-GCM)
- `filename.abe` - Encrypted AES key (CP-ABE with policy)
- `filename_metadata.json` - Metadata (policy, timestamp, etc.)

#### Example Policies:

**Single Group:**
```
IT_ADMIN
```

**Multiple Groups (AND):**
```
IT_ADMIN AND FINANCE
```

**Multiple Groups (OR):**
```
HR_MANAGER OR CEO
```

**Complex Policy:**
```
(IT_ADMIN OR SECURITY_TEAM) AND (MANAGER OR DIRECTOR)
```

---

### 2. 🔓 Decrypt Tab

**Purpose**: Decrypt files if you satisfy the access policy

#### Steps to Decrypt:

1. **Select Encrypted File (.enc)**:
   - Click **Browse...** to select `.enc` file
   - System auto-detects matching `.abe` file if in same folder

2. **Select ABE File (.abe)**:
   - Manually browse if not auto-detected
   - OR use **Auto-Detect Matching Files** to scan a folder

3. **Decrypt**:
   - Click **Decrypt File**
   - Confirm the operation
   - System attempts to decrypt AES key using your AD groups
   - If successful: File decrypted
   - If failed: **Access Denied** (your groups don't satisfy policy)

#### Access Control:

Your decryption will succeed **ONLY IF** your AD groups satisfy the file's policy.

**Example:**
- **Policy**: `IT_ADMIN AND FINANCE`
- **Your Groups**: `IT_ADMIN`, `FINANCE`, `VPN_USERS`
- **Result**: ✓ **Access Granted** (you have both IT_ADMIN AND FINANCE)

**Example:**
- **Policy**: `IT_ADMIN AND FINANCE`
- **Your Groups**: `IT_ADMIN`, `HR`
- **Result**: ✗ **Access Denied** (missing FINANCE group)

---

### 3. 📋 Audit Logs Tab

**Purpose**: View security event history

#### Features:

1. **Filter by Event Type**:
   - All Events
   - LOGIN
   - ENCRYPT
   - DECRYPT
   - ACCESS_DENIED

2. **Limit Results**: Set maximum number of log entries (10-1000)

3. **Refresh**: Reload logs to see latest events

4. **Export to CSV**: Save logs as CSV file for analysis

#### Log Columns:

- **ID**: Log entry identifier
- **Timestamp**: When event occurred
- **Event**: Event type (LOGIN, ENCRYPT, DECRYPT)
- **Username**: User who performed action
- **Filename**: File involved (if applicable)
- **Status**: SUCCESS, FAILED, or ACCESS_DENIED (color-coded)
- **Details**: Additional information

#### Color Coding:
- **Green**: SUCCESS
- **Red**: FAILED or ACCESS_DENIED

---

## Menu Bar

### File Menu

- **Refresh Keys**: Retrieve updated keys (requires restart currently)
- **Exit**: Close application

### View Menu

- **Refresh Logs**: Reload audit log table

### Help Menu

- **About**: Application information and features
- **User Information**: Your AD username, DN, and security groups

---

## Status Bar

Bottom of window shows:
- Logged-in username
- Number of AD groups
- Current operation status

---

## Dark Mode Theme

The application uses a professional dark theme:
- **Background**: Dark gray (#1e1e1e)
- **Accent**: Teal (#0d7377)
- **Success**: Green
- **Error**: Red
- **Warning**: Orange

All UI elements are styled for consistency and reduced eye strain.

---

## Keyboard Shortcuts

- **Enter** (Login Dialog): Submit login
- **Escape** (Dialogs): Cancel
- **Tab**: Navigate between fields

---

## Configuration

Default configuration in `main_gui.py`:

```python
AD_SERVER = "dc.company.local"
AD_DOMAIN = "COMPANY.LOCAL"
AD_USE_SSL = False
KA_SERVER_URL = "https://localhost:5000"
KA_API_TOKEN = "your-api-token"
```

**For production**, create `client/config/gui_config.yaml`:

```yaml
ad:
  server: "dc.yourcompany.com"
  domain: "YOURCOMPANY.COM"
  use_ssl: true

key_authority:
  url: "https://ka.yourcompany.com:5000"
  api_token: "production-secure-token"
  verify_ssl: true
```

---

## Troubleshooting

### Application Won't Start

**Check:**
- Python 3.11+ installed
- PyQt6 installed: `pip install PyQt6`
- All dependencies installed: `pip install -r requirements.txt`

### Can't Login

**Solutions:**
- Verify AD server is reachable: `ping dc.company.local`
- Check username format (try `username`, `username@domain.com`, `DOMAIN\username`)
- Ensure LDAP port 389 (or 636 for LDAPS) is accessible
- Verify password is correct

### Key Retrieval Failed

**Solutions:**
- Start Key Authority Server: `cd key_authority && python server.py`
- Check Key Authority URL in config
- Verify API token matches server configuration
- Check network connectivity

### Encryption/Decryption Errors

**Solutions:**
- Ensure file paths are valid
- Check policy syntax (use validator feedback)
- Verify you have read/write permissions
- Check disk space

### GUI Not Responsive

**Solutions:**
- Operations run in background threads (encryption/decryption)
- Wait for progress bar to complete
- Check console for error messages

---

## Best Practices

### Security

1. **Never share private keys** - They're protected by your Windows login
2. **Use LDAPS in production** - Encrypt AD communication
3. **Use strong policies** - Don't encrypt with single common group
4. **Review audit logs** - Monitor for suspicious activity

### Usability

1. **Test policies** - Use Quick Build to ensure correct syntax
2. **Organize encrypted files** - Keep `.enc`, `.abe`, and `_metadata.json` together
3. **Document policies** - Maintain a policy catalog for your organization
4. **Regular key refresh** - Restart application if AD groups change

### Performance

1. **Close after use** - Don't leave application running idle
2. **Batch operations** - Encrypt multiple files in one session
3. **Clean cached keys** - Delete old keys if users are removed from AD

---

## Advanced Features

### Drag & Drop

You can drag files directly from Windows Explorer onto the encryption tab's drop zone for quick file selection.

### Policy Builder

The Quick Build feature helps construct complex policies:
1. Select group from dropdown
2. Click **Add Group** to add to policy
3. Use **AND** / **OR** buttons to combine
4. Edit policy text directly if needed

### Auto-Detection

When decrypting, the application automatically:
- Looks for matching `.abe` file when you select `.enc`
- Scans folders to find encrypted file pairs
- Validates file compatibility

### Real-Time Validation

Policy syntax is validated as you type, with immediate feedback on:
- Balanced parentheses
- Valid operators
- Attribute existence (all groups in policy must be in your AD)

---

## Screenshots Reference

| Screen | Description |
|--------|-------------|
| Login Dialog | AD credential input and server configuration |
| Main Window | Tabbed interface with dark theme |
| Encrypt Tab | Drag & drop file selection and policy builder |
| Decrypt Tab | File selection and access control feedback |
| Logs Tab | Filterable audit log table with export |

---

## FAQ

**Q: Can I encrypt multiple files at once?**
A: Currently one at a time. For batch operations, use the CLI (`main.py`).

**Q: What happens if I lose my private key?**
A: It's regenerated from Key Authority Server on next login. Your AD groups must still match to decrypt existing files.

**Q: Can I change a file's policy after encryption?**
A: No. You must decrypt (if you can) and re-encrypt with new policy.

**Q: My groups changed in AD. Do I need to update keys?**
A: Yes. Restart the application to retrieve updated keys with new groups.

**Q: Is there a file size limit?**
A: No hard limit. Large files (>1GB) may take longer to encrypt/decrypt.

**Q: Can I use the GUI and CLI together?**
A: Yes. They share the same backend and audit database.

---

## Support

For issues:
1. Check console output for error messages
2. Review audit logs for failed operations
3. Consult `docs/SETUP.md` for configuration help
4. Check `PROJECT_COMPLETION.md` for known limitations
