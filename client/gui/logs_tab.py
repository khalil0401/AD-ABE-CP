"""
Logs Tab - Audit log viewer
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                              QPushButton, QTableWidget, QTableWidgetItem,
                              QGroupBox, QComboBox, QSpinBox, QFileDialog,
                              QMessageBox, QHeaderView)
from PyQt6.QtCore import Qt
import sys
import os
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from client.core.audit_logger import AuditLogger


class LogsTab(QWidget):
    """Audit logs viewer tab"""
    
    def __init__(self, audit_logger: AuditLogger, parent=None):
        super().__init__(parent)
        
        self.audit_logger = audit_logger
        self.init_ui()
        self.load_logs()
    
    def init_ui(self):
        """Initialize user interface"""
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Title
        title = QLabel("Audit Logs")
        title.setObjectName("titleLabel")
        layout.addWidget(title)
        
        # Filter controls
        filter_group = QGroupBox("Filters")
        filter_layout = QHBoxLayout()
        
        filter_layout.addWidget(QLabel("Event Type:"))
        self.event_type_combo = QComboBox()
        self.event_type_combo.addItems([
            "All Events",
            "LOGIN",
            "ENCRYPT",
            "DECRYPT",
            "ACCESS_DENIED"
        ])
        self.event_type_combo.currentTextChanged.connect(self.load_logs)
        filter_layout.addWidget(self.event_type_combo)
        
        filter_layout.addWidget(QLabel("Limit:"))
        self.limit_spin = QSpinBox()
        self.limit_spin.setMinimum(10)
        self.limit_spin.setMaximum(1000)
        self.limit_spin.setValue(100)
        self.limit_spin.setSingleStep(10)
        self.limit_spin.valueChanged.connect(self.load_logs)
        filter_layout.addWidget(self.limit_spin)
        
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.load_logs)
        filter_layout.addWidget(refresh_button)
        
        filter_layout.addStretch()
        
        filter_group.setLayout(filter_layout)
        layout.addWidget(filter_group)
        
        # Stats
        self.stats_label = QLabel("")
        layout.addWidget(self.stats_label)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "ID", "Timestamp", "Event", "Username", "Filename", "Status", "Details"
        ])
        
        # Configure table
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        
        layout.addWidget(self.table)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        export_button = QPushButton("Export to CSV")
        export_button.clicked.connect(self.export_csv)
        button_layout.addWidget(export_button)
        
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def load_logs(self):
        """Load logs into table"""
        # Get filter
        event_type = self.event_type_combo.currentText()
        if event_type == "All Events":
            event_type = None
        
        limit = self.limit_spin.value()
        
        # Fetch logs
        logs = self.audit_logger.get_logs(limit=limit, event_type=event_type)
        
        # Update stats
        self.stats_label.setText(f"Showing {len(logs)} log entries")
        
        # Clear table
        self.table.setRowCount(0)
        
        # Populate table
        for log in logs:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            # Add items
            self.table.setItem(row, 0, QTableWidgetItem(str(log.get('id', ''))))
            
            # Format timestamp
            timestamp = log.get('timestamp', '')
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp)
                    timestamp = dt.strftime('%Y-%m-%d %H:%M:%S')
                except:
                    pass
            self.table.setItem(row, 1, QTableWidgetItem(timestamp))
            
            self.table.setItem(row, 2, QTableWidgetItem(log.get('event_type', '')))
            self.table.setItem(row, 3, QTableWidgetItem(log.get('username', '')))
            self.table.setItem(row, 4, QTableWidgetItem(log.get('filename', '')))
            
            # Status with color
            status = log.get('status', '')
            status_item = QTableWidgetItem(status)
            
            if status == 'SUCCESS':
                status_item.setForeground(Qt.GlobalColor.green)
            elif status == 'FAILED' or status == 'ACCESS_DENIED':
                status_item.setForeground(Qt.GlobalColor.red)
            
            self.table.setItem(row, 5, status_item)
            
            self.table.setItem(row, 6, QTableWidgetItem(log.get('details', '')))
    
    def export_csv(self):
        """Export logs to CSV"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Audit Logs",
            f"audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "CSV Files (*.csv)"
        )
        
        if file_path:
            try:
                self.audit_logger.export_csv(file_path, limit=self.limit_spin.value())
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Audit logs exported to:\n{file_path}"
                )
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Export Failed",
                    f"Failed to export logs:\n{str(e)}"
                )
