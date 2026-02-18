"""
Policy Validator for CP-ABE Access Control Policies

This module validates and parses CP-ABE policy expressions to ensure
they are syntactically correct and use valid attributes.

Features:
- Boolean expression parsing (AND, OR, parentheses)
- Attribute validation against available AD groups
- Policy complexity limits
- Helpful error messages
- Policy syntax checking

Policy Syntax:
- Attributes: Uppercase names (e.g., IT_ADMIN, FINANCE)
- AND operator: Both attributes required
- OR operator: Either attribute sufficient
- Parentheses: Group expressions (e.g., (IT_ADMIN OR MANAGER) AND FINANCE)
"""

import re
import logging
from typing import List, Tuple, Set

logger = logging.getLogger(__name__)


class PolicyValidator:
    """
    CP-ABE policy validator and parser
    
    Validates policy syntax and checks attribute availability.
    """
    
    MAX_POLICY_LENGTH = 500  # Maximum characters in policy
    MAX_ATTRIBUTES = 20  # Maximum unique attributes in policy
    MAX_DEPTH = 5  # Maximum nesting depth for parentheses
    
    def __init__(self, available_attributes: List[str]):
        """
        Initialize policy validator
        
        Args:
            available_attributes: List of valid attributes (user's AD groups)
        """
        self.available_attributes = set(attr.upper() for attr in available_attributes)
        logger.info(f"PolicyValidator initialized with {len(self.available_attributes)} attributes")
    
    def validate(self, policy: str) -> Tuple[bool, str]:
        """
        Validate policy syntax and attributes
        
        Args:
            policy: Policy string to validate
        
        Returns:
            Tuple of (is_valid, error_message)
            error_message is empty string if valid
        """
        try:
            # Basic checks
            if not policy or not policy.strip():
                return False, "Policy cannot be empty"
            
            policy_stripped = policy.strip()
            
            if len(policy_stripped) > self.MAX_POLICY_LENGTH:
                return False, f"Policy too long (max {self.MAX_POLICY_LENGTH} characters)"
            
            # Check balanced parentheses
            if not self._check_balanced_parentheses(policy_stripped):
                return False, "Unbalanced parentheses in policy"
            
            # Check nesting depth
            depth = self._get_nesting_depth(policy_stripped)
            if depth > self.MAX_DEPTH:
                return False, f"Policy nesting too deep (max depth: {self.MAX_DEPTH})"
            
            # Extract and validate operators
            if not self._validate_operators(policy_stripped):
                return False, "Invalid operator placement or invalid operator"
            
            # Extract attributes from policy
            attributes = self._extract_attributes(policy_stripped)
            
            if not attributes:
                return False, "Policy must contain at least one attribute"
            
            if len(attributes) > self.MAX_ATTRIBUTES:
                return False, f"Too many attributes (max {self.MAX_ATTRIBUTES})"
            
            # Check if all attributes are available
            invalid_attrs = attributes - self.available_attributes
            if invalid_attrs:
                return False, f"Unknown attributes: {', '.join(sorted(invalid_attrs))}"
            
            logger.info(f"Policy validated successfully: {policy_stripped}")
            return True, ""
            
        except Exception as e:
            logger.error(f"Policy validation error: {e}")
            return False, f"Validation error: {str(e)}"
    
    @staticmethod
    def _check_balanced_parentheses(policy: str) -> bool:
        """Check if parentheses are balanced"""
        count = 0
        for char in policy:
            if char == '(':
                count += 1
            elif char == ')':
                count -= 1
            if count < 0:
                return False
        return count == 0
    
    @staticmethod
    def _get_nesting_depth(policy: str) -> int:
        """Get maximum nesting depth of parentheses"""
        max_depth = 0
        current_depth = 0
        
        for char in policy:
            if char == '(':
                current_depth += 1
                max_depth = max(max_depth, current_depth)
            elif char == ')':
                current_depth -= 1
        
        return max_depth
    
    def _validate_operators(self, policy: str) -> bool:
        """Validate operator usage"""
        # Replace parentheses and attributes with placeholders for operator checking
        simplified = policy
        
        # Remove attribute names (keep only operators and parentheses)
        simplified = re.sub(r'[A-Z_][A-Z0-9_]*', 'A', simplified)
        
        # Check for consecutive operators
        if re.search(r'(AND|OR)\s+(AND|OR)', simplified, re.IGNORECASE):
            return False
        
        # Check for operator at start or end
        if re.match(r'^\s*(AND|OR)', simplified, re.IGNORECASE):
            return False
        if re.search(r'(AND|OR)\s*$', simplified, re.IGNORECASE):
            return False
        
        # Check for operator next to parentheses (invalid patterns)
        if re.search(r'\(\s*(AND|OR)', simplified, re.IGNORECASE):
            return False
        if re.search(r'(AND|OR)\s*\)', simplified, re.IGNORECASE):
            return False
        
        return True
    
    def _extract_attributes(self, policy: str) -> Set[str]:
        """
        Extract all attribute names from policy
        
        Returns:
            Set of attribute names (normalized)
        """
        # Remove operators and parentheses
        # Look for attribute names (alphanumeric + underscore, starting with letter)
        pattern = r'\b(?!AND\b|OR\b)[A-Z_][A-Z0-9_]*\b'
        
        matches = re.findall(pattern, policy.upper())
        
        return set(matches)
    
    def get_required_attributes(self, policy: str) -> List[str]:
        """
        Get list of attributes used in policy
        
        Args:
            policy: Policy string
        
        Returns:
            List of attribute names
        """
        attributes = self._extract_attributes(policy)
        return sorted(list(attributes))
    
    def suggest_policies(self) -> List[str]:
        """
        Suggest example policies based on available attributes
        
        Returns:
            List of example policy strings
        """
        attrs = sorted(list(self.available_attributes))
        
        if not attrs:
            return []
        
        suggestions = []
        
        # Single attribute
        if len(attrs) >= 1:
            suggestions.append(attrs[0])
        
        # Two attributes with AND
        if len(attrs) >= 2:
            suggestions.append(f"{attrs[0]} AND {attrs[1]}")
        
        # Two attributes with OR
        if len(attrs) >= 2:
            suggestions.append(f"{attrs[0]} OR {attrs[1]}")
        
        # Complex nested
        if len(attrs) >= 3:
            suggestions.append(f"({attrs[0]} OR {attrs[1]}) AND {attrs[2]}")
        
        return suggestions
    
    @staticmethod
    def normalize_policy(policy: str) -> str:
        """
        Normalize policy for consistent storage
        
        Args:
            policy: Raw policy string
        
        Returns:
            Normalized policy (uppercase, cleaned whitespace)
        """
        # Convert to uppercase
        normalized = policy.upper()
        
        # Normalize whitespace
        normalized = ' '.join(normalized.split())
        
        # Ensure consistent operator spacing
        normalized = re.sub(r'\s*AND\s*', ' AND ', normalized)
        normalized = re.sub(r'\s*OR\s*', ' OR ', normalized)
        normalized = re.sub(r'\s*\(\s*', '(', normalized)
        normalized = re.sub(r'\s*\)\s*', ') ', normalized)
        
        return normalized.strip()
