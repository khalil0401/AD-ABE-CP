"""
Main Application Window

Tabbed interface for encryption, decryption, and logs.
"""

from PyQt6.QtWidgets import (QMainWindow, QTabWidget, QWidget, QVBoxLayout,
                              QLabel, QStatusBar, QMenuBar, QMenu, QMessageBox)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction
import sys
import os
import logging

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from client.gui.encrypt_tab import EncryptTab
from client.gui.decrypt_tab import DecryptTab
from client.gui.logs_tab import LogsTab
from client.core.audit_logger import AuditLogger

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self, username, user_dn, user_groups, public_key, private_key):
        super().__init__()
        
        self.username = username
        self.user_dn = user_dn
        self.user_groups = user_groups
        self.public_key = public_key
        self.private_key = private_key
        
        self.audit_logger = AuditLogger()
        
        self.init_ui()
        
        # Show welcome message
        QTimer.singleShot(500, self.show_welcome)
    
    def init_ui(self):
        """Initialize user interface"""
        self.setWindowTitle("AD-Integrated CP-ABE File Encryption System")
        self.setMinimumSize(1000, 700)
        
        # Create menu bar
        self.create_menu()
        
        # Create tab widget
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        
        # Create tabs
        self.encrypt_tab = EncryptTab(self.user_groups, self.public_key)
        self.encrypt_tab.encryption_completed.connect(self.on_encryption_completed)
        self.tabs.addTab(self.encrypt_tab, "🔒 Encrypt")
        
        self.decrypt_tab = DecryptTab(self.public_key, self.private_key)
        self.decrypt_tab.decryption_completed.connect(self.on_decryption_completed)
        self.tabs.addTab(self.decrypt_tab, "🔓 Decrypt")
        
        self.logs_tab = LogsTab(self.audit_logger)
        self.tabs.addTab(self.logs_tab, "📋 Audit Logs")
        
        # Set central widget
        self.setCentralWidget(self.tabs)
        
        # Create status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.update_status_bar()
    
    def create_menu(self):
        """Create menu bar"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        refresh_keys_action = QAction("Refresh Keys", self)
        refresh_keys_action.triggered.connect(self.refresh_keys)
        file_menu.addAction(refresh_keys_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu("&View")
        
        refresh_logs_action = QAction("Refresh Logs", self)
        refresh_logs_action.triggered.connect(self.refresh_logs)
        view_menu.addAction(refresh_logs_action)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
        user_info_action = QAction("User Information", self)
        user_info_action.triggered.connect(self.show_user_info)
        help_menu.addAction(user_info_action)
    
    def update_status_bar(self):
        """Update status bar"""
        group_count = len(self.user_groups)
        self.status_bar.showMessage(
            f"Logged in as: {self.username} | Groups: {group_count} | Ready"
        )
    
    def show_welcome(self):
        """Show welcome message"""
        QMessageBox.information(
            self,
            "Welcome",
            f"Welcome, {self.username}!\n\n"
            f"You have access to {len(self.user_groups)} AD security groups.\n\n"
            "You can now:\n"
            "• Encrypt files with access policies\n"
            "• Decrypt files (if you satisfy the policy)\n"
            "• View audit logs"
        )
    
    def on_encryption_completed(self, filename, policy, result):
        """Handle encryption completion"""
        logger.info(f"Encryption completed: {filename}")
        
        # Log to audit
        self.audit_logger.log_event(
            'ENCRYPT',
            username=self.username,
            filename=filename,
            policy=policy,
            status='SUCCESS'
        )
        
        # Refresh logs tab
        self.logs_tab.load_logs()
        
        # Update status
        self.status_bar.showMessage(f"✓ Encrypted: {filename}", 5000)
    
    def on_decryption_completed(self, filename, success, message):
        """Handle decryption completion"""
        logger.info(f"Decryption attempt: {filename} - {status}")
        
        # Log to audit
        status = 'SUCCESS' if success else 'ACCESS_DENIED'
        self.audit_logger.log_event(
            'DECRYPT',
            username=self.username,
            filename=filename,
            status=status,
            details=message
        )
        
        # Refresh logs tab
        self.logs_tab.load_logs()
        
        # Update status
        if success:
            self.status_bar.showMessage(f"✓ Decrypted: {filename}", 5000)
        else:
            self.status_bar.showMessage(f"✗ Access Denied: {filename}", 5000)
    
    def refresh_keys(self):
        """Refresh keys (placeholder)"""
        QMessageBox.information(
            self,
            "Refresh Keys",
            "Key refresh functionality:\n\n"
            "In a production environment, this would:\n"
            "• Contact Key Authority Server\n"
            "• Retrieve updated public key\n"
            "• Regenerate private key if groups changed\n\n"
            "Current implementation: Requires application restart"
        )
    
    def refresh_logs(self):
        """Refresh audit logs"""
        self.logs_tab.load_logs()
        self.status_bar.showMessage("✓ Logs refreshed", 3000)
    
    def show_about(self):
        """Show about dialog"""
        QMessageBox.about(
            self,
            "About ABE-CP",
            "<h2>AD-Integrated CP-ABE File Encryption System</h2>"
            "<p><b>Version:</b> 1.0.0</p>"
            "<p><b>Description:</b> Enterprise-grade file encryption using "
            "Ciphertext-Policy Attribute-Based Encryption integrated with "
            "Microsoft Active Directory.</p>"
            "<p><b>Features:</b></p>"
            "<ul>"
            "<li>AES-256-GCM symmetric encryption</li>"
            "<li>CP-ABE policy-based access control</li>"
            "<li>Active Directory integration</li>"
            "<li>Comprehensive audit logging</li>"
            "<li>Windows DPAPI key protection</li>"
            "</ul>"
            "<p><b>Security:</b> All operations are logged and cryptographically enforced.</p>"
        )
    
    def show_user_info(self):
        """Show user information"""
        groups_text = "\n".join(f"  • {group}" for group in sorted(self.user_groups))
        
        QMessageBox.information(
            self,
            "User Information",
            f"<h3>Current User</h3>"
            f"<p><b>Username:</b> {self.username}</p>"
            f"<p><b>Distinguished Name:</b><br>{self.user_dn}</p>"
            f"<p><b>AD Security Groups ({len(self.user_groups)}):</b></p>"
            f"<pre>{groups_text}</pre>"
            f"<p><i>These groups are used as attributes for CP-ABE policies.</i></p>"
        )
    
    def closeEvent(self, event):
        """Handle window close"""
        reply = QMessageBox.question(
            self,
            "Confirm Exit",
            "Are you sure you want to exit?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            logger.info(f"User {self.username} logged out")
            event.accept()
        else:
            event.ignore()
