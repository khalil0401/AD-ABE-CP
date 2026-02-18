"""
Encryption Tab - File encryption interface with policy builder
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                              QPushButton, QLineEdit, QTextEdit, QFileDialog,
                              QGroupBox, QComboBox, QMessageBox, QProgressBar)
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtGui import QDragEnterEvent, QDropEvent
import os
import sys
from pathlib import Path
import logging

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from client.core.crypto_engine import EncryptionEngine
from client.core.policy_validator import PolicyValidator

logger = logging.getLogger(__name__)


class EncryptWorker(QThread):
    """Background encryption thread"""
    
    progress = pyqtSignal(int)
    finished = pyqtSignal(bool, str, dict)  # success, message, result
    
    def __init__(self, input_file, policy, public_key):
        super().__init__()
        self.input_file = input_file
        self.policy = policy
        self.public_key = public_key
    
    def run(self):
        try:
            self.progress.emit(25)
            
            engine = EncryptionEngine()
            
            self.progress.emit(50)
            
            result = engine.encrypt_file(self.input_file, self.policy, self.public_key)
            
            self.progress.emit(100)
            
            self.finished.emit(True, "Encryption successful!", result)
            
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            self.finished.emit(False, f"Encryption failed: {str(e)}", {})


class EncryptTab(QWidget):
    """Encryption interface tab"""
    
    # Signals
    encryption_completed = pyqtSignal(str, str, dict)  # filename, policy, result
    
    def __init__(self, user_groups, public_key, parent=None):
        super().__init__(parent)
        
        self.user_groups = user_groups
        self.public_key = public_key
        self.selected_file = None
        self.encrypt_worker = None
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface"""
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # Title
        title = QLabel("Encrypt File")
        title.setObjectName("titleLabel")
        layout.addWidget(title)
        
        # File selection group
        file_group = QGroupBox("Select File")
        file_layout = QVBoxLayout()
        
        # Drag & drop area
        self.drop_label = QLabel("Drag & drop file here\nor click Browse")
        self.drop_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_label.setMinimumHeight(100)
        self.drop_label.setStyleSheet("""
            QLabel {
                border: 2px dashed #0d7377;
                border-radius: 8px;
                background-color: #252525;
                font-size: 11pt;
                color: #b0b0b0;
            }
        """)
        file_layout.addWidget(self.drop_label)
        
        # File path display
        file_path_layout = QHBoxLayout()
        self.file_path_label = QLabel("No file selected")
        self.file_path_label.setWordWrap(True)
        file_path_layout.addWidget(self.file_path_label, 1)
        
        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(self.browse_file)
        file_path_layout.addWidget(browse_button)
        
        file_layout.addLayout(file_path_layout)
        
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        # Policy group
        policy_group = QGroupBox("Access Policy")
        policy_layout = QVBoxLayout()
        
        # Policy builder
        builder_layout = QHBoxLayout()
        builder_layout.addWidget(QLabel("Quick Build:"))
        
        self.group_combo = QComboBox()
        self.group_combo.addItem("-- Select Group --")
        for group in sorted(self.user_groups):
            self.group_combo.addItem(group)
        builder_layout.addWidget(self.group_combo)
        
        and_button = QPushButton("AND")
        and_button.clicked.connect(lambda: self.add_to_policy(" AND "))
        builder_layout.addWidget(and_button)
        
        or_button = QPushButton("OR")
        or_button.clicked.connect(lambda: self.add_to_policy(" OR "))
        builder_layout.addWidget(or_button)
        
        add_group_button = QPushButton("Add Group")
        add_group_button.clicked.connect(self.add_group_to_policy)
        builder_layout.addWidget(add_group_button)
        
        builder_layout.addStretch()
        policy_layout.addLayout(builder_layout)
        
        # Policy text edit
        self.policy_input = QTextEdit()
        self.policy_input.setPlaceholderText("Enter access policy (e.g., IT_ADMIN AND FINANCE)\n\nOr use Quick Build above")
        self.policy_input.setMaximumHeight(100)
        self.policy_input.textChanged.connect(self.validate_policy)
        policy_layout.addWidget(self.policy_input)
        
        # Validation feedback
        self.policy_feedback = QLabel("")
        self.policy_feedback.setWordWrap(True)
        policy_layout.addWidget(self.policy_feedback)
        
        policy_group.setLayout(policy_layout)
        layout.addWidget(policy_group)
        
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
        
        self.encrypt_button = QPushButton("Encrypt File")
        self.encrypt_button.setObjectName("successButton")
        self.encrypt_button.clicked.connect(self.encrypt_file)
        self.encrypt_button.setEnabled(False)
        button_layout.addWidget(self.encrypt_button)
        
        layout.addLayout(button_layout)
        
        layout.addStretch()
        
        self.setLayout(layout)
        
        # Enable drag & drop
        self.setAcceptDrops(True)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """Handle file drop"""
        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            if os.path.isfile(file_path):
                self.set_file(file_path)
    
    def browse_file(self):
        """Browse for file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select File to Encrypt",
            "",
            "All Files (*.*)"
        )
        
        if file_path:
            self.set_file(file_path)
    
    def set_file(self, file_path):
        """Set selected file"""
        self.selected_file = file_path
        self.file_path_label.setText(f"Selected: {os.path.basename(file_path)}")
        self.drop_label.setText(f"✓ {os.path.basename(file_path)}")
        self.update_encrypt_button()
    
    def add_group_to_policy(self):
        """Add selected group to policy"""
        group = self.group_combo.currentText()
        if group and group != "-- Select Group --":
            current = self.policy_input.toPlainText().strip()
            if current:
                self.policy_input.setPlainText(current + " " + group)
            else:
                self.policy_input.setPlainText(group)
    
    def add_to_policy(self, text):
        """Add text to policy"""
        current = self.policy_input.toPlainText().strip()
        if current:
            self.policy_input.setPlainText(current + text)
    
    def validate_policy(self):
        """Validate policy syntax"""
        policy = self.policy_input.toPlainText().strip()
        
        if not policy:
            self.policy_feedback.setText("")
            self.update_encrypt_button()
            return
        
        validator = PolicyValidator(self.user_groups)
        valid, error = validator.validate(policy)
        
        if valid:
            self.policy_feedback.setText("✓ Policy valid")
            self.policy_feedback.setObjectName("successLabel")
        else:
            self.policy_feedback.setText(f"✗ {error}")
            self.policy_feedback.setObjectName("errorLabel")
        
        # Refresh stylesheet
        self.policy_feedback.setStyleSheet("")
        self.policy_feedback.style().unpolish(self.policy_feedback)
        self.policy_feedback.style().polish(self.policy_feedback)
        
        self.update_encrypt_button()
    
    def update_encrypt_button(self):
        """Update encrypt button state"""
        policy = self.policy_input.toPlainText().strip()
        
        if not policy or not self.selected_file:
            self.encrypt_button.setEnabled(False)
            return
        
        validator = PolicyValidator(self.user_groups)
        valid, _ = validator.validate(policy)
        
        self.encrypt_button.setEnabled(valid)
    
    def clear_all(self):
        """Clear all fields"""
        self.selected_file = None
        self.file_path_label.setText("No file selected")
        self.drop_label.setText("Drag & drop file here\nor click Browse")
        self.policy_input.clear()
        self.policy_feedback.setText("")
        self.group_combo.setCurrentIndex(0)
        self.update_encrypt_button()
    
    def encrypt_file(self):
        """Encrypt the file"""
        if not self.selected_file or not self.public_key:
            return
        
        policy = self.policy_input.toPlainText().strip()
        
        # Confirm
        reply = QMessageBox.question(
            self,
            "Confirm Encryption",
            f"Encrypt: {os.path.basename(self.selected_file)}\n\nPolicy: {policy}\n\nProceed?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        # Disable UI
        self.set_ui_enabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # Start encryption
        self.encrypt_worker = EncryptWorker(self.selected_file, policy, self.public_key)
        self.encrypt_worker.progress.connect(self.progress_bar.setValue)
        self.encrypt_worker.finished.connect(self.on_encrypt_finished)
        self.encrypt_worker.start()
    
    def on_encrypt_finished(self, success, message, result):
        """Handle encryption completion"""
        self.set_ui_enabled(True)
        self.progress_bar.setVisible(False)
        
        if success:
            QMessageBox.information(
                self,
                "Success",
                f"{message}\n\nEncrypted file: {result.get('encrypted_file', '')}\n" +
                f"ABE file: {result.get('abe_file', '')}"
            )
            
            # Emit signal
            policy = self.policy_input.toPlainText().strip()
            self.encryption_completed.emit(os.path.basename(self.selected_file), policy, result)
            
            # Clear form
            self.clear_all()
        else:
            QMessageBox.critical(self, "Error", message)
    
    def set_ui_enabled(self, enabled):
        """Enable/disable UI"""
        self.encrypt_button.setEnabled(enabled)
        self.policy_input.setEnabled(enabled)
        self.group_combo.setEnabled(enabled)
