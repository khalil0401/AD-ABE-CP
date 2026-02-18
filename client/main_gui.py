"""
AD-Integrated CP-ABE File Encryption System - GUI Application
Main entry point for graphical user interface

Run: python main_gui.py
"""

import sys
import os
import logging
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt

# Add parent to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from client.gui.styles import get_stylesheet
from client.gui.login_dialog import LoginDialog
from client.gui.main_window import MainWindow
from client.core.ka_client import KeyAuthorityClient
from crypto.secure_storage import SecureStorage

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class ABEApplication:
    """Main GUI application"""
    
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("ABE-CP")
        self.app.setOrganizationName("Enterprise Security")
        
        # Apply dark theme
        self.app.setStyleSheet(get_stylesheet())
        
        # Configuration (in production, load from config file)
        self.AD_SERVER = "dc.company.local"
        self.AD_DOMAIN = "COMPANY.LOCAL"
        self.AD_USE_SSL = False
        self.KA_SERVER_URL = "http://localhost:5000"  # Changed to HTTP (no TLS)
        self.KA_API_TOKEN = "CHANGE_ME_IN_PRODUCTION"  # Must match server's default token
        
        self.main_window = None
        self.username = None
        self.user_dn = None
        self.user_groups = []
        self.public_key = None
        self.private_key = None
    
    def run(self):
        """Run the application"""
        logger.info("=== ABE-CP GUI Application Starting ===")
        
        # Show login dialog
        if not self.show_login():
            logger.info("Login cancelled")
            return 0
        
        # Retrieve keys
        if not self.retrieve_keys():
            QMessageBox.critical(
                None,
                "Error",
                "Failed to retrieve encryption keys.\n\n"
                "Please check:\n"
                "• Key Authority Server is running\n"
                "• Network connectivity\n"
                "• Configuration settings"
            )
            return 1
        
        # Show main window
        self.main_window = MainWindow(
            self.username,
            self.user_dn,
            self.user_groups,
            self.public_key,
            self.private_key
        )
        self.main_window.show()
        
        # Run event loop
        return self.app.exec()
    
    def show_login(self):
        """Show login dialog"""
        login_dialog = LoginDialog(
            self.AD_SERVER,
            self.AD_DOMAIN,
            self.AD_USE_SSL
        )
        
        login_dialog.login_successful.connect(self.on_login_successful)
        
        result = login_dialog.exec()
        
        return result == LoginDialog.DialogCode.Accepted
    
    def on_login_successful(self, username, dn, groups):
        """Handle successful login"""
        self.username = username
        self.user_dn = dn
        self.user_groups = groups
        
        logger.info(f"Login successful: {username}")
        logger.info(f"User has {len(groups)} AD groups")
    
    def retrieve_keys(self):
        """Retrieve encryption keys"""
        try:
            logger.info("Retrieving keys from Key Authority")
            
            # Initialize Key Authority client
            ka_client = KeyAuthorityClient(
                self.KA_SERVER_URL,
                self.KA_API_TOKEN,
                verify_ssl=False  # Development only
            )
            
            # Health check (optional - continue even if it fails)
            if not ka_client.health_check():
                logger.warning("Key Authority Server health check failed - proceeding anyway")
                # Continue anyway - health check is not critical
            
            # Get public key
            self.public_key = ka_client.get_public_key()
            if not self.public_key:
                logger.error("Failed to retrieve public key")
                return False
            
            logger.info("Public key retrieved")
            
            # Check for cached private key
            secure_storage = SecureStorage()
            cached_private_key = secure_storage.load_private_key(self.username)
            
            if cached_private_key:
                logger.info("Using cached private key")
                self.private_key = cached_private_key
            else:
                # Generate new private key
                logger.info("Generating new private key")
                self.private_key = ka_client.generate_private_key(
                    self.username,
                    self.user_groups
                )
                
                if not self.private_key:
                    logger.error("Failed to generate private key")
                    return False
                
                # Cache private key
                secure_storage.save_private_key(self.username, self.private_key)
                logger.info("Private key cached")
            
            # Cache public key
            secure_storage.save_public_key(self.public_key)
            
            logger.info("Keys retrieved successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error retrieving keys: {e}")
            return False


def main():
    """Main entry point"""
    # High DPI scaling is automatic in PyQt6 6.6+, no need to set attributes
    
    # Create and run application
    app = ABEApplication()
    sys.exit(app.run())


if __name__ == '__main__':
    main()
