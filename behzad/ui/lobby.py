import math
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QFont
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QComboBox,QStackedWidget
from behzad.core.registry import GAMES,get_game
from behzad.core.resources import asset
from behzad.core.menu import fa_number
from .window import label,button,frame,Artwork
from .arena import ArenaPanel
from .words import WordsPanel
from behzad.core.audio import Cues
from .audio import play

class Countdown(QWidget):
    def __init__(self):
        super().__init__(); self.remaining=0.; self.duration=3.; self.setFixedHeight(104)
    def set_remaining(self,v): self.remaining=v; self.update()
    def paintEvent(self,event):
        p=QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing); r=QRectF(self.width()/2-46,6,92,92)
            p.setPen(QPen(QColor('#394661'),9)); p.drawEllipse(r)
            glow=QColor('#a7efba'); glow.setAlpha(45); p.setPen(QPen(glow,16)); p.drawArc(r,90*16,-int(360*16*min(1,self.remaining/self.duration)))
            pen=QPen(QColor('#a7efba'),6); pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen); p.drawArc(r,90*16,-int(360*16*min(1,self.remaining/self.duration)))
            font=QFont(self.font()); font.setPixelSize(36+int(5*(self.remaining%1))); font.setBold(True); p.setFont(font); p.setPen(QColor('#f4f7ff')); p.drawText(r,Qt.AlignmentFlag.AlignCenter,fa_number(math.ceil(self.remaining)))
        finally: p.end()

