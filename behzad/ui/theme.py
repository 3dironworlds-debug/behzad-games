STYLE = '''
QWidget { color: #f1f5ff; font-size: 15px; background: transparent; }
QMainWindow, QWidget#root { background: #101629; }
QFrame#sidebar { background: #192139; border: 1px solid #2b3654; border-radius: 22px; }
QFrame#hero { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #202d54,stop:.55 #293359,stop:1 #36295e); border: 1px solid #4a517c; border-radius: 22px; }
QFrame#tile { background: #1a243d; border: 1px solid #2e3b59; border-radius: 16px; }
QFrame#tile[active="true"] { background: #24314d; border: 1px solid #8195dd; }
QLabel { background: transparent; }
QLabel#heading { font-size: 27px; font-weight: bold; color: #ffffff; }
QLabel#heroTitle { font-size: 30px; font-weight: bold; color: #ffffff; }
QLabel#sub { font-size: 13px; color: #b6c4df; }
QLabel#gameTitle { font-size: 18px; font-weight: bold; }
QLabel#section { font-size: 20px; font-weight: bold; }
QLabel#tag { font-size: 12px; color: #d3ddf8; }
QPushButton { background: #283756; border: 1px solid #45577d; border-radius: 11px; padding: 10px 14px; font-weight: bold; color: #f4f7ff; min-height: 20px; }
QPushButton:hover { background: #3a4d76; border-color: #9ab0fc; }
QPushButton:pressed { background: #1c2945; }
QPushButton:focus { border: 2px solid #c6d6ff; padding: 9px 13px; }
QPushButton:checked { background: #3d4074; border-color: #9c9bff; }
QPushButton#primary { background: #a7efba; color: #123523; border: 1px solid #c8ffda; }
QPushButton#primary:hover { background: #d0ffdd; }
QPushButton#secondary { background: #46417b; border-color: #8076be; }
QPushButton#secondary:hover { background: #625a9e; }
QPushButton#nav { text-align: right; padding: 13px; }
QPushButton#nav:checked { background: #45417d; border-color: #a29bff; }
QPushButton#nav:focus { padding: 12px; }
QPushButton#cardAction { background: #263552; padding: 7px 10px; font-size: 13px; }
QPushButton#cardAction:focus { padding: 6px 9px; }
QPushButton:disabled, QPushButton#primary:disabled, QPushButton#secondary:disabled { background: #27324a; color: #aab8d2; border-color: #45516a; }
QComboBox, QLineEdit { background: #111a2e; color: #f0f5ff; border: 1px solid #53688b; border-radius: 10px; padding: 10px; }
QComboBox QAbstractItemView { background: #223451; color: #eff5ff; selection-background-color: #476b95; }
QLineEdit:focus, QComboBox:focus { border-color: #b8c5ff; }
QCheckBox { spacing: 9px; }
QSlider::groove:horizontal { background: #394968; height: 6px; border-radius: 3px; }
QSlider::handle:horizontal { background: #a7efba; width: 18px; margin: -6px 0; border-radius: 9px; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { width: 9px; background: #151e32; }
QScrollBar::handle:vertical { background: #526687; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QToolTip { color: #f1f5ff; background: #24334e; border: 1px solid #6d82ad; padding: 5px; }
QMessageBox { background: #192139; }
'''

STYLE += '''
QFrame#sidebar { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #253052,stop:1 #141e32); }
QPushButton#primary { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #d0ffdd,stop:1 #82d9ac); color:#102f26; }
QDialog { background: #101629; }
'''
