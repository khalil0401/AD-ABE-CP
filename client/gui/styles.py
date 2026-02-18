"""
Dark Mode Stylesheet for ABE-CP Application

Modern dark theme with professional color scheme.
"""

# Color Palette
BG_PRIMARY = "#1e1e1e"      # Main background
BG_SECONDARY = "#2d2d2d"    # Secondary background (cards, panels)
BG_TERTIARY = "#3c3c3c"     # Tertiary background (hover states)
BG_INPUT = "#252525"        # Input fields

FG_PRIMARY = "#e0e0e0"      # Primary text
FG_SECONDARY = "#b0b0b0"    # Secondary text
FG_DISABLED = "#707070"     # Disabled text

ACCENT = "#0d7377"          # Primary accent (teal)
ACCENT_HOVER = "#14a1a6"    # Accent hover
ACCENT_LIGHT = "#21b8bd"    # Light accent

SUCCESS = "#4caf50"         # Success green
WARNING = "#ff9800"         # Warning orange
ERROR = "#f44336"           # Error red
INFO = "#2196f3"            # Info blue

BORDER = "#404040"          # Border color
BORDER_FOCUS = ACCENT       # Focused border


def get_stylesheet():
    """Get complete application stylesheet"""
    
    return f"""
    /* Global Application Style */
    QWidget {{
        background-color: {BG_PRIMARY};
        color: {FG_PRIMARY};
        font-family: 'Segoe UI', 'Arial', sans-serif;
        font-size: 10pt;
    }}
    
    /* Main Window */
    QMainWindow {{
        background-color: {BG_PRIMARY};
    }}
    
    /* Tab Widget */
    QTabWidget::pane {{
        border: 1px solid {BORDER};
        background-color: {BG_SECONDARY};
        border-radius: 4px;
    }}
    
    QTabBar::tab {{
        background-color: {BG_TERTIARY};
        color: {FG_SECONDARY};
        padding: 10px 20px;
        margin-right: 2px;
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
        min-width: 100px;
    }}
    
    QTabBar::tab:selected {{
        background-color: {BG_SECONDARY};
        color: {ACCENT_LIGHT};
        border-bottom: 2px solid {ACCENT};
    }}
    
    QTabBar::tab:hover {{
        background-color: {BG_SECONDARY};
        color: {FG_PRIMARY};
    }}
    
    /* Push Buttons */
    QPushButton {{
        background-color: {ACCENT};
        color: white;
        border: none;
        padding: 10px 20px;
        border-radius: 4px;
        font-weight: bold;
        min-width: 100px;
    }}
    
    QPushButton:hover {{
        background-color: {ACCENT_HOVER};
    }}
    
    QPushButton:pressed {{
        background-color: {ACCENT};
    }}
    
    QPushButton:disabled {{
        background-color: {BG_TERTIARY};
        color: {FG_DISABLED};
    }}
    
    QPushButton#dangerButton {{
        background-color: {ERROR};
    }}
    
    QPushButton#dangerButton:hover {{
        background-color: #d32f2f;
    }}
    
    QPushButton#successButton {{
        background-color: {SUCCESS};
    }}
    
    QPushButton#successButton:hover {{
        background-color: #45a049;
    }}
    
    /* Line Edit (Input Fields) */
    QLineEdit {{
        background-color: {BG_INPUT};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: 4px;
        padding: 8px;
    }}
    
    QLineEdit:focus {{
        border: 1px solid {BORDER_FOCUS};
    }}
    
    QLineEdit:disabled {{
        background-color: {BG_TERTIARY};
        color: {FG_DISABLED};
    }}
    
    /* Text Edit */
    QTextEdit, QPlainTextEdit {{
        background-color: {BG_INPUT};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: 4px;
        padding: 8px;
    }}
    
    QTextEdit:focus, QPlainTextEdit:focus {{
        border: 1px solid {BORDER_FOCUS};
    }}
    
    /* Combo Box (Dropdown) */
    QComboBox {{
        background-color: {BG_INPUT};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: 4px;
        padding: 8px;
        min-width: 150px;
    }}
    
    QComboBox:focus {{
        border: 1px solid {BORDER_FOCUS};
    }}
    
    QComboBox::drop-down {{
        border: none;
        width: 30px;
    }}
    
    QComboBox::down-arrow {{
        image: none;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-top: 5px solid {FG_PRIMARY};
        margin-right: 10px;
    }}
    
    QComboBox QAbstractItemView {{
        background-color: {BG_SECONDARY};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
        selection-background-color: {ACCENT};
        selection-color: white;
    }}
    
    /* Table Widget */
    QTableWidget {{
        background-color: {BG_INPUT};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
        gridline-color: {BORDER};
        border-radius: 4px;
    }}
    
    QTableWidget::item {{
        padding: 8px;
    }}
    
    QTableWidget::item:selected {{
        background-color: {ACCENT};
        color: white;
    }}
    
    QHeaderView::section {{
        background-color: {BG_TERTIARY};
        color: {FG_PRIMARY};
        padding: 8px;
        border: none;
        border-bottom: 1px solid {BORDER};
        font-weight: bold;
    }}
    
    /* List Widget */
    QListWidget {{
        background-color: {BG_INPUT};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: 4px;
    }}
    
    QListWidget::item {{
        padding: 8px;
    }}
    
    QListWidget::item:selected {{
        background-color: {ACCENT};
        color: white;
    }}
    
    QListWidget::item:hover {{
        background-color: {BG_TERTIARY};
    }}
    
    /* Progress Bar */
    QProgressBar {{
        background-color: {BG_TERTIARY};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: 4px;
        text-align: center;
        height: 25px;
    }}
    
    QProgressBar::chunk {{
        background-color: {ACCENT};
        border-radius: 3px;
    }}
    
    /* Labels */
    QLabel {{
        color: {FG_PRIMARY};
        background-color: transparent;
    }}
    
    QLabel#titleLabel {{
        font-size: 14pt;
        font-weight: bold;
        color: {ACCENT_LIGHT};
    }}
    
    QLabel#subtitleLabel {{
        font-size: 12pt;
        color: {FG_SECONDARY};
    }}
    
    QLabel#errorLabel {{
        color: {ERROR};
        font-weight: bold;
    }}
    
    QLabel#successLabel {{
        color: {SUCCESS};
        font-weight: bold;
    }}
    
    QLabel#warningLabel {{
        color: {WARNING};
        font-weight: bold;
    }}
    
    /* Group Box */
    QGroupBox {{
        border: 1px solid {BORDER};
        border-radius: 4px;
        margin-top: 10px;
        padding-top: 10px;
        font-weight: bold;
    }}
    
    QGroupBox::title {{
        color: {ACCENT_LIGHT};
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 5px;
    }}
    
    /* Scroll Bar */
    QScrollBar:vertical {{
        background-color: {BG_SECONDARY};
        width: 12px;
        border-radius: 6px;
    }}
    
    QScrollBar::handle:vertical {{
        background-color: {BG_TERTIARY};
        border-radius: 6px;
        min-height: 20px;
    }}
    
    QScrollBar::handle:vertical:hover {{
        background-color: {BORDER};
    }}
    
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    
    QScrollBar:horizontal {{
        background-color: {BG_SECONDARY};
        height: 12px;
        border-radius: 6px;
    }}
    
    QScrollBar::handle:horizontal {{
        background-color: {BG_TERTIARY};
        border-radius: 6px;
        min-width: 20px;
    }}
    
    QScrollBar::handle:horizontal:hover {{
        background-color: {BORDER};
    }}
    
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}
    
    /* Menu Bar */
    QMenuBar {{
        background-color: {BG_SECONDARY};
        color: {FG_PRIMARY};
        border-bottom: 1px solid {BORDER};
    }}
    
    QMenuBar::item {{
        padding: 8px 12px;
        background-color: transparent;
    }}
    
    QMenuBar::item:selected {{
        background-color: {BG_TERTIARY};
    }}
    
    /* Menu */
    QMenu {{
        background-color: {BG_SECONDARY};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
    }}
    
    QMenu::item {{
        padding: 8px 25px;
    }}
    
    QMenu::item:selected {{
        background-color: {ACCENT};
        color: white;
    }}
    
    /* Status Bar */
    QStatusBar {{
        background-color: {BG_SECONDARY};
        color: {FG_SECONDARY};
        border-top: 1px solid {BORDER};
    }}
    
    /* Check Box */
    QCheckBox {{
        color: {FG_PRIMARY};
        spacing: 8px;
    }}
    
    QCheckBox::indicator {{
        width: 18px;
        height: 18px;
        border: 1px solid {BORDER};
        border-radius: 3px;
        background-color: {BG_INPUT};
    }}
    
    QCheckBox::indicator:checked {{
        background-color: {ACCENT};
        border-color: {ACCENT};
    }}
    
    /* Radio Button */
    QRadioButton {{
        color: {FG_PRIMARY};
        spacing: 8px;
    }}
    
    QRadioButton::indicator {{
        width: 18px;
        height: 18px;
        border: 1px solid {BORDER};
        border-radius: 9px;
        background-color: {BG_INPUT};
    }}
    
    QRadioButton::indicator:checked {{
        background-color: {ACCENT};
        border-color: {ACCENT};
    }}
    
    /* Spin Box */
    QSpinBox {{
        background-color: {BG_INPUT};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: 4px;
        padding: 5px;
    }}
    
    /* Tool Tip */
    QToolTip {{
        background-color: {BG_TERTIARY};
        color: {FG_PRIMARY};
        border: 1px solid {BORDER};
        padding: 5px;
        border-radius: 3px;
    }}
    """


# Color constants for programmatic use
COLORS = {
    'bg_primary': BG_PRIMARY,
    'bg_secondary': BG_SECONDARY,
    'bg_tertiary': BG_TERTIARY,
    'bg_input': BG_INPUT,
    'fg_primary': FG_PRIMARY,
    'fg_secondary': FG_SECONDARY,
    'fg_disabled': FG_DISABLED,
    'accent': ACCENT,
    'accent_hover': ACCENT_HOVER,
    'accent_light': ACCENT_LIGHT,
    'success': SUCCESS,
    'warning': WARNING,
    'error': ERROR,
    'info': INFO,
    'border': BORDER,
}