class LobbyPanel(QWidget):
    def __init__(self, select, ready, start, cancel, leave, select_pong_mode=None,select_words_mode=None):
        super().__init__(); self.cues=Cues(); self.select=select; self.select_pong_mode=select_pong_mode; self.select_words_mode=select_words_mode; self.ready=ready; self.current=None; self.mode=''; self.last_game=None
        col=QVBoxLayout(self); col.setContentsMargins(0,0,0,0); col.setSpacing(10)
        hero=frame('hero'); h=QHBoxLayout(hero); h.setContentsMargins(14,12,14,12)
        left=QVBoxLayout(); self.title=label('اتاق بازی','heroTitle'); left.addWidget(self.title); self.game_title=label('','section'); left.addWidget(self.game_title); self.game=QComboBox(); self.game.setAccessibleName('انتخاب بازی');
        for g in GAMES: self.game.addItem(g.title,g.id)
        self.game.currentIndexChanged.connect(self.choose); left.addWidget(self.game); self.pong_mode=QComboBox(); self.pong_mode.addItem('کلاسیک','classic'); self.pong_mode.addItem('فانتزی','fantasy'); self.pong_mode.currentIndexChanged.connect(self.choose_pong_mode); self.pong_mode.hide(); left.addWidget(self.pong_mode); self.words_mode=QComboBox(); self.words_mode.addItem('رقابتی','competitive'); self.words_mode.addItem('همکاری','cooperative'); self.words_mode.currentIndexChanged.connect(self.choose_words_mode); self.words_mode.hide(); left.addWidget(self.words_mode); self.count=label('','sub'); left.addWidget(self.count); h.addLayout(left,2)
        self.cover=Artwork(asset('covers/tanks.svg'),100,cover=True); self.cover.setFixedHeight(124); h.addWidget(self.cover,2); col.addWidget(hero)
        self.stage=QStackedWidget(); roster=QWidget(); grid=QGridLayout(roster); grid.setContentsMargins(0,0,0,0); grid.setSpacing(9); self.slots=[]
        for i in range(4):
            card=frame('tile'); v=QVBoxLayout(card); v.setContentsMargins(9,9,9,9); v.setSpacing(3)
            art=Artwork(asset('lobby/empty.svg'),62); art.setFixedHeight(68); v.addWidget(art)
            name=label('جایگاه خالی','gameTitle'); name.setAlignment(Qt.AlignmentFlag.AlignCenter); v.addWidget(name)
            status=label('در انتظار ورود','sub'); status.setAlignment(Qt.AlignmentFlag.AlignCenter); v.addWidget(status)
            self.slots.append((art,name,status)); grid.addWidget(card,i//2,i%2)
        self.stage.addWidget(roster); self.arena_panel=ArenaPanel(); self.stage.addWidget(self.arena_panel); self.words_panel=WordsPanel(); self.stage.addWidget(self.words_panel); col.addWidget(self.stage); self.notice=label('','sub'); col.addWidget(self.notice)
        self.ring=Countdown(); col.addWidget(self.ring); self.ring.hide()
        actions=QHBoxLayout(); self.ready_button=button('اعلام آمادگی',self.toggle,'primary'); self.start_button=button('شروع بازی',start,'primary'); self.cancel_button=button('بازگشت به اتاق',cancel,'secondary'); self.leave_button=button('خروج از اتاق',leave); 
        for b in (self.ready_button,self.start_button,self.cancel_button,self.leave_button): actions.addWidget(b)
        col.addLayout(actions)
    def choose(self,*_):
        if self.mode=='host' and self.current: self.select(self.game.currentData())
    def choose_pong_mode(self,*_):
        if self.mode=='host' and self.current and self.select_pong_mode: self.select_pong_mode(self.pong_mode.currentData())
    def choose_words_mode(self,*_):
        if self.mode=='host' and self.current and self.select_words_mode: self.select_words_mode(self.words_mode.currentData())
    def bind_arena(self,session,slot,names):
        if session and session.game=='words':self.arena_panel.bind(None);self.words_panel.bind(session,slot,names)
        else:self.words_panel.bind(None);self.arena_panel.bind(session,slot,names)
    def toggle(self):
        if self.current:
            p=next((p for p in self.current['players'] if p['slot']==self.current['you']),None)
            if p: self.ready(not p['ready'])
    def render(self,state,mode):
        self.mode=mode; self.current=state; self.setVisible(state is not None)
        if not state:
            self.cues.reset()
            self.arena_panel.bind(None); self.words_panel.bind(None); return
        host=mode=='host'; phase=state['phase']; sound=self.cues.countdown(phase,state['remaining']);
        if sound and self.isVisible():play(sound)
        waiting=phase=='waiting'; g=get_game(state['game']); self.title.setText(state['title']); self.game_title.setText(g.title); self.count.setText(f'{fa_number(len(state["players"]))} از {fa_number(state["capacity"])} بازیکن')
        self.game.setVisible(host); self.game.setEnabled(waiting); self.game.blockSignals(True); self.game.setCurrentIndex(self.game.findData(g.id)); self.game.blockSignals(False)
        self.pong_mode.setVisible(g.id=='pong' and phase!='running'); self.pong_mode.setEnabled(host and waiting); self.pong_mode.blockSignals(True); self.pong_mode.setCurrentIndex(self.pong_mode.findData(state.get('pong_mode','classic'))); self.pong_mode.blockSignals(False)
        self.words_mode.setVisible(g.id=='words' and phase!='running'); self.words_mode.setEnabled(host and waiting); self.words_mode.blockSignals(True); self.words_mode.setCurrentIndex(self.words_mode.findData(state.get('words_mode','competitive'))); self.words_mode.blockSignals(False)
        if self.last_game!=g.id: self.cover.renderer.load(str(asset(g.cover))); self.cover.update(); self.last_game=g.id
        byslot={p['slot']:p for p in state['players']}
        for i,(art,name,status) in enumerate(self.slots):
            p=byslot.get(i); available=i<state['capacity']; path='lobby/player'+str(i)+'.svg' if p else 'lobby/empty.svg'
            if getattr(art,'current_asset',None)!=path: art.renderer.load(str(asset(path))); art.current_asset=path; art.update()
            name.setText(p['name']+(' (شما)' if i==state['you'] else '') if p else 'جایگاه خالی' if available else 'غیرفعال')
            status.setText('میزبان' if i==0 else 'آماده' if p and p['ready'] else 'منتظر آمادگی' if p else 'در انتظار ورود' if available else 'ظرفیت این بازی'); status.setStyleSheet('color:#a7efba;' if p and p['ready'] else 'color:#b6c4df;')
        self.notice.setText(state['notice'] or ('منتظر آمادگی همه مهمانان' if waiting else 'شروع مسابقه' if phase=='countdown' else ''))
        self.ring.setVisible(phase=='countdown'); self.ring.set_remaining(state['remaining']); self.stage.setCurrentIndex((2 if g.id=='words' else 1) if phase=='running' else 0); self.cover.setVisible(phase!='running'); self.game_title.setText(g.title if phase!='running' or g.available else 'زمین آزمایش مشترک موتور')
        if phase!='running': self.arena_panel.bind(None); self.words_panel.bind(None)
        self.start_button.setVisible(host and waiting); self.start_button.setEnabled(state['can_start']); self.ready_button.setVisible(not host and waiting)
        me=byslot.get(state['you']); self.ready_button.setText('لغو آمادگی' if me and me['ready'] else 'اعلام آمادگی'); self.cancel_button.setVisible(host and not waiting)
