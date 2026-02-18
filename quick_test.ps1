# Quick Test Script - Run basic system checks
# Run: .\quick_test.ps1

Write-Host "`n=== ABE-CP Quick System Test ===" -ForegroundColor Cyan
Write-Host "Testing core components...`n" -ForegroundColor Yellow

# Activate virtual environment
& ".\venv\Scripts\Activate.ps1"

# Test 1: Check imports
Write-Host "Test 1: Checking critical imports..." -ForegroundColor Yellow
$pythonCode1 = @'
try:
    from crypto.secure_storage import SecureStorage
    from client.core.policy_validator import PolicyValidator
    print('PASS')
except Exception as e:
    print('FAIL')
'@
$test1 = python -c $pythonCode1

if ($test1 -eq "PASS") {
    Write-Host "  ✓ Core imports OK" -ForegroundColor Green
} else {
    Write-Host "  ✗ Import failed" -ForegroundColor Red
}

# Test 2: Policy Validator
Write-Host "`nTest 2: Testing policy validator..." -ForegroundColor Yellow
$pythonCode2 = @'
from client.core.policy_validator import PolicyValidator
v = PolicyValidator(['IT_ADMIN', 'FINANCE'])
valid, _ = v.validate('IT_ADMIN AND FINANCE')
print('PASS' if valid else 'FAIL')
'@
$test2 = python -c $pythonCode2

if ($test2 -eq "PASS") {
    Write-Host "  ✓ Policy validator OK" -ForegroundColor Green
} else {
    Write-Host "  ✗ Policy validator failed" -ForegroundColor Red
}

# Test 3: Secure Storage (DPAPI)
Write-Host "`nTest 3: Testing Windows DPAPI..." -ForegroundColor Yellow
$pythonCode3 = @'
from crypto.secure_storage import SecureStorage
s = SecureStorage()
test_data = b'test_encryption_12345'
encrypted = s.protect_data(test_data)
decrypted = s.unprotect_data(encrypted)
print('PASS' if decrypted == test_data else 'FAIL')
'@
$test3 = python -c $pythonCode3

if ($test3 -eq "PASS") {
    Write-Host "  ✓ Secure storage (DPAPI) OK" -ForegroundColor Green
} else {
    Write-Host "  ✗ Secure storage failed" -ForegroundColor Red
}

# Test 4: Check if charm-crypto is available
Write-Host "`nTest 4: Checking charm-crypto..." -ForegroundColor Yellow
$pythonCode4 = @'
try:
    from charm.toolbox.pairinggroup import PairingGroup
    print('PASS')
except ImportError:
    print('NOT_INSTALLED')
except Exception as e:
    print('ERROR')
'@
$test4 = python -c $pythonCode4

$charmOK = $false
if ($test4 -eq "PASS") {
    Write-Host "  ✓ charm-crypto installed" -ForegroundColor Green
    $charmOK = $true
} elseif ($test4 -eq "NOT_INSTALLED") {
    Write-Host "  ⚠ charm-crypto NOT installed (encryption will not work)" -ForegroundColor Yellow
} else {
    Write-Host "  ✗ charm-crypto error" -ForegroundColor Red
}

# Summary
Write-Host "`n=== Test Summary ===" -ForegroundColor Cyan

if ($charmOK) {
    Write-Host "✓ All core components ready!" -ForegroundColor Green
    Write-Host "`nNext steps:" -ForegroundColor Cyan
    Write-Host " 1. Start Key Authority Server:" -ForegroundColor White
    Write-Host "     cd key_authority" -ForegroundColor Gray
    Write-Host "     python server.py" -ForegroundColor Gray
    Write-Host "`n  2. Test GUI (new terminal):" -ForegroundColor White
    Write-Host "     cd client" -ForegroundColor Gray
    Write-Host "     python main_gui.py" -ForegroundColor Gray
} else {
    Write-Host "⚠ System partially ready (without encryption)" -ForegroundColor Yellow
    Write-Host "`nTo install charm-crypto:" -ForegroundColor Cyan
    Write-Host "  1. Install Visual Studio Build Tools" -ForegroundColor White
    Write-Host "  2. Run: pip install charm-crypto==0.43" -ForegroundColor Gray
    Write-Host "`nOr test other components without encryption:" -ForegroundColor Cyan
    Write-Host "  - AD authentication" -ForegroundColor White
    Write-Host "  - GUI interface" -ForegroundColor White
    Write-Host "  - Audit logging" -ForegroundColor White
}

Write-Host "`nFor detailed testing: See docs\TESTING.md" -ForegroundColor Cyan
Write-Host ""
