"""Modern dark CCTV VMS stylesheet for PySide6."""

DARK_VMS_QSS = """
QMainWindow, QDialog {
    background-color: #12151c;
    color: #e2e8f0;
    font-family: "Segoe UI", "Tahoma", sans-serif;
    font-size: 13px;
}

QWidget {
    color: #e2e8f0;
}

QMenuBar, QToolBar {
    background-color: #1a1f2b;
    border-bottom: 1px solid #2b3345;
    spacing: 6px;
    padding: 4px 8px;
}

QStatusBar {
    background-color: #161a24;
    border-top: 1px solid #2b3345;
    color: #94a3b8;
}

QTabWidget::pane {
    border: 1px solid #2b3345;
    background-color: #12151c;
}

QTabBar::tab {
    background-color: #1a1f2b;
    color: #94a3b8;
    padding: 8px 18px;
    border: 1px solid #2b3345;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #2563eb;
    color: #ffffff;
    border-color: #2563eb;
}

QTabBar::tab:hover:!selected {
    background-color: #232a3a;
    color: #e2e8f0;
}

QTreeWidget, QTableWidget {
    background-color: #171b26;
    alternate-background-color: #1c2230;
    border: 1px solid #2b3345;
    border-radius: 6px;
    selection-background-color: #1d4ed8;
    selection-color: #ffffff;
    outline: none;
}

QHeaderView::section {
    background-color: #1e2433;
    color: #cbd5e1;
    padding: 6px 8px;
    border: none;
    border-bottom: 1px solid #2b3345;
    font-weight: 600;
}

QPushButton {
    background-color: #232a3a;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #2e384d;
    border-color: #475569;
}

QPushButton:pressed {
    background-color: #1e293b;
}

QPushButton:disabled {
    background-color: #181c26;
    color: #475569;
    border-color: #242b3a;
}

QPushButton#primaryBtn {
    background-color: #2563eb;
    border-color: #3b82f6;
    color: #ffffff;
    font-weight: 600;
}

QPushButton#primaryBtn:hover {
    background-color: #1d4ed8;
}

QPushButton#dangerBtn {
    background-color: #dc2626;
    border-color: #ef4444;
    color: #ffffff;
    font-weight: 600;
}

QPushButton#dangerBtn:hover {
    background-color: #b91c1c;
}

QPushButton#activeGridBtn {
    background-color: #2563eb;
    border-color: #60a5fa;
    color: #ffffff;
    font-weight: 700;
}

QLineEdit, QSpinBox, QComboBox, QDateTimeEdit {
    background-color: #0f131a;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 5px;
    padding: 5px 8px;
}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QDateTimeEdit:focus {
    border-color: #3b82f6;
}

QGroupBox {
    border: 1px solid #2b3345;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 10px;
    font-weight: 600;
    color: #93c5fd;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #2b3345;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #3b82f6;
    width: 14px;
    margin: -4px 0;
    border-radius: 7px;
}

QProgressBar {
    border: 1px solid #2b3345;
    border-radius: 5px;
    text-align: center;
    background-color: #0f131a;
    color: #ffffff;
}

QProgressBar::chunk {
    background-color: #2563eb;
    border-radius: 4px;
}
"""
