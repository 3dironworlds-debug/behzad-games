"""One shared Qt audio mixer; no network or optional runtime library."""
import logging,time
from PySide6.QtCore import QObject,QTimer,QUrl,QEvent
from PySide6.QtWidgets import QApplication,QAbstractButton
from behzad.core.audio import track,EFFECTS
from behzad.core.resources import asset
log=logging.getLogger(__name__)
_current=None

def current():return _current

def play(name):
    if _current:_current.play(name)

class AudioEngine(QObject):
    def __init__(self,parent,settings):
        super().__init__(parent);global _current;_current=self
        self.settings=settings;self.players=[];self.effects={};self.gains=[0.,0.];self.target=None;self.active=0;self.fade=None;self.last={};self.closed=False;self.pending={};self.output_gains=[None,None]
        self.timer=QTimer(self);self.timer.setInterval(200);self.timer.timeout.connect(self.update)
        try:
            from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput,QSoundEffect
            self.Sound=QSoundEffect
            for _ in range(2):
                p=QMediaPlayer(self);o=QAudioOutput(self);p.setAudioOutput(o);p.setLoops(-1);o.setVolume(0.);self.players.append((p,o))
                p.errorOccurred.connect(lambda *args:log.warning('خطای پخش موسیقی: %s',args))
        except Exception:
            log.exception('موتور صدا در دسترس نیست');self.players=[]
        QApplication.instance().installEventFilter(self);self.timer.start()
    def configure(self,settings):
        self.settings=settings
        for pool in self.effects.values():
            for s in pool:
                s.setVolume(self.fx_gain())
                if not settings.sound or not settings.volume:s.stop()
        if not settings.sound or not settings.volume:self.pending.clear()
        if not settings.sound or not settings.music_volume:
            for i,(p,o) in enumerate(self.players):o.setVolume(0.);self.output_gains[i]=0.
        self.update()
    def fx_gain(self):return self.settings.volume/100 if self.settings.sound else 0.
    def music_gain(self):return self.settings.music_volume/100*.65 if self.settings.sound else 0.
    def eventFilter(self,obj,event):
        if isinstance(obj,QAbstractButton) and obj.isEnabled():
            if event.type()==QEvent.Type.MouseButtonRelease and obj.rect().contains(event.position().toPoint()):self.play('click')
            elif event.type()==QEvent.Type.KeyRelease and not event.isAutoRepeat():
                from PySide6.QtCore import Qt
                if event.key() in (Qt.Key.Key_Space,Qt.Key.Key_Return,Qt.Key.Key_Enter):self.play('click')
        return False
    def play(self,name):
        if self.closed or not self.players or not self.fx_gain() or name not in EFFECTS:return
        now=time.monotonic()
        if now-self.last.get(name,-100)<.065:return
        self.last[name]=now
        try:
            pool=self.effects.get(name)
            if pool is None:
                pool=[];self.effects[name]=pool
                for _ in range(2):
                    sound=self.Sound(self);sound.setSource(QUrl.fromLocalFile(str(asset('audio/'+name+'.wav'))));pool.append(sound)
            sound=next((s for s in pool if not s.isPlaying()),None)
            if sound is not None:
                sound.setVolume(self.fx_gain())
                if sound.isLoaded():sound.play()
                else:
                    self.pending[name]=(sound,now+.25)
                    if self.timer.interval()!=50:self.timer.setInterval(50)
        except Exception:log.exception('خطای پخش جلوه صوتی')
    def select(self,name):
        if not self.players or name==self.target:return
        self.target=name; nxt=1-self.active; p,o=self.players[nxt];p.stop();o.setVolume(0);self.output_gains[nxt]=0.;p.setSource(QUrl.fromLocalFile(str(asset('audio/'+name+'.wav'))));p.play();self.gains[nxt]=0.;self.active=nxt;self.fade=(time.monotonic(),self.gains[:])
    def desired(self):
        from .arena import ArenaCanvas
        from .words import WordsPanel
        win=QApplication.activeModalWidget() or self.parent()
        for panel in win.findChildren(WordsPanel):
            if panel.isVisible() and panel.session:
                s=panel.session.snapshot();return track('words',s['map'] if s else 0),bool(s and s['phase']=='finished')
        for canvas in win.findChildren(ArenaCanvas):
            if canvas.isVisible() and canvas.session:
                s=canvas.state;return track(canvas.session.game,s.get('map',0) if s else 0),bool(s and s['phase']=='finished')
        return 'menu_0',False
    def update(self):
        if self.closed or not self.players:return
        now=time.monotonic()
        for cue,(sound,deadline) in list(self.pending.items()):
            if now>deadline or not self.fx_gain():self.pending.pop(cue,None)
            elif sound.isLoaded():
                sound.setVolume(self.fx_gain());sound.play();self.pending.pop(cue,None)
        name,finished=self.desired();self.select(name)
        if self.fade:
            start,old=self.fade;f=min(1.,(time.monotonic()-start)/.8)
            for i in range(2):self.gains[i]=old[i]*(1-f)+(f if i==self.active else 0)
            if f>=1:self.players[1-self.active][0].stop();self.fade=None
        for i,(p,o) in enumerate(self.players):
            gain=self.gains[i]*self.music_gain()*(.32 if finished else 1.)
            if self.output_gains[i] is None or abs(self.output_gains[i]-gain)>1e-4:
                o.setVolume(gain);self.output_gains[i]=gain
        interval=50 if self.fade or self.pending else 200
        if self.timer.interval()!=interval:self.timer.setInterval(interval)
    def shutdown(self):
        global _current
        self.closed=True;self.pending.clear();self.timer.stop();QApplication.instance().removeEventFilter(self)
        for p,o in self.players:p.stop()
        for pool in self.effects.values():
            for s in pool:s.stop()
        if _current is self:_current=None
