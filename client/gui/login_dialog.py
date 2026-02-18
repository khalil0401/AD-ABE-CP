"""
Login Dialog for Active Directory Authentication

Provides secure credential input and AD authentication.
"""

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                              QLineEdit, QPushButton, QCheckBox, QMessageBox,
                              QGroupBox, QFormLayout)
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtGui import QIcon, QFont
import sys
import os

# Add parent to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from client.ad_integration.ad_auth import ADAuthenticator
from client.ad_integration.group_extractor import ADGroupExtractor
import logging

logger = logging.getLogger(__name__)


class AuthWorker(QThread):
    """Background thread for AD authentication"""
    
    finished = pyqtSignal(bool, str, list)  # success, user_dn, groups
    error = pyqtSignal(str)
    
    def __init__(self, ad_server, ad_domain, username, password, use_ssl=False):
        super().__init__()
        self.ad_server = ad_server
        self.ad_domain = ad_domain
        self.username = username
        self.password = password
        self.use_ssl = use_ssl
    
    def run(self):
        """Perform authentication in background"""
        try:
            # Authenticate
            auth = ADAuthenticator(self.ad_server, self.ad_domain, self.use_ssl)
            success, dn = auth.authenticate(self.username, self.password)
            
            if not success:
                self.finished.emit(False, "", [])
                return
            
            # Extract groups
            extractor = ADGroupExtractor(self.ad_server, self.ad_domain, self.use_ssl)
            groups = extractor.get_user_groups(self.username, self.password, include_nested=True)
            
            self.finished.emit(True, dn or "", groups)
            
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            self.error.emit(str(e))


