"""
Decryption Tab - File decryption interface
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                              QPushButton, QLineEdit, QFileDialog,
                              QGroupBox, QMessageBox, QProgressBar, QTextEdit)
from PyQt6.QtCore import Qt, pyqtSignal, QThread
import os
import sys
from pathlib import Path
import logging

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from client.core.crypto_engine import DecryptionEngine

logger = logging.getLogger(__name__)


class DecryptWorker(QThread):
    """Background decryption thread"""
    
    progress = pyqtSignal(int)
    finished = pyqtSignal(bool, str, str)  # success, message, output_file
    
    def __init__(self, enc_file, abe_file, public_key, private_key):
        super().__init__()
        self.enc_file = enc_file
        self.abe_file = abe_file
        self.public_key = public_key
        self.private_key = private_key
    
    def run(self):
        try:
            self.progress.emit(25)
            
            engine = DecryptionEngine()
            
            self.progress.emit(50)
            
            output_file = engine.decrypt_file(
                self.enc_file,
                self.abe_file,
                self.public_key,
                self.private_key
            )
            
            self.progress.emit(100)
            
            self.finished.emit(True, "Decryption successful!", output_file)
            
        except ValueError as e:
            # Policy not satisfied
            logger.warning(f"Access denied: {e}")
            self.finished.emit(False, f"Access Denied: {str(e)}", "")
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            self.finished.emit(False, f"Decryption failed: {str(e)}", "")


class DecryptTab(QWidget):
    """Decryption interface tab"""
    
    # Signals
    decryption_completed = pyqtSignal(str, bool, str)  # filename, success, message
    
    def __init__(self, public_key, private_key, parent=None):
        super().__init__(parent)
        
        self.public_key = public_key
        self.private_key = private_key
        
        self.enc_file = None
        self.abe_file = None
        self.decrypt_worker = None
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface"""
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # Title
        title = QLabel("Decrypt File")
        title.setObjectName("titleLabel")
        layout.addWidget(title)
        
        # Encrypted file group
        enc_group = QGroupBox("Encrypted File (.enc)")
        enc_layout = QHBoxLayout()
        
        self.enc_path_label = QLabel("No file selected")
        self.enc_path_label.setWordWrap(True)
        enc_layout.addWidget(self.enc_path_label, 1)
        
        enc_browse_button = QPushButton("Browse...")
        enc_browse_button.clicked.connect(self.browse_enc_file)
        enc_layout.addWidget(enc_browse_button)
        
        enc_group.setLayout(enc_layout)
        layout.addWidget(enc_group)
        
        # ABE file group
        abe_group = QGroupBox("ABE File (.abe)")
        abe_layout = QHBoxLayout()
        
        self.abe_path_label = QLabel("No file selected")
        self.abe_path_label.setWordWrap(True)
        abe_layout.addWidget(self.abe_path_label, 1)
        
        abe_browse_button = QPushButton("Browse...")
        abe_browse_button.clicked.connect(self.browse_abe_file)
        abe_layout.addWidget(abe_browse_button)
        
        abe_group.setLayout(abe_layout)
        layout.addWidget(abe_group)
        
        # Auto-detect button
        auto_detect_button = QPushButton("Auto-Detect Matching Files")
        auto_detect_button.clicked.connect(self.auto_detect_files)
        layout.addWidget(auto_detect_button)
        
        # Info text
        info_text = QTextEdit()
        info_text.setReadOnly(True)
        info_text.setMaximumHeight(80)
        info_text.setText(
            "ℹ️ Access Control:\n"
            "You can only decrypt files if your Active Directory groups satisfy the access policy.\n"
            "If access is denied, contact the file owner or your AD administrator."
        )
        layout.addWidget(info_text)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self.clear_all)
        button_layout.addWidget(clear_button)
        
        self.decrypt_button = QPushButton("Decrypt File")
        self.decrypt_button.setObjectName("successButton")
        self.decrypt_button.clicked.connect(self.decrypt_file)
        self.decrypt_button.setEnabled(False)
        button_layout.addWidget(self.decrypt_button)
        
        layout.addLayout(button_layout)
        
        layout.addStretch()
        
        self.setLayout(layout)
    
    def browse_enc_file(self):
        """Browse for encrypted file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Encrypted File",
            "",
            "Encrypted Files (*.enc);;All Files (*.*)"
        )
        
        if file_path:
            self.enc_file = file_path
            self.enc_path_label.setText(f"Selected: {os.path.basename(file_path)}")
            
            # Try to auto-detect ABE file
            abe_path = file_path.replace('.enc', '.abe')
            if os.path.exists(abe_path):
                self.abe_file = abe_path
                self.abe_path_label.setText(f"Auto-detected: {os.path.basename(abe_path)}")
            
            self.update_decrypt_button()
    
    def browse_abe_file(self):
        """Browse for ABE file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select ABE File",
            "",
            "ABE Files (*.abe);;All Files (*.*)"
        )
        
        if file_path:
            self.abe_file = file_path
            self.abe_path_label.setText(f"Selected: {os.path.basename(file_path)}")
            self.update_decrypt_button()
    
    def auto_detect_files(self):
        """Auto-detect matching encrypted and ABE files"""
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Folder with Encrypted Files"
        )
        
        if not folder:
            return
        
        # Find .enc files
        enc_files = list(Path(folder).glob("*.enc"))
        
        if not enc_files:
            QMessageBox.information(self, "No Files", "No .enc files found in selected folder.")
            return
        
        # Use first match
        enc_file = str(enc_files[0])
        abe_file = enc_file.replace('.enc', '.abe')
        
        if os.path.exists(abe_file):
            self.enc_file = enc_file
            self.abe_file = abe_file
            
            self.enc_path_label.setText(f"Auto-detected: {os.path.basename(enc_file)}")
            self.abe_path_label.setText(f"Auto-detected: {os.path.basename(abe_file)}")
            
            self.update_decrypt_button()
        else:
            QMessageBox.warning(
                self,
                "ABE File Not Found",
                f"Found {os.path.basename(enc_file)} but matching .abe file not found."
            )
    
    def update_decrypt_button(self):
        """Update decrypt button state"""
        self.decrypt_button.setEnabled(
            self.enc_file is not None and self.abe_file is not None
        )
    
    def clear_all(self):
        """Clear all fields"""
        self.enc_file = None
        self.abe_file = None
        self.enc_path_label.setText("No file selected")
        self.abe_path_label.setText("No file selected")
        self.update_decrypt_button()
    
    def decrypt_file(self):
        """Decrypt the file"""
        if not self.enc_file or not self.abe_file:
            return
        
        if not self.public_key or not self.private_key:
            QMessageBox.critical(
                self,
                "Error",
                "Missing keys. Please restart the application and login again."
            )
            return
        
        # Confirm
        reply = QMessageBox.question(
            self,
            "Confirm Decryption",
            f"Decrypt: {os.path.basename(self.enc_file)}\n\nProceed?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        # Disable UI
        self.set_ui_enabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # Start decryption
        self.decrypt_worker = DecryptWorker(
            self.enc_file,
            self.abe_file,
            self.public_key,
            self.private_key
        )
        self.decrypt_worker.progress.connect(self.progress_bar.setValue)
        self.decrypt_worker.finished.connect(self.on_decrypt_finished)
        self.decrypt_worker.start()
    
    def on_decrypt_finished(self, success, message, output_file):
        """Handle decryption completion"""
        self.set_ui_enabled(True)
        self.progress_bar.setVisible(False)
        
        if success:
            QMessageBox.information(
                self,
                "Success",
                f"{message}\n\nDecrypted file: {output_file}"
            )
            
            # Emit signal
            self.decryption_completed.emit(os.path.basename(self.enc_file), True, message)
            
            # Clear form
            self.clear_all()
        else:
            # Check if access denied
            if "Access Denied" in message:
                QMessageBox.warning(
                    self,
                    "Access Denied",
                    f"{message}\n\nYour Active Directory groups do not satisfy the access policy for this file."
                )
            else:
                QMessageBox.critical(self, "Error", message)
            
            # Emit signal
            self.decryption_completed.emit(os.path.basename(self.enc_file), False, message)
    
    def set_ui_enabled(self, enabled):
        """Enable/disable UI"""
        self.decrypt_button.setEnabled(enabled and self.enc_file and self.abe_file)
