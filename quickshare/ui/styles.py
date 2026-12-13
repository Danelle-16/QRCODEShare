"""Qt stylesheet (QSS) themes for QuickShare QR.

Provides dark and light theme stylesheets for the PySide6 UI,
with consistent color palettes and component-specific styles.
"""

from __future__ import annotations

from core.models import Theme


# Color palette
COLORS = {
    "dark": {
        "bg_primary": "#0a0a1a",
        "bg_secondary": "#12122a",
        "bg_card": "#1a1a3e",
        "bg_input": "#14142e",
        "border": "#2a2a5a",
        "border_focus": "#6c63ff",
        "text_primary": "#f0f0f5",
        "text_secondary": "#9b9bc0",
        "accent": "#6c63ff",
        "accent_hover": "#7b73ff",
        "accent_pressed": "#5b53ef",
        "success": "#22c55e",
        "error": "#ef4444",
        "warning": "#f59e0b",
    },
    "light": {
        "bg_primary": "#f0f0f8",
        "bg_secondary": "#e8e8f0",
        "bg_card": "#ffffff",
        "bg_input": "#f5f5fa",
        "border": "#d0d0e0",
        "border_focus": "#6c63ff",
        "text_primary": "#1a1a2e",
        "text_secondary": "#6b6b8a",
        "accent": "#6c63ff",
        "accent_hover": "#5b53ef",
        "accent_pressed": "#4a43df",
        "success": "#16a34a",
        "error": "#dc2626",
        "warning": "#d97706",
    },
}


def get_stylesheet(theme: Theme = Theme.DARK) -> str:
    """Generate the complete QSS stylesheet for the given theme.
    
    Args:
        theme: The theme to generate styles for.
        
    Returns:
        A complete Qt stylesheet string.
    """
    c = COLORS[theme.value]
    return f"""
    /* ===== Global ===== */
    QMainWindow {{
        background-color: {c['bg_primary']};
    }}
    QWidget {{
        font-family: 'Inter', 'Segoe UI', 'Roboto', sans-serif;
        font-size: 14px;
        color: {c['text_primary']};
    }}
    QWidget#centralWidget {{
        background-color: {c['bg_primary']};
    }}

    /* ===== Sidebar ===== */
    QWidget#sidebar {{
        background-color: {c['bg_secondary']};
        border-right: 1px solid {c['border']};
    }}
    QPushButton#navButton {{
        background: transparent;
        border: none;
        border-radius: 10px;
        padding: 12px 16px;
        color: {c['text_secondary']};
        text-align: left;
        font-size: 14px;
        font-weight: 500;
    }}
    QPushButton#navButton:hover {{
        background-color: rgba(108, 99, 255, 0.1);
        color: {c['text_primary']};
    }}
    QPushButton#navButton:checked {{
        background-color: rgba(108, 99, 255, 0.15);
        color: {c['accent']};
        font-weight: 600;
    }}

    /* ===== Cards ===== */
    QFrame#card {{
        background-color: {c['bg_card']};
        border: 1px solid {c['border']};
        border-radius: 16px;
        padding: 24px;
    }}

    /* ===== Labels ===== */
    QLabel#titleLabel {{
        font-size: 22px;
        font-weight: 700;
        color: {c['text_primary']};
        letter-spacing: -0.5px;
    }}
    QLabel#subtitleLabel {{
        font-size: 13px;
        color: {c['text_secondary']};
        font-weight: 400;
    }}
    QLabel#accentLabel {{
        color: {c['accent']};
        font-weight: 600;
    }}
    QLabel#errorLabel {{
        color: {c['error']};
        font-size: 12px;
    }}

    /* ===== Buttons ===== */
    QPushButton#primaryButton {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {c['accent']}, stop:1 #8b5cf6);
        border: none;
        border-radius: 12px;
        padding: 14px 28px;
        color: white;
        font-size: 15px;
        font-weight: 600;
        min-height: 48px;
    }}
    QPushButton#primaryButton:hover {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {c['accent_hover']}, stop:1 #9b7cf6);
    }}
    QPushButton#primaryButton:pressed {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {c['accent_pressed']}, stop:1 #7b5ce6);
    }}
    QPushButton#primaryButton:disabled {{
        background: {c['bg_card']};
        color: {c['text_secondary']};
    }}
    QPushButton#secondaryButton {{
        background: transparent;
        border: 1px solid {c['border']};
        border-radius: 12px;
        padding: 12px 24px;
        color: {c['text_primary']};
        font-size: 14px;
        font-weight: 500;
        min-height: 44px;
    }}
    QPushButton#secondaryButton:hover {{
        border-color: {c['accent']};
        color: {c['accent']};
    }}
    QPushButton#dangerButton {{
        background: {c['error']};
        border: none;
        border-radius: 12px;
        padding: 14px 28px;
        color: white;
        font-size: 15px;
        font-weight: 600;
        min-height: 48px;
    }}
    QPushButton#dangerButton:hover {{
        background: #dc2626;
    }}

    /* ===== Inputs ===== */
    QLineEdit {{
        background-color: {c['bg_input']};
        border: 1px solid {c['border']};
        border-radius: 10px;
        padding: 12px 16px;
        color: {c['text_primary']};
        font-size: 14px;
        selection-background-color: {c['accent']};
    }}
    QLineEdit:focus {{
        border-color: {c['accent']};
    }}
    QSpinBox {{
        background-color: {c['bg_input']};
        border: 1px solid {c['border']};
        border-radius: 10px;
        padding: 10px 14px;
        color: {c['text_primary']};
    }}
    QSpinBox:focus {{
        border-color: {c['accent']};
    }}

    /* ===== Combo Box ===== */
    QComboBox {{
        background-color: {c['bg_input']};
        border: 1px solid {c['border']};
        border-radius: 10px;
        padding: 10px 14px;
        color: {c['text_primary']};
    }}
    QComboBox:focus {{
        border-color: {c['accent']};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 30px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {c['bg_card']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        color: {c['text_primary']};
        selection-background-color: rgba(108, 99, 255, 0.2);
    }}

    /* ===== Toggle Switch ===== */
    QCheckBox {{
        spacing: 10px;
        color: {c['text_primary']};
        font-size: 14px;
    }}
    QCheckBox::indicator {{
        width: 44px;
        height: 24px;
        border-radius: 12px;
        background-color: {c['bg_input']};
        border: 1px solid {c['border']};
    }}
    QCheckBox::indicator:checked {{
        background-color: {c['accent']};
        border-color: {c['accent']};
    }}

    /* ===== Progress Bar ===== */
    QProgressBar {{
        background-color: {c['bg_input']};
        border: none;
        border-radius: 4px;
        height: 8px;
        text-align: center;
    }}
    QProgressBar::chunk {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {c['accent']}, stop:1 #8b5cf6);
        border-radius: 4px;
    }}

    /* ===== Scroll Area ===== */
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollBar:vertical {{
        width: 6px;
        background: transparent;
        border-radius: 3px;
    }}
    QScrollBar::handle:vertical {{
        background: {c['border']};
        border-radius: 3px;
        min-height: 30px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """
