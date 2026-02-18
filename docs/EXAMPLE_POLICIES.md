# CP-ABE Policy Examples

## Policy Syntax

CP-ABE policies use boolean expressions with attributes (AD Security Groups).

### Operators
- **AND**: Both/all attributes required
- **OR**: Any one attribute sufficient
- **Parentheses ()**: Group expressions for precedence

### Format
- Attributes: Uppercase with underscores (e.g., `IT_ADMIN`, `FINANCE_DEPT`)
- Operators: Uppercase (AND, OR)
- Spacing: Recommended around operators for readability

## Basic Policies

### Single Attribute
```
IT_ADMIN
```
**Meaning**: User must be in the IT_ADMIN group

### Two Attributes with AND
```
IT_ADMIN AND FINANCE
```
**Meaning**: User must be in BOTH IT_ADMIN AND FINANCE groups

### Two Attributes with OR
```
HR_MANAGER OR CEO
```
**Meaning**: User must be in EITHER HR_MANAGER OR CEO group (or both)

## Intermediate Policies

### Three Attributes with AND
```
IT_ADMIN AND SECURITY_TEAM AND SENIOR_STAFF
```
**Meaning**: User must be in all three groups

### Three Attributes with OR
```
CTO OR CSO OR CEO
```
**Meaning**: User must be in at least one of the three groups

### Mixed AND/OR
```
IT_ADMIN AND (FINANCE OR ACCOUNTING)
```
**Meaning**: User must be in IT_ADMIN AND (FINANCE or ACCOUNTING)

## Advanced Policies

### Nested Parentheses
```
(IT_ADMIN OR SECURITY_TEAM) AND (MANAGER OR DIRECTOR)
```
**Meaning**: User must be:
- In IT_ADMIN or SECURITY_TEAM (at least one)
- AND in MANAGER or DIRECTOR (at least one)

### Complex Organizational Policy
```
(CTO OR IT_DIRECTOR) AND (SENIOR_STAFF OR EXECUTIVE)
```
**Meaning**: Senior IT leadership access

### Department-Based Policy
```
(FINANCE AND MANAGER) OR (ACCOUNTING AND DIRECTOR) OR CFO
```
**Meaning**: Finance department management or CFO

### Multi-Department Collaboration
```
(IT_ADMIN AND SECURITY_CLEARED) OR (HR_MANAGER AND PRIVACY_OFFICER)
```
**Meaning**: Cleared IT admins or privacy-focused HR managers

## Real-World Examples

### Example 1: Classified Document
```
(TOP_SECRET_CLEARANCE AND NEED_TO_KNOW) OR DIRECTOR_OF_INTELLIGENCE
```
**Use Case**: Classified files accessible only to those with clearance and need-to-know, or the intelligence director

### Example 2: Financial Report
```
(FINANCE AND (ANALYST OR MANAGER OR DIRECTOR)) OR CFO OR CEO
```
**Use Case**: Financial reports for finance team (analyst level or above) or C-level executives

### Example 3: HR Personal Data
```
(HR_DEPT AND (PRIVACY_OFFICER OR HR_DIRECTOR)) OR LEGAL_DEPT
```
**Use Case**: Personal employee data accessible to HR privacy officers/directors or legal department

### Example 4: Source Code Repository
```
(DEVELOPER AND PROJECT_ALPHA) OR (TECH_LEAD AND ENGINEERING) OR CTO
```
**Use Case**: Source code for specific project, accessible to project developers, tech leads, or CTO

### Example 5: Audit Logs
```
(SECURITY_TEAM AND ANALYST) OR (COMPLIANCE_OFFICER AND AUDITOR) OR CISO
```
**Use Case**: Security audit logs for security analysts, compliance auditors, or CISO

### Example 6: Medical Records
```
(PHYSICIAN AND TREATING_DOCTOR) OR (NURSE AND ASSIGNED_PATIENT) OR MEDICAL_DIRECTOR
```
**Use Case**: Patient medical records restricted to treating physician, assigned nurse, or medical director

## Policy Best Practices

### 1. **Start Simple**
Begin with single attributes or simple AND/OR combinations, then increase complexity as needed.

### 2. **Use Group Names Consistently**
Normalize AD group names (uppercase, underscores instead of spaces).

### 3. **Document Your Policies**
Maintain a policy catalog explaining what each policy means.

### 4. **Test Policies Thoroughly**
Test with multiple users having different group combinations.

### 5. **Avoid Over-Complexity**
If a policy becomes too complex, consider:
- Creating new AD groups
- Splitting files with different policies
- Simplifying access requirements

### 6. **Consider Revocation**
Remember that removing a user from AD groups will prevent future decryption.

## Policy Validation

Before encrypting, the system validates:
- ✓ Balanced parentheses
- ✓ Valid operator placement
- ✓ All attributes exist in your AD groups
- ✓ Maximum complexity limits

**Invalid Examples:**
```
AND IT_ADMIN          # Operator at start
IT_ADMIN AND          # Operator at end
IT_ADMIN AND AND FINANCE  # Consecutive operators
(IT_ADMIN AND         # Unbalanced parentheses
UNKNOWN_GROUP         # Group doesn't exist
```

## Policy Suggestions

The system automatically suggests policies based on your AD permissions:

Example output:
```
Suggested Policies:
1. IT_ADMIN
2. IT_ADMIN AND FINANCE
3. IT_ADMIN OR FINANCE
4. (IT_ADMIN OR MANAGER) AND SECURITY_TEAM
```

## Attribute Mapping

AD Security Group → CP-ABE Attribute:
```
"Domain Admins"     → DOMAIN_ADMINS
"IT-Admin"          → IT_ADMIN
"Finance Dept."     → FINANCE_DEPT
"HR_Team"           → HR_TEAM
```

**Normalization Rules:**
- Convert to uppercase
- Replace spaces and hyphens with underscores
- Remove special characters

## Testing Policies

### Test Policy Satisfaction

Create test users with different group combinations:

| User | Groups | Policy: `IT_ADMIN AND FINANCE` | Result |
|------|--------|--------------------------------|--------|
| Alice | IT_ADMIN, FINANCE | BOTH | ✓ Access Granted |
| Bob | IT_ADMIN | Only one | ✗ Access Denied |
| Carol | FINANCE | Only one | ✗ Access Denied |
| Dave | HR, SALES | Neither | ✗ Access Denied |

## Policy Evolution

As your organization grows, policies can evolve:

**Version 1:**
```
IT_ADMIN
```

**Version 2 (more restrictive):**
```
IT_ADMIN AND SENIOR_STAFF
```

**Version 3 (department expansion):**
```
(IT_ADMIN OR SECURITY_ADMIN) AND SENIOR_STAFF
```

**Note**: Policy changes only affect NEW encryptions. Existing encrypted files retain their original policy.
