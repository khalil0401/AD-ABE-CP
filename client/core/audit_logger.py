"""
Audit Logger

SQLite-based audit logging for encryption, decryption, and authentication events.
"""

import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict
import csv

logger = logging.getLogger(__name__)


class AuditLogger:
    """Audit trail for security events"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = Path.home() / 'AppData' / 'Local' / 'ABE-CP' / 'audit.db'
        
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._init_database()
        logger.info(f"Audit logger initialized: {self.db_path}")
    
    def _init_database(self):
        """Create audit log table"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                username TEXT,
                filename TEXT,
                policy TEXT,
                status TEXT,
                details TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def log_event(self, event_type: str, username: str = None, filename: str = None, 
                  policy: str = None, status: str = 'SUCCESS', details: str = ''):
        """Log security event"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO audit_log (timestamp, event_type, username, filename, policy, status, details)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (datetime.utcnow().isoformat(), event_type, username, filename, policy, status, details))
            
            conn.commit()
            conn.close()
            
            logger.debug(f"Audit event logged: {event_type}")
            
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
    
    def get_logs(self, limit: int = 100, event_type: str = None) -> List[Dict]:
        """Retrieve audit logs"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if event_type:
                cursor.execute('''
                    SELECT * FROM audit_log WHERE event_type = ? ORDER BY id DESC LIMIT ?
                ''', (event_type, limit))
            else:
                cursor.execute('''
                    SELECT * FROM audit_log ORDER BY id DESC LIMIT ?
                ''', (limit,))
            
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            
            conn.close()
            
            return [dict(zip(columns, row)) for row in rows]
            
        except Exception as e:
            logger.error(f"Failed to retrieve logs: {e}")
            return []
    
    def export_csv(self, output_file: str, limit: int = 1000):
        """Export logs to CSV"""
        try:
            logs = self.get_logs(limit=limit)
            
            with open(output_file, 'w', newline='') as f:
                if not logs:
                    return
                
                writer = csv.DictWriter(f, fieldnames=logs[0].keys())
                writer.writeheader()
                writer.writerows(logs)
            
            logger.info(f"Audit logs exported to: {output_file}")
            
        except Exception as e:
            logger.error(f"Failed to export logs: {e}")
            raise
