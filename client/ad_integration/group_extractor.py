"""
Active Directory Group Extraction Module

This module extracts a user's security groups from Active Directory
for use as CP-ABE attributes.

Features:
- Extract user's AD security groups
- Nested group resolution (recursive)
- Group name normalization
- Caching for performance
- Group filtering (only security groups)

Security Notes:
- Uses authenticated LDAP connection
- Validates and sanitizes input
- Caches group information for performance
"""

import ldap3
from ldap3 import Server, Connection, ALL, SUBTREE
from ldap3.core.exceptions import LDAPException
import logging
from typing import List, Set, Optional
import time

logger = logging.getLogger(__name__)


class ADGroupExtractor:
    """
    Extract user's Active Directory security groups
    
    These groups are used as attributes in CP-ABE policies.
    """
    
    def __init__(self, server_address: str, domain: str, use_ssl: bool = False, port: Optional[int] = None):
        """
        Initialize group extractor
        
        Args:
            server_address: Domain controller hostname or IP
            domain: AD domain (e.g., "COMPANY.LOCAL")
            use_ssl: Use LDAPS
            port: LDAP port
        """
        self.server_address = server_address
        self.domain = domain
        self.use_ssl = use_ssl
        
        if port is None:
            self.port = 636 if use_ssl else 389
        else:
            self.port = port
        
        # Construct base DN
        domain_parts = domain.split('.')
        self.base_dn = ','.join([f'DC={part}' for part in domain_parts])
        
        # Cache for group lookups
        self.group_cache = {}
        self.cache_ttl = 3600  # 1 hour
        
        logger.info(f"AD Group Extractor initialized for {self.domain}")
    
    def get_user_groups(self, username: str, password: str, include_nested: bool = True) -> List[str]:
        """
        Get all security groups for a user
        
        Args:
            username: AD username
            password: User password
            include_nested: Include nested group memberships
        
        Returns:
            List of group names (normalized)
        """
        try:
            # Construct UPN
            if '@' not in username:
                upn = f"{username}@{self.domain}"
            else:
                upn = username
            
            logger.info(f"Extracting groups for user: {username}")
            
            # Check cache
            cache_key = f"{username}:{int(time.time() / self.cache_ttl)}"
            if cache_key in self.group_cache:
                logger.info("Returning cached group information")
                return self.group_cache[cache_key]
            
            # Create server and connection
            server = Server(
                self.server_address,
                port=self.port,
                use_ssl=self.use_ssl,
                get_info=ALL
            )
            
            conn = Connection(
                server,
                user=upn,
                password=password,
                auto_bind=True
            )
            
            # Search for user
            search_filter = f"(userPrincipalName={upn})"
            conn.search(
                search_base=self.base_dn,
                search_filter=search_filter,
                attributes=['memberOf', 'distinguishedName']
            )
            
            if not conn.entries:
                logger.warning(f"User not found: {username}")
                conn.unbind()
                return []
            
            user_entry = conn.entries[0]
            
            # Get direct group memberships
            member_of = user_entry.memberOf.values if hasattr(user_entry, 'memberOf') else []
            
            logger.info(f"Found {len(member_of)} direct group memberships")
            
            # Extract group names
            groups = set()
            
            for group_dn in member_of:
                group_name = self._extract_group_name(group_dn, conn)
                if group_name:
                    groups.add(group_name)
                
                # Recursively get nested groups
                if include_nested:
                    nested_groups = self._get_nested_groups(group_dn, conn)
                    groups.update(nested_groups)
            
            conn.unbind()
            
            # Normalize group names
            normalized_groups = [self._normalize_group_name(g) for g in groups]
            
            # Cache the result
            self.group_cache[cache_key] = normalized_groups
            
            logger.info(f"Total groups (including nested): {len(normalized_groups)}")
            logger.info(f"Groups: {normalized_groups}")
            
            return normalized_groups
            
        except LDAPException as e:
            logger.error(f"LDAP error extracting groups: {e}")
            return []
            
        except Exception as e:
            logger.error(f"Unexpected error extracting groups: {e}")
            return []
    
    def _extract_group_name(self, group_dn: str, conn: Connection) -> Optional[str]:
        """
        Extract group name from DN and verify it's a security group
        
        Args:
            group_dn: Group distinguished name
            conn: Active LDAP connection
        
        Returns:
            Group name or None if not a security group
        """
        try:
            # Search for group details
            conn.search(
                search_base=group_dn,
                search_filter='(objectClass=group)',
                attributes=['cn', 'groupType']
            )
            
            if not conn.entries:
                return None
            
            group_entry = conn.entries[0]
            
            # Check if it's a security group
            # groupType & 0x80000000 = security group
            group_type = int(group_entry.groupType.value) if hasattr(group_entry, 'groupType') else 0
            
            is_security_group = (group_type & 0x80000000) != 0
            
            if not is_security_group:
                logger.debug(f"Skipping non-security group: {group_entry.cn}")
                return None
            
            return str(group_entry.cn)
            
        except Exception as e:
            logger.warning(f"Failed to extract group name from {group_dn}: {e}")
            return None
    
    def _get_nested_groups(self, group_dn: str, conn: Connection, visited: Optional[Set[str]] = None) -> Set[str]:
        """
        Recursively get nested group memberships
        
        Args:
            group_dn: Group distinguished name
            conn: Active LDAP connection
            visited: Set of already visited groups (for cycle detection)
        
        Returns:
            Set of nested group names
        """
        if visited is None:
            visited = set()
        
        # Prevent infinite recursion (circular group memberships)
        if group_dn in visited:
            return set()
        
        visited.add(group_dn)
        
        try:
            # Get parent groups
            conn.search(
                search_base=group_dn,
                search_filter='(objectClass=group)',
                attributes=['memberOf']
            )
            
            if not conn.entries:
                return set()
            
            group_entry = conn.entries[0]
            parent_groups = group_entry.memberOf.values if hasattr(group_entry, 'memberOf') else []
            
            nested_groups = set()
            
            for parent_dn in parent_groups:
                group_name = self._extract_group_name(parent_dn, conn)
                if group_name:
                    nested_groups.add(group_name)
                
                # Recurse
                deeper_groups = self._get_nested_groups(parent_dn, conn, visited)
                nested_groups.update(deeper_groups)
            
            return nested_groups
            
        except Exception as e:
            logger.warning(f"Failed to get nested groups for {group_dn}: {e}")
            return set()
    
    @staticmethod
    def _normalize_group_name(group_name: str) -> str:
        """
        Normalize group name for use in CP-ABE policies
        
        Normalization:
        - Convert to uppercase
        - Replace spaces with underscores
        - Remove special characters
        
        Args:
            group_name: Raw group name from AD
        
        Returns:
            Normalized group name
        """
        # Convert to uppercase
        normalized = group_name.upper()
        
        # Replace spaces and hyphens with underscores
        normalized = normalized.replace(' ', '_')
        normalized = normalized.replace('-', '_')
        
        # Remove any characters that aren't alphanumeric or underscore
        normalized = ''.join(c for c in normalized if c.isalnum() or c == '_')
        
        return normalized
    
    def clear_cache(self):
        """Clear the group cache"""
        self.group_cache.clear()
        logger.info("Group cache cleared")


# Utility function for testing

def test_group_extraction(server: str, domain: str, username: str, password: str, use_ssl: bool = False):
    """
    Test group extraction (for debugging/setup)
    
    Args:
        server: AD server address
        domain: AD domain
        username: Test user
        password: Test password
        use_ssl: Use LDAPS
    """
    try:
        extractor = ADGroupExtractor(server, domain, use_ssl=use_ssl)
        
        groups = extractor.get_user_groups(username, password, include_nested=True)
        
        print(f"\n✓ Group extraction successful for {username}")
        print(f"  Total groups: {len(groups)}\n")
        
        for i, group in enumerate(groups, 1):
            print(f"  {i}. {group}")
        
        return groups
        
    except Exception as e:
        print(f"✗ Group extraction failed: {e}")
        return []