class LoginDialog(QDialog):
    """AD Login Dialog"""
    
    # Signals
    login_successful = pyqtSignal(str, str, list)  # username, dn, groups
    
    def __init__(self, ad_server="dc.company.local", ad_domain="COMPANY.LOCAL", 
                 use_ssl=False, parent=None):
        super().__init__(parent)
        
        self.ad_server = ad_server
        self.ad_domain = ad_domain
        self.use_ssl = use_ssl
        
        self.auth_worker = None
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface"""
        self.setWindowTitle("Login - ABE-CP")
        self.setFixedWidth(450)
        self.setModal(True)
        
        # Main layout
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # Title
        title_label = QLabel("AD-Integrated CP-ABE")
        title_label.setObjectName("titleLabel")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        
        subtitle_label = QLabel("File Encryption System")
        subtitle_label.setObjectName("subtitleLabel")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle_label)
        
        # Credentials group
        cred_group = QGroupBox("Active Directory Credentials")
        cred_layout = QFormLayout()
        cred_layout.setSpacing(15)
        
        # Username
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("username or username@domain.com")
        self.username_input.textChanged.connect(self.clear_error)
        cred_layout.addRow("Username:", self.username_input)
        
        # Password
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Enter your password")
        self.password_input.textChanged.connect(self.clear_error)
        self.password_input.returnPressed.connect(self.authenticate)
        cred_layout.addRow("Password:", self.password_input)
        
        cred_group.setLayout(cred_layout)
        layout.addWidget(cred_group)
        
        # Server info group
        server_group = QGroupBox("Server Information")
        server_layout = QFormLayout()
        server_layout.setSpacing(10)
        
        # AD Server
        self.server_input = QLineEdit(self.ad_server)
        self.server_input.setPlaceholderText("dc.company.local")
        server_layout.addRow("AD Server:", self.server_input)
        
        # Domain
        self.domain_input = QLineEdit(self.ad_domain)
        self.domain_input.setPlaceholderText("COMPANY.LOCAL")
        server_layout.addRow("Domain:", self.domain_input)
        
        # Use SSL
        self.ssl_checkbox = QCheckBox("Use LDAPS (SSL)")
        self.ssl_checkbox.setChecked(self.use_ssl)
        server_layout.addRow("", self.ssl_checkbox)
        
        server_group.setLayout(server_layout)
        layout.addWidget(server_group)
        
        # Options
        self.remember_username = QCheckBox("Remember username")
        layout.addWidget(self.remember_username)
        
        # Demo Mode Checkbox (for testing without AD)
        self.demo_mode = QCheckBox("Demo Mode (No AD Required)")
        self.demo_mode.setToolTip("Test the application without Active Directory.\nUses simulated user with test groups.")
        layout.addWidget(self.demo_mode)
        
        # Error label
        self.error_label = QLabel("")
        self.error_label.setObjectName("errorLabel")
        self.error_label.setWordWrap(True)
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)
        
        # Status label
        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.login_btn = QPushButton("Login")
        self.login_btn.setDefault(True)
        self.login_btn.clicked.connect(self.authenticate)
        button_layout.addWidget(self.login_btn)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # Focus on username field
        self.username_input.setFocus()
    
    def clear_error(self):
        """Clear error message"""
        self.error_label.setVisible(False)
        self.error_label.setText("")
        self.status_label.setVisible(False)
        self.status_label.setText("")
    
    def show_error(self, message):
        """Show error message"""
        self.error_label.setText(f"✗ {message}")
        self.error_label.setVisible(True)
        self.status_label.setVisible(False) # Hide status if error occurs
    
    def authenticate(self):
        """Authenticate user (AD or Demo Mode)"""
        self.login_btn.setEnabled(False)
        self.clear_error() # Clear previous errors/status
        self.status_label.setText("Authenticating...")
        self.status_label.setVisible(True)
        
        # Check if Demo Mode
        if self.demo_mode.isChecked():
            # Demo Mode - no AD required
            username = self.username_input.text().strip() or "demo_user"
            
            # Simulate successful authentication with test groups
            demo_dn = f"CN={username},OU=Users,DC=demo,DC=local"
            demo_groups = [
                "IT_ADMIN",
                "FINANCE", 
                "HR",
                "ENGINEERING",
                "MANAGEMENT"
            ]
            
            QMessageBox.information(
                self,
                "Demo Mode",
                f"Logged in as: {username}\n\n"
                f"Demo Groups ({len(demo_groups)}):\n" + "\n".join(f"  • {g}" for g in demo_groups) +
                "\n\nNote: This is a simulation. No actual AD connection."
            )
            
            self.login_successful.emit(username, demo_dn, demo_groups)
            self.accept()
            return
        
        # Real AD Authentication
        username = self.username_input.text().strip()
        password = self.password_input.text()
        ad_server = self.server_input.text().strip()
        ad_domain = self.domain_input.text().strip()
        use_ssl = self.ssl_checkbox.isChecked()
        
        # Validate
        if not username:
            self.show_error("Please enter username")
            self.username_input.setFocus()
            return
        
        if not password:
            self.show_error("Please enter password")
            self.password_input.setFocus()
            return
        
        if not ad_server or not ad_domain:
            self.show_error("Please enter AD server and domain")
            return
        
        # Disable UI
        self.set_ui_enabled(False)
        self.login_btn.setText("Authenticating...")
        self.clear_error()
        
        # Start authentication in background
        self.auth_worker = AuthWorker(ad_server, ad_domain, username, password, use_ssl)
        self.auth_worker.finished.connect(self.on_auth_finished)
        self.auth_worker.error.connect(self.on_auth_error)
        self.auth_worker.start()
    
    def on_auth_finished(self, success, dn, groups):
        """Handle authentication result"""
        self.set_ui_enabled(True)
        self.login_btn.setText("Login")
        
        if success:
            username = self.username_input.text().strip()
            logger.info(f"Login successful: {username}")
            
            # Emit signal
            self.login_successful.emit(username, dn, groups)
            
            # Close dialog
            self.accept()
        else:
            self.show_error("Authentication failed. Please check your credentials.")
            self.password_input.clear()
            self.password_input.setFocus()
    
    def on_auth_error(self, error_msg):
        """Handle authentication error"""
        self.set_ui_enabled(True)
        self.login_btn.setText("Login")
        
        self.show_error(f"Error: {error_msg}")
        logger.error(f"Authentication error: {error_msg}")
    
    def set_ui_enabled(self, enabled):
        """Enable/disable UI elements"""
        self.username_input.setEnabled(enabled)
        self.password_input.setEnabled(enabled)
        self.server_input.setEnabled(enabled)
        self.domain_input.setEnabled(enabled)
        self.ssl_checkbox.setEnabled(enabled)
        self.login_btn.setEnabled(enabled)
