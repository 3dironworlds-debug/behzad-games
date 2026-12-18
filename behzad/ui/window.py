from PySide6.QtCore import Qt, QRectF, QSize, QVariantAnimation, QEasingCurve
from PySide6.QtGui import QPainter, QIcon, QPixmap, QPainterPath, QKeySequence, QShortcut
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QMainWindow, QWidget, QLabel, QPushButton, QFrame,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QScrollArea, QLineEdit,
    QCheckBox, QSlider, QMessageBox, QSizePolicy, QGraphicsOpacityEffect, QComboBox, QButtonGroup)
from behzad import __version__
from behzad.core.registry import GAMES
from behzad.core.resources import asset
from behzad.core.settings import Settings
from behzad.core.scenes import Scene, SceneManager
from behzad.core.menu import column_count, filter_games, fa_number
from .theme import STYLE

class Artwork(QWidget):
    def __init__(self, path, min_height=120, parent=None, cover=False):
        super().__init__(parent)
        self.pixmap = QPixmap(str(path)) if str(path).lower().endswith(".png") else None
        self.renderer = QSvgRenderer(str(path), self) if self.pixmap is None else QSvgRenderer(self)
        self.zoom = 1.0; self.cover = cover
        self.setMinimumHeight(min_height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    def set_zoom(self, value):
        self.zoom = float(value); self.update()
    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            s = self.pixmap.size() if self.pixmap is not None else self.renderer.defaultSize()
            if s.width() and s.height():
                ratios = (self.width()/s.width(), self.height()/s.height())
                scale = (max(ratios) if self.cover else min(ratios))*self.zoom
                w,h = s.width()*scale,s.height()*scale
                if self.cover:
                    clip = QPainterPath(); clip.addRoundedRect(QRectF(self.rect()),12,12)
                    painter.setClipPath(clip)
                target=QRectF((self.width()-w)/2,(self.height()-h)/2,w,h)
                if self.pixmap is not None:painter.drawPixmap(target,self.pixmap,QRectF(self.pixmap.rect()))
                else:self.renderer.render(painter,target)
        finally:
            painter.end()

def label(text, name=''):
    w = QLabel(text); w.setWordWrap(True); w.setTextFormat(Qt.TextFormat.PlainText)
    if name: w.setObjectName(name)
    return w

def button(text, fn=None, kind='', icon=None):
    b = QPushButton(text)
    if kind: b.setObjectName(kind)
    if icon:
        b.setIcon(QIcon(str(asset(f'icons/{icon}.svg')))); b.setIconSize(QSize(24,24))
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if fn: b.clicked.connect(fn)
    return b

def frame(name):
    f = QFrame(); f.setObjectName(name); return f

class GameCard(QFrame):
    def __init__(self, game, opened, motion):
        super().__init__(); self.game=game; self.motion=motion
        self.setObjectName('tile'); self.setProperty('active',False)
        self.setMinimumWidth(0); self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        col=QVBoxLayout(self); col.setContentsMargins(10,10,10,10); col.setSpacing(6)
        self.art=Artwork(asset(f"adventure/{game.id}/card.png"),120,cover=True); self.art.setFixedHeight(132); col.addWidget(self.art)
        title=label(game.title,'gameTitle'); title.setStyleSheet(f'color: {game.accent};'); title.setMinimumHeight(28); col.addWidget(title)
        col.addWidget(label(f'{game.category}  •  {game.players}','sub'))
        self.action=button('تمرین بازی' if game.available else 'پیش‌نمایش',lambda: opened(game.id),'cardAction')
        self.action.setAccessibleName('پیش‌نمایش '+game.title); col.addWidget(self.action)
        self.anim=QVariantAnimation(self); self.anim.setDuration(190); self.anim.setEasingCurve(QEasingCurve.Type.OutCubic); self.anim.valueChanged.connect(self.art.set_zoom)
        self.setToolTip('تمرین آفلاین یا ساخت اتاق برای مسابقه' if game.available else 'پیش‌نمایش منابع بازی؛ مسابقه هنوز فعال نیست')
    def highlight(self, active):
        self.setProperty('active',active); self.style().unpolish(self); self.style().polish(self); self.update()
        self.anim.stop()
        target=1.065 if active and self.motion() else 1.0
        if self.motion() and self.isVisible():
            self.anim.setStartValue(self.art.zoom); self.anim.setEndValue(target); self.anim.start()
        else: self.art.set_zoom(target)
    def enterEvent(self,event):
        self.highlight(True); super().enterEvent(event)
    def leaveEvent(self,event):
        self.highlight(False); super().leaveEvent(event)
    def hideEvent(self,event):
        self.anim.stop(); self.art.set_zoom(1); self.setProperty('active',False); self.style().unpolish(self); self.style().polish(self)
        super().hideEvent(event)

class GameGrid(QScrollArea):
    def __init__(self, opened, motion):
        super().__init__(); self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.content=QWidget(); self.content.setMinimumWidth(0); self.grid=QGridLayout(self.content)
        self.grid.setContentsMargins(2,2,2,2); self.grid.setSpacing(12); self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.cards={g.id:GameCard(g,opened,motion) for g in GAMES}
        self.empty=label('بازی‌ای پیدا نشد.','sub'); self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.visible_ids=tuple(self.cards); self.columns=0; self.setWidget(self.content); self.reflow(force=True)
    def set_games(self,games):
        self.visible_ids=tuple(g.id for g in games); self.reflow(force=True)
        self.verticalScrollBar().setValue(0)
    def reflow(self,force=False):
        # Reserve scrollbar width even if hidden, so layout cannot oscillate.
        cols=column_count(max(0,self.width()-24))
        if not force and cols==self.columns: return
        self.columns=cols
        while self.grid.count(): self.grid.takeAt(0)
        for c in range(3): self.grid.setColumnStretch(c,1 if c<cols else 0)
        for card in self.cards.values(): card.hide()
        self.empty.hide()
        for i,ident in enumerate(self.visible_ids):
            card=self.cards[ident]; self.grid.addWidget(card,i//cols,i%cols); card.show()
        if not self.visible_ids:
            self.grid.addWidget(self.empty,0,0,1,cols); self.empty.show()
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'columns'): self.reflow()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.settings=Settings.load(); self.router=SceneManager()
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setWindowTitle('مجموعه بازی‌های بهزاد'); self.resize(1320,840); self.setMinimumSize(900,620); self.setStyleSheet(STYLE)
        root=QWidget(); root.setObjectName('root'); self.setCentralWidget(root)
        layout=QHBoxLayout(root); layout.setContentsMargins(16,16,16,16); layout.setSpacing(16)
        sidebar=frame('sidebar'); sidebar.setFixedWidth(204); side=QVBoxLayout(sidebar); side.setContentsMargins(14,18,14,16); side.setSpacing(10)
        brand=Artwork(asset('logo.svg'),88); brand.setFixedHeight(88); side.addWidget(brand)
        title=label('مجموعه بازی‌های بهزاد','section'); title.setAlignment(Qt.AlignmentFlag.AlignCenter); side.addWidget(title); side.addSpacing(14)
        self.nav={}; self.nav_group=QButtonGroup(self); self.nav_group.setExclusive(True)
        for scene,text in [(Scene.HOME,'خانه'),(Scene.LIBRARY,'بازی‌ها'),(Scene.STUDIO,'نگارخانه'),(Scene.SETTINGS,'تنظیمات'),(Scene.NETWORK,'شبکه')]:
            b=button(text,lambda checked=False,s=scene:self.router.navigate(s),'nav',scene.value); b.setCheckable(True); self.nav_group.addButton(b); self.nav[scene]=b; side.addWidget(b)
        side.addStretch(); self.profile=label(self.settings.player_name,'sub'); self.profile.setAlignment(Qt.AlignmentFlag.AlignCenter); side.addWidget(self.profile)
        version=label('نسخه '+fa_number(__version__),'sub'); version.setAlignment(Qt.AlignmentFlag.AlignCenter); side.addWidget(version)
        side.addWidget(button('خروج',self.close,icon='exit')); layout.addWidget(sidebar)
        self.stack=QStackedWidget(); layout.addWidget(self.stack,1)
        self.fade=QGraphicsOpacityEffect(self.stack); self.fade.setOpacity(1.0); self.fade.setEnabled(False); self.stack.setGraphicsEffect(self.fade)
        self.transition=QVariantAnimation(self); self.transition.setDuration(220); self.transition.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.transition.valueChanged.connect(self.fade.setOpacity); self.transition.finished.connect(self.finish_transition)
        from .studio import Studio
        self.studio=Studio()
        from .network import NetworkPage
        self.network=NetworkPage(lambda:self.settings.player_name)
        self.pages={Scene.HOME:self.home(),Scene.LIBRARY:self.library(),Scene.STUDIO:self.studio,Scene.SETTINGS:self.settings_page(),Scene.NETWORK:self.network}
        for page in self.pages.values(): self.stack.addWidget(page)
        from .audio import AudioEngine
        self.audio=AudioEngine(self,self.settings)
        self.router.subscribe(self.show_scene); self.show_scene(Scene.HOME,animate=False)
        self.shortcuts=[]
        for seq,fn in [('Alt+1',lambda:self.router.navigate(Scene.HOME)),('Alt+2',lambda:self.router.navigate(Scene.LIBRARY)),('Alt+3',lambda:self.router.navigate(Scene.STUDIO)),('Alt+4',lambda:self.router.navigate(Scene.SETTINGS)),('Alt+5',lambda:self.router.navigate(Scene.NETWORK)),('Escape',self.escape),('F11',self.toggle_fullscreen)]:
            sc=QShortcut(QKeySequence(seq),self); sc.activated.connect(fn); self.shortcuts.append(sc)
        for i,scene in enumerate(self.nav,1): self.nav[scene].setToolTip(f'میانبر: کلید Alt و {fa_number(i)}')
    def finish_transition(self):
        self.fade.setOpacity(1); self.fade.setEnabled(False)
    def show_scene(self,scene,animate=True):
        self.transition.stop(); self.finish_transition(); self.stack.setCurrentWidget(self.pages[scene])
        if animate: self.audio.play("page")
        for key,b in self.nav.items(): b.setChecked(key==scene)
        if animate and self.settings.animations and self.isVisible():
            self.fade.setOpacity(.38); self.fade.setEnabled(True); self.transition.setStartValue(.38); self.transition.setEndValue(1.0); self.transition.start()
    def career(self):
        from .career import CareerHub
        dialog=CareerHub(self);dialog.exec();dialog.deleteLater()
    def practice(self):
        from .arena import practice
        practice(self)
    def open_network(self,mode):
        self.router.navigate(Scene.NETWORK); self.network.open_mode(mode)
    def closeEvent(self,event):
        self.audio.shutdown(); self.network.shutdown(); super().closeEvent(event)
    def escape(self):
        if self.isFullScreen(): self.showNormal(); self.fullscreen.setChecked(False)
        elif self.router.current != Scene.HOME: self.router.navigate(Scene.HOME)
    def toggle_fullscreen(self):
        if self.isFullScreen(): self.showNormal()
        else: self.showFullScreen()
        self.fullscreen.setChecked(self.isFullScreen())
    def open_game(self, ident):
        from behzad.game2d.festival import INFO
        if ident=='air' or ident in INFO:
            from .arena import practice_extension
            practice_extension(self,ident); return
        if ident=='race':
            from .arena import practice_extension
            practice_extension(self,ident); return
        if ident=="words":
            from .words import practice_words
            practice_words(self); return
        if ident in ('tanks','maze','falling','catmouse','pong'):
            from .arena import practice
            practice(self,tanks=ident=='tanks',maze=ident=='maze',falling=ident=='falling',catmouse=ident=='catmouse',pong=ident=='pong'); return
        index=self.studio.games.findData(ident)
        if index>=0: self.studio.games.setCurrentIndex(index); self.router.navigate(Scene.STUDIO)
    def page(self,title):
        page=QWidget(); body=QVBoxLayout(page); body.setContentsMargins(3,3,3,3); body.setSpacing(12); body.addWidget(label(title,'heading')); return page,body
    def home(self):
        page,body=self.page('خانه'); hero=frame('hero'); row=QHBoxLayout(hero); row.setContentsMargins(20,12,16,12); row.setSpacing(10)
        info=QVBoxLayout(); info.setSpacing(8); info.addStretch(); info.addWidget(label('آمادهٔ بازی؟','heroTitle')); info.addWidget(label('یک دنیا بازی و سرگرمی','sub'))
        actions=QHBoxLayout(); self.host=button('ساخت اتاق',kind='primary',icon='host'); self.join=button('جستجوی اتاق',kind='secondary',icon='join')
        self.host.clicked.connect(lambda:self.open_network('host')); self.join.clicked.connect(lambda:self.open_network('join'))
        for b in (self.host,self.join): actions.addWidget(b)
        info.addLayout(actions); info.addWidget(button('باشگاه قهرمانان • داستان، جام و دونفره',self.career,'primary')); info.addWidget(button('آزمایش موتور دوبعدی',self.practice)); info.addWidget(label('اتصال محلی • بدون اینترنت','sub')); info.addStretch(); row.addLayout(info,3)
        art=Artwork(asset('menu_hero.svg'),155); art.setFixedHeight(164); row.addWidget(art,2); body.addWidget(hero)
        header=QHBoxLayout(); header.addWidget(label('بازی‌ها','section')); header.addStretch(); header.addWidget(button('همه بازی‌ها',lambda:self.router.navigate(Scene.LIBRARY))); body.addLayout(header)
        self.home_grid=GameGrid(self.open_game,lambda:self.settings.animations); body.addWidget(self.home_grid,1); return page
    def library(self):
        page,body=self.page('کتابخانه بازی‌ها'); row=QHBoxLayout(); self.search=QLineEdit(); self.search.setPlaceholderText('جستجوی بازی'); self.search.setClearButtonEnabled(True); self.search.setAccessibleName('جستجوی بازی'); row.addWidget(self.search,2)
        self.categories=QComboBox(); self.categories.addItems(['همه']+list(dict.fromkeys(g.category for g in GAMES))); self.categories.setAccessibleName('دسته بازی'); row.addWidget(self.categories,1); body.addLayout(row)
        self.results=label('','sub'); body.addWidget(self.results); self.library_grid=GameGrid(self.open_game,lambda:self.settings.animations); body.addWidget(self.library_grid,1)
        self.search.textChanged.connect(self.apply_filter); self.categories.currentTextChanged.connect(self.apply_filter); self.apply_filter(); return page
    def apply_filter(self,*_):
        games=filter_games(self.search.text(),self.categories.currentText()); self.library_grid.set_games(games); self.results.setText(f'{fa_number(len(games))} بازی')
    def settings_page(self):
        page,body=self.page('تنظیمات'); panel=frame('tile'); form=QVBoxLayout(panel); form.setContentsMargins(22,18,22,18); form.setSpacing(12)
        form.addWidget(label('نام بازیکن')); self.name=QLineEdit(self.settings.player_name); self.name.setMaxLength(24); form.addWidget(self.name)
        self.sound=QCheckBox('صدا در بازی‌ها'); self.sound.setChecked(self.settings.sound); form.addWidget(self.sound)
        self.volume_label=label('بلندی جلوه‌های صوتی: '+fa_number(self.settings.volume)+'٪'); form.addWidget(self.volume_label)
        self.volume=QSlider(Qt.Orientation.Horizontal); self.volume.setRange(0,100); self.volume.setValue(self.settings.volume); self.volume.valueChanged.connect(lambda v:self.volume_label.setText('بلندی جلوه‌های صوتی: '+fa_number(v)+'٪')); form.addWidget(self.volume)
        self.music_label=label('بلندی موسیقی: '+fa_number(self.settings.music_volume)+'٪'); form.addWidget(self.music_label)
        self.music=QSlider(Qt.Orientation.Horizontal); self.music.setRange(0,100); self.music.setValue(self.settings.music_volume); self.music.valueChanged.connect(lambda v:self.music_label.setText('بلندی موسیقی: '+fa_number(v)+'٪')); form.addWidget(self.music)
        self.fullscreen=QCheckBox('نمایش تمام‌صفحه'); self.fullscreen.setChecked(self.settings.fullscreen); form.addWidget(self.fullscreen)
        self.motion=QCheckBox('انیمیشن‌های منو'); self.motion.setChecked(self.settings.animations); form.addWidget(self.motion)
        form.addWidget(button('ذخیره تنظیمات',self.save_settings,'primary')); self.saved=label('','sub'); form.addWidget(self.saved); scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(panel); body.addWidget(scroll,1); return page
    def save_settings(self):
        new=Settings(self.name.text().strip() or 'بازیکن',self.sound.isChecked(),self.volume.value(),self.fullscreen.isChecked(),self.motion.isChecked(),self.music.value())
        try: new.save()
        except OSError:
            self.saved.setText('ذخیره تنظیمات ناموفق بود.'); return
        self.settings=new; self.audio.configure(new); self.profile.setText(new.player_name); self.name.setText(new.player_name)
        if not new.animations: self.transition.stop(); self.finish_transition()
        if new.fullscreen: self.showFullScreen()
        elif self.isFullScreen(): self.showNormal()
        self.saved.setText('تنظیمات ذخیره شد.')
