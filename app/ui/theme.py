"""Application-wide QSS theme — warm off-white, card-based, high contrast."""

COLORS = {
    "bg": "#f7f6f2",
    "surface": "#ffffff",
    "surface2": "#f0ede6",
    "border": "#e4e0d8",
    "text": "#1a1814",
    "text2": "#6b665c",
    "text3": "#9e998f",
    "green": "#2d6a4f",
    "green_bg": "#d8f3dc",
    "amber": "#92400e",
    "amber_bg": "#fef3c7",
    "red": "#991b1b",
    "red_bg": "#fee2e2",
    "blue": "#1e3a8a",
    "blue_bg": "#dbeafe",
    "accent": "#1a1814",
}

STATUS_COLORS = {
    # item statuses
    "logged": ("blue", "blue_bg"),
    "claimed_pending": ("amber", "amber_bg"),
    "returned": ("green", "green_bg"),
    "unclaimed_archived": ("text2", "surface2"),
    # claim statuses
    "pending": ("amber", "amber_bg"),
    "verified": ("blue", "blue_bg"),
    "rejected": ("red", "red_bg"),
}


def status_colors(status: str) -> tuple[str, str]:
    fg_key, bg_key = STATUS_COLORS.get(status, ("text2", "surface2"))
    return COLORS[fg_key], COLORS[bg_key]


STYLESHEET = f"""
* {{
    font-family: 'Segoe UI', 'DM Sans', sans-serif;
    font-size: 13px;
    color: {COLORS['text']};
}}
QMainWindow, QDialog {{
    background: {COLORS['bg']};
}}
QLabel {{ background: transparent; }}
QLabel[class="h1"] {{ font-size: 22px; font-weight: 700; }}
QLabel[class="h2"] {{ font-size: 15px; font-weight: 600; }}
QLabel[class="muted"] {{ color: {COLORS['text2']}; }}
QLabel[class="stat-value"] {{ font-size: 30px; font-weight: 700; }}
QLabel[class="stat-label"] {{ color: {COLORS['text2']}; font-size: 12px; letter-spacing: 0.5px; }}

QFrame[class="card"] {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
}}
QFrame[class="banner-warn"] {{
    background: {COLORS['amber_bg']};
    border: 1px solid {COLORS['amber']};
    border-radius: 8px;
}}

QPushButton {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 7px;
    padding: 7px 16px;
    font-weight: 600;
}}
QPushButton:hover {{ background: {COLORS['surface2']}; }}
QPushButton:disabled {{ color: {COLORS['text3']}; background: {COLORS['bg']}; }}
QPushButton[class="primary"] {{
    background: {COLORS['accent']};
    color: #ffffff;
    border: 1px solid {COLORS['accent']};
}}
QPushButton[class="primary"]:hover {{ background: #33302a; }}
QPushButton[class="primary"]:disabled {{ background: {COLORS['text3']}; border-color: {COLORS['text3']}; color: #ffffff; }}
QPushButton[class="success"] {{ background: {COLORS['green']}; color: white; border-color: {COLORS['green']}; }}
QPushButton[class="success"]:hover {{ background: #3a7d5e; }}
QPushButton[class="danger"] {{ background: {COLORS['surface']}; color: {COLORS['red']}; border-color: {COLORS['red_bg']}; }}
QPushButton[class="danger"]:hover {{ background: {COLORS['red_bg']}; }}

QLineEdit, QComboBox, QDateEdit, QSpinBox, QTextEdit, QPlainTextEdit {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 7px;
    padding: 6px 10px;
    selection-background-color: {COLORS['blue_bg']};
    selection-color: {COLORS['text']};
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QTextEdit:focus {{
    border: 1px solid {COLORS['text2']};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    selection-background-color: {COLORS['surface2']};
    selection-color: {COLORS['text']};
    outline: none;
}}

QTableView {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    gridline-color: transparent;
    alternate-background-color: {COLORS['bg']};
    selection-background-color: {COLORS['surface2']};
    selection-color: {COLORS['text']};
}}
QTableView::item {{ padding: 6px; border-bottom: 1px solid {COLORS['border']}; }}
QHeaderView::section {{
    background: {COLORS['surface']};
    color: {COLORS['text2']};
    border: none;
    border-bottom: 2px solid {COLORS['border']};
    padding: 8px 10px;
    font-weight: 600;
    font-size: 12px;
}}
QTableCornerButton::section {{ background: {COLORS['surface']}; border: none; }}

QTabWidget::pane {{ border: none; background: transparent; }}
QTabBar::tab {{
    background: transparent;
    color: {COLORS['text2']};
    padding: 10px 20px;
    border: none;
    border-bottom: 2px solid transparent;
    font-weight: 600;
}}
QTabBar::tab:selected {{ color: {COLORS['text']}; border-bottom: 2px solid {COLORS['text']}; }}
QTabBar::tab:hover {{ color: {COLORS['text']}; }}

QStatusBar {{
    background: {COLORS['surface']};
    border-top: 1px solid {COLORS['border']};
    color: {COLORS['text2']};
}}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {COLORS['border']}; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {COLORS['text3']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {COLORS['border']}; border-radius: 5px; min-width: 30px; }}

QListWidget {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 4px;
}}
QListWidget::item {{ padding: 7px 10px; border-radius: 6px; }}
QListWidget::item:selected {{ background: {COLORS['surface2']}; color: {COLORS['text']}; }}

QMessageBox {{ background: {COLORS['surface']}; }}
QToolTip {{
    background: {COLORS['text']};
    color: #ffffff;
    border: none;
    padding: 5px 8px;
}}
"""
