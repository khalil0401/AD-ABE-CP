# charm-crypto Installation Guide for Windows

## Problem Summary

charm-crypto has **known installation issues on Windows**:

1. **PyPI metadata bug**: Package reports version "0.0.0" instead of "0.43", causing pip to reject it
2. **GitHub installation fails**: SSL and build dependency errors
3. **Requires C++ compiler**: Needs Visual Studio Build Tools with specific components

## ✅ Working Solutions (in order of recommendation)

### Solution 1: Use WSL2 (Windows Subsystem for Linux) - **RECOMMENDED**

This bypasses all Windows compilation issues:

```powershell
# Install WSL2 (if not already installed)
wsl --install

# Inside WSL Ubuntu terminal:
sudo apt update
sudo apt install python3-pip python3-dev libgmp-dev libssl-dev
pip3 install charm-crypto

# Run your project in WSL
cd /mnt/c/Users/ATECH\ STORE/Desktop/ABE-CP
pip3 install -r requirements.txt
python3 client/main_gui.py
```

**Pros**: Clean, works reliably, Linux environment
**Cons**: Requires WSL2, GUI needs X11 server (VcXsrv/MobaXterm)

---

### Solution 2: Install Visual Studio Build Tools + Manual Build

**Step 1: Install Build Tools**

1. Download: https://visualstudio.microsoft.com/downloads/
2. Run installer
3. Select **"Desktop development with C++"**
4. Components needed:
   - MSVC v143 - VS 2022 C++ build tools
   - Windows 10/11 SDK
   - C++ CMake tools

**Step 2: Install Dependencies**

```powershell
pip install pyparsing
```

**Step 3: Try installation with ignore-installed**

```powershell
pip install --no-cache-dir --ignore-installed charm-crypto
```

**Pros**: Native Windows installation
**Cons**: Large download (several GB), may still fail

---

### Solution 3: Pre-compiled Wheel (if available)

Check for community-built wheels:

```powershell
# Try to find pre-built wheel
pip install charm-crypto --find-links https://github.com/JHUISI/charm/releases
```

**Note**: Pre-built Windows wheels are rare for charm-crypto

---

### Solution 4: Docker Container

Run the entire system in Docker:

```powershell
# Create Dockerfile
docker build -t abe-cp .
docker run -it -p 5000:5000 abe-cp
```

**Pros**: Isolated, reproducible
**Cons**: Requires Docker Desktop, GUI complicated

---

## 🔧 Current System Status

**What Works WITHOUT charm-crypto:**
- ✅ GUI interface (PyQt6)
- ✅ AD authentication (LDAP)
- ✅ Policy validation
- ✅ Audit logging (SQLite)
- ✅ Secure storage (Windows DPAPI)
- ✅ File selection and workflows

**What DOESN'T Work:**
- ❌ Actual file encryption/decryption
- ❌ Key Authority Server CP-ABE operations
- ❌ ABE key generation

---

## 🎯 Recommended Action Plan

### Option A: WSL2 (Full Functionality)

**Best for production/research use:**

1. Install WSL2
2. Install charm-crypto in WSL
3. Run entire system in WSL
4. Use X11 for GUI or run CLI only

### Option B: Test Without Encryption

**Best for testing UI/workflows:**

1. Keep current setup (charm-crypto import errors caught gracefully)
2. Test all non-encryption features:
   - GUI design and usability
   - AD integration
   - Policy builder
   - Audit logs
3. When you try to encrypt, you get clear error: "charm-crypto not installed"

### Option C: Visual Studio Build (Native Windows)

**Best if you need native Windows:**

1. Install Visual Studio Build Tools (5-7 GB download)
2. Retry charm-crypto installation
3. May still fail due to metadata bug

---

## ⚡ Quick Decision Guide

**I need working encryption NOW:**
→ Use **WSL2** (Solution 1)

**I just want to test the GUI/AD integration:**
→ Use **current setup** (encryption disabled, everything else works)

**I have time and want native Windows:**
→ Try **Visual Studio Build Tools** (Solution 2)

**I want production deployment:**
→ Use **WSL2 or Linux server** (charm-crypto works perfectly on Linux)

---

## 📝 What I've Done

I made charm-crypto imports **optional** so the system doesn't crash:

- GUI launches successfully ✅
- Login works ✅  
- AD integration works ✅
- When you try to encrypt, you get helpful error message ✅

This allows you to test 90% of the system while deciding on charm-crypto installation method.

---

## 🚀 Next Steps - Choose Your Path:

### Path 1: Full System with WSL2
```powershell
# In new PowerShell (Admin):
wsl --install
# Restart computer
# In WSL terminal:
cd /mnt/c/Users/ATECH\ STORE/Desktop/ABE-CP
sudo apt install python3-pip python3-dev libgmp-dev
pip3 install charm-crypto
pip3 install -r requirements.txt
python3 client/main_gui.py  # Needs X11 server
# OR
python3 client/main.py  # CLI works directly
```

### Path 2: Test Current System (No Charm)
```powershell
# Already working! Just run:
python client/main_gui.py

# Test:
- Login (if you have AD)
- Build policies visually
- View audit logs
- When you click "Encrypt" → helpful error explaining charm-crypto needed
```

### Path 3: Try Visual Studio Build
```powershell
# 1. Download VS Build Tools (several GB)
# 2. Install "Desktop development with C++"
# 3. Restart
pip install --no-cache-dir charm-crypto
# Cross fingers 🤞
```

---

## 💡 My Recommendation

**For Research/Development:** Use WSL2 + charm-crypto in Linux
**For UI Testing:** Use current setup (works perfectly for GUI/AD)
**For Production:** Deploy on Linux server (Ubuntu 22.04 recommended)

charm-crypto simply does not have reliable Windows support. The library maintainers focus on Linux, and Windows builds are community efforts with known issues.

---

## Questions?

1. **Do I NEED encryption for my use case?**
   - If testing workflows/UI: No
   - If actual data protection: Yes → use WSL2

2. **Can I use the system now?**
   - Yes! Everything except encryption works

3. **Will encryption ever work on Windows?**
   - Not reliably without WSL2 or extensive build environment setup

Let me know which path you want to take and I'll help you proceed!
