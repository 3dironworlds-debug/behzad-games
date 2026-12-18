from PySide6.QtCore import Qt, QTimer, QRectF, QRect, QElapsedTimer
from PySide6.QtGui import QPainter,QPixmap,QColor
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QPushButton,QSlider,QFrame
from behzad.core.animation import load_atlas,AnimationPlayer
from behzad.core.registry import GAMES
from behzad.core.resources import asset
LABELS={'archery':'کماندار','fireice':'قهرمان','volley':'بازیکن','bubbles':'حباب‌پران','kitchen':'آشپز','treasure':'کاوشگر','race':'ماشین','spark':'درخشش','boost':'توربو','item':'آیتم','air':'هواپیما','spark':'درخشش','boost':'توربو','item':'آیتم','tank':'تانک','runner':'ماجراجو','jumper':'پرشگر','cat':'گربه','mouse':'موش','paddle':'راکت','tile':'کاشی واژه','idle':'آماده','move':'حرکت','act':'کنش ویژه','brick':'دیوار','shield':'سپر','gem':'جواهر','bomb':'بمب','crate':'جعبه','platform':'سکو','cheese':'پنیر','ball':'توپ','flower':'گل','burst':'جلوه درخشش','1':'۱','2':'۲','3':'۳','4':'۴'}
from behzad.core.expansion import ACTIVE
LABELS.update({r[0]:r[1] for r in ACTIVE})
class SpriteView(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent); self.setMinimumHeight(220); self.player=None; self.pixmaps={}; self.clock=QElapsedTimer();self.timer=QTimer(self);self.timer.setInterval(16);self.timer.timeout.connect(self.tick)
    def set_clip(self,game,clip):
        atlas=load_atlas(game)
        if game not in self.pixmaps:
            pix=QPixmap(str(atlas.image));
            if pix.isNull(): raise RuntimeError('بارگذاری تصویر ناموفق بود')
            self.pixmaps[game]=pix
        self.pix=self.pixmaps[game];self.player=AnimationPlayer(atlas,clip);self.clock.start();self.update()
    def showEvent(self,event):
        super().showEvent(event);self.clock.start();self.timer.start()
    def hideEvent(self,event):
        self.timer.stop();super().hideEvent(event)
    def tick(self):
        dt=min(self.clock.restart()/1000,.25)
        if self.player:self.player.advance(dt);self.update()
    def paintEvent(self,event):
        painter=QPainter(self)
        try:
            painter.fillRect(self.rect(),QColor('#111b31'));painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.setPen(QColor('#22324c'))
            for x in range(0,self.width(),32):painter.drawLine(x,0,x,self.height())
            for y in range(0,self.height(),32):painter.drawLine(0,y,self.width(),y)
            if self.player:
                x,y,w,h=self.player.frame.rect; s=min(self.width()/w,self.height()/h)*.82;dw,dh=w*s,h*s
                painter.drawPixmap(QRectF((self.width()-dw)/2,(self.height()-dh)/2,dw,dh),self.pix,QRectF(x,y,w,h))
        finally:painter.end()
class Studio(QWidget):
    def __init__(self):
        super().__init__(); layout=QVBoxLayout(self); layout.setContentsMargins(8,4,8,4);layout.setSpacing(12)
        title=QLabel('نگارخانه بازی‌ها');title.setObjectName('heading');layout.addWidget(title)
        row=QHBoxLayout();self.games=QComboBox();self.clips=QComboBox()
        for game in GAMES:self.games.addItem(game.title,game.id)
        row.addWidget(self.games,1);row.addWidget(self.clips,2);layout.addLayout(row)
        self.view=SpriteView();layout.addWidget(self.view,1)
        controls=QHBoxLayout();self.toggle=QPushButton('توقف');self.toggle.setCheckable(True);self.toggle.toggled.connect(self.pause);controls.addWidget(self.toggle)
        replay=QPushButton('پخش دوباره');replay.clicked.connect(self.replay);controls.addWidget(replay);controls.addWidget(QLabel('سرعت'))
        self.speed=QSlider(Qt.Orientation.Horizontal);self.speed.setRange(25,200);self.speed.setValue(100);self.speed.valueChanged.connect(self.change_speed);controls.addWidget(self.speed,1);layout.addLayout(controls)
        from .window import Artwork
        self.hud_container=QVBoxLayout();layout.addLayout(self.hud_container);self.hud=None;self.Artwork=Artwork
        self.info=QLabel();self.info.setObjectName('sub');layout.addWidget(self.info)
        self.games.currentIndexChanged.connect(self.change_game);self.clips.currentIndexChanged.connect(self.change_clip);self.change_game()
    def change_game(self,*_):
        game=self.games.currentData();atlas=load_atlas(game);self.clips.blockSignals(True);self.clips.clear()
        for name in atlas.clips:self.clips.addItem(' · '.join(LABELS.get(k,k) for k in name.split('_')),name)
        self.clips.blockSignals(False)
        if self.hud:self.hud_container.removeWidget(self.hud);self.hud.deleteLater()
        self.hud=self.Artwork(asset(f'hud/{game}.svg'),58);self.hud.setFixedHeight(65);self.hud_container.addWidget(self.hud)
        self.info.setText(f'{len(atlas.frames):d} قاب گرافیکی  |  {len(atlas.clips):d} حرکت و شیء'.translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹')));self.change_clip()
    def change_clip(self,*_):
        if self.clips.currentData():self.view.set_clip(self.games.currentData(),self.clips.currentData());self.change_speed(self.speed.value());self.pause(self.toggle.isChecked())
    def change_speed(self,v):
        if self.view.player:self.view.player.speed=v/100
    def pause(self,v):
        if self.view.player:self.view.player.paused=v
        self.toggle.setText('ادامه' if v else 'توقف')
    def replay(self):
        self.toggle.setChecked(False);self.change_clip()
