from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QFont, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QWidget
from behzad.core.resources import asset
from behzad.core.menu import fa_number
from behzad import __version__

class StartupSplash(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint)
        self.setFixedSize(560,320)
        self.logo=QSvgRenderer(str(asset('logo.svg')),self)
        self.phase=0; self.status='در حال آماده‌سازی'; self.progress=15
        self.timer=QTimer(self); self.timer.setInterval(33); self.timer.timeout.connect(self.animate); self.timer.start()
    def animate(self):
        self.phase=(self.phase+3)%360; self.update()
    def stage(self,text,progress):
        self.status=text; self.progress=progress; self.update()
    def closeEvent(self,event):
        self.timer.stop(); super().closeEvent(event)
    def paintEvent(self,event):
        p=QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            g=QLinearGradient(0,0,560,320);g.setColorAt(0,QColor('#172743'));g.setColorAt(1,QColor('#35275c'));p.fillRect(self.rect(),g)
            p.setPen(QPen(QColor('#84e9cb'),3));p.drawArc(QRectF(213,23,134,134),self.phase*16,100*16)
            self.logo.render(p,QRectF(226,36,108,108))
            p.setPen(QColor('#fff7e2'));p.setFont(QFont('Tahoma',20,QFont.Weight.Bold));p.drawText(QRectF(10,166,540,40),Qt.AlignmentFlag.AlignCenter,'مجموعه بازی‌های بهزاد')
            p.setFont(QFont('Tahoma',11));p.setPen(QColor('#c7d7ef'));p.drawText(QRectF(10,209,540,26),Qt.AlignmentFlag.AlignCenter,self.status)
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#4a506c'));p.drawRoundedRect(QRectF(54,251,452,9),4,4);p.setBrush(QColor('#84e9cb'));p.drawRoundedRect(QRectF(54,251,452*self.progress/100,9),4,4)
            p.setPen(QColor('#c7d7ef'));p.drawText(QRectF(10,275,540,28),Qt.AlignmentFlag.AlignCenter,'نسخه '+fa_number(__version__))
        finally:p.end()
