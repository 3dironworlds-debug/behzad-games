"""رابط اختصاصی باغ واژه‌ها؛ انتخاب با کشیدن ماوس یا ورود متنی."""
import math,time,random
from PySide6.QtCore import Qt,QTimer,QRectF,QPointF,Signal
from PySide6.QtGui import QPainter,QColor,QPen,QFont,QPixmap
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QLineEdit,QDialog,QComboBox
from behzad.core.resources import asset
from behzad.core.menu import fa_number
from behzad.core.audio import Cues
from .audio import play
from .polish import Finale, decorate_hud
from behzad.game2d.words import LEVELS,BONUSES,MAP_NAMES,MODE_NAMES,STATUS,normalize
from behzad.game2d.session import HostSession
COLORS=('#79e5bc','#ffcb82','#a9baff','#f8a9dd')
class WordCanvas(QWidget):
    submit=Signal(str)
    def __init__(self):
        super().__init__();self.setMinimumSize(420,360);self.setMouseTracking(True);self.state=None;self.order=[];self.drag=[];self.pointer=None;self.active=False;self.key=None;self.flash=0.;self.last_found=0;self.finale=Finale();self.names={};self.slot=0;self.adventure_field=None;self.adventure_hero=None
        self.art={k:QPixmap(str(asset('words_battle/'+k+'.png'))) for k in ['letter','selected','cell','solved','hint',*(f'garden_{m}' for m in range(3))]}
    def bind_state(self,s):
        key=(s['round'],s['level']) if s else None
        if key!=self.key:
            self.key=key;self.drag=[];self.active=False;self.pointer=None;self.last_found=0;self.flash=0;self.order=list(LEVELS[s['level']]['letters']) if s else []
        if s and len(s['found'])>self.last_found:self.flash=time.monotonic()+.65;self.last_found=len(s['found'])
        if not s or s['phase']!='playing':self.active=False;self.drag=[];self.pointer=None
        self.state=s;self.finale.sync(s);self.update()
    def shuffle(self):
        if not self.state or self.state['phase']!='playing':return
        self.drag=[];self.active=False;self.pointer=None;random.shuffle(self.order);self.update()
    def transform(self):
        s=min(self.width()/960,self.height()/540);return s,(self.width()-960*s)/2,(self.height()-540*s)/2
    def logical(self,p):
        s,x,y=self.transform();return QPointF((p.x()-x)/s,(p.y()-y)/s)
    def points(self):
        return [QPointF(241+119*math.cos(i*math.tau/len(self.order)-math.pi/2),265+119*math.sin(i*math.tau/len(self.order)-math.pi/2)) for i in range(len(self.order))]
    def pick(self,p):
        pts=self.points()
        for i,q in enumerate(pts):
            if math.hypot(p.x()-q.x(),p.y()-q.y())<=36:
                if len(self.drag)>=2 and i==self.drag[-2]:self.drag.pop()
                elif i not in self.drag:self.drag.append(i)
                break
    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton and self.state and self.state['phase']=='playing':
            self.drag=[];self.pointer=self.logical(e.position());self.pick(self.pointer);self.active=bool(self.drag);self.update();e.accept()
    def mouseMoveEvent(self,e):
        if self.active:self.pointer=self.logical(e.position());self.pick(self.pointer);self.update();e.accept()
    def mouseReleaseEvent(self,e):
        if self.active and e.button()==Qt.MouseButton.LeftButton:
            self.pick(self.logical(e.position()));word=''.join(self.order[i] for i in self.drag);self.active=False;self.drag=[];self.pointer=None;self.update()
            if len(word)>=2:self.submit.emit(word)
            e.accept()
    def image(self,p,key,rect):p.drawPixmap(rect,self.art[key],QRectF(self.art[key].rect()))
    def text(self,p,rect,txt,size,color,bold=True):
        f=QFont(self.font());f.setPixelSize(size);f.setBold(bold);p.setFont(f);p.setPen(QColor(color));p.drawText(rect,Qt.AlignmentFlag.AlignCenter,txt)
    def paintEvent(self,e):
        p=QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform);p.fillRect(self.rect(),QColor('#14283d'));s,x,y=self.transform();p.translate(x,y);p.scale(s,s)
            state=self.state
            if self.adventure_field is not None:p.drawPixmap(QRectF(0,0,960,540),self.adventure_field,QRectF(self.adventure_field.rect()))
            else:self.image(p,f'garden_{state["map"] if state else 0}',QRectF(0,0,960,540))
            if self.adventure_hero is not None:p.drawPixmap(QRectF(447,4,66,66),self.adventure_hero,QRectF(self.adventure_hero.rect()))
            if not state:self.text(p,QRectF(0,210,960,80),'در انتظار همگام‌سازی',26,'#fff0ce');return
            self.text(p,QRectF(50,65,382,35),'چرخ حروف',24,'#fff1c9');self.text(p,QRectF(480,60,430,35),'جدول واژه‌ها',24,'#fff1c9')
            p.setPen(QPen(QColor('#80b8b2'),2));p.setBrush(QColor('#203d52'));p.drawEllipse(QPointF(241,265),148,148)
            pts=self.points();pen=QPen(QColor('#a1f2ba'),11,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin);p.setPen(pen)
            for a,b in zip(self.drag,self.drag[1:]):p.drawLine(pts[a],pts[b])
            if self.drag and self.pointer:p.drawLine(pts[self.drag[-1]],self.pointer)
            for i,q in enumerate(pts):
                r=36+2.5*math.sin(time.monotonic()*10) if i in self.drag else 36;self.image(p,'selected' if i in self.drag else 'letter',QRectF(q.x()-r,q.y()-r,r*2,r*2));self.text(p,QRectF(q.x()-r,q.y()-r-2,2*r,2*r),self.order[i],40,'#183748')
            word=''.join(self.order[i] for i in self.drag);self.text(p,QRectF(75,425,330,49),word or 'حروف را به هم وصل کنید',31 if word else 20,'#fff2ce')
            targets=LEVELS[state['level']]['targets'];found=dict(state['found']);hints=dict(state['hints']);rows=len(targets);h=min(51,354/rows);w=min(48,370/max(map(len,targets)))
            for j,word in enumerate(targets):
                yy=109+j*h;size=min(w,h-5);start=698+(len(word)-1)*w/2
                for i,ch in enumerate(word):
                    xx=start-i*w;solved=j in found;hinted=i<hints.get(j,0);r=QRectF(xx-size/2,yy,size,size);self.image(p,'solved' if solved else 'hint' if hinted else 'cell',r)
                    if solved or hinted or state['phase']=='finished':self.text(p,r,ch,round(size*.66),'#183748' if solved or hinted else '#f7d8b8')
                if j in found:
                    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(COLORS[found[j]]));p.drawEllipse(QPointF(899,yy+size/2),5,5)
            if self.flash>time.monotonic():
                alpha=max(0,min(1,(self.flash-time.monotonic())/.65));p.setPen(Qt.PenStyle.NoPen)
                for i in range(18):
                    a=i*math.tau/18;rad=30+100*(1-alpha);c=QColor('#ffdb85');c.setAlphaF(alpha);p.setBrush(c);p.drawEllipse(QPointF(241+rad*math.cos(a),265+rad*math.sin(a)),4,4)
            self.text(p,QRectF(480,461,430,26),fa_number(len(found))+' از '+fa_number(len(targets))+' واژه',18,'#fff2ce')
            if state['phase']=='finished':self.finale.draw(p,state,self.names,self.slot,self.font())
        finally:p.end()
class WordsPanel(QWidget):
    def __init__(self):
        super().__init__();self.session=None;self.slot=0;self.names={};self.local=False;self.last_round=None;self.last_ack=0;self.cues=Cues()
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);self.title=QLabel('باغ واژه‌ها');self.title.setObjectName('section');layout.addWidget(self.title);self.hud=QLabel('');self.hud.setWordWrap(True);layout.addWidget(self.hud);self.canvas=WordCanvas();self.canvas.submit.connect(self.submit);layout.addWidget(self.canvas,1)
        row=QHBoxLayout();self.entry=QLineEdit();self.entry.setPlaceholderText('یا واژه را بنویسید');self.entry.setMaxLength(16);self.entry.returnPressed.connect(self.submit_entry);row.addWidget(self.entry,1);self.send=QPushButton('ثبت واژه');self.send.clicked.connect(self.submit_entry);row.addWidget(self.send);self.hint=QPushButton('راهنما');self.hint.clicked.connect(lambda:self.action('hint'));row.addWidget(self.hint);self.shuffle=QPushButton('بر زدن حروف');self.shuffle.clicked.connect(self.canvas.shuffle);row.addWidget(self.shuffle);layout.addLayout(row)
        self.feedback=QLabel('');self.feedback.setTextFormat(Qt.TextFormat.PlainText);self.feedback.setWordWrap(True);layout.addWidget(self.feedback);self.bonus=QLabel('');self.bonus.setWordWrap(True);layout.addWidget(self.bonus);self.score=QLabel('');self.score.setTextFormat(Qt.TextFormat.PlainText);self.score.setWordWrap(True);layout.addWidget(self.score);decorate_hud(self.hud,self.score,"words")
        bar=QHBoxLayout();self.controls={}
        for c,title in [('pause','توقف'),('resume','ادامه'),('finish','پایان'),('restart','دور بعد'),('replay','همین مرحله')]:
            b=QPushButton(title);b.clicked.connect(lambda checked=False,c=c:self.command(c));bar.addWidget(b);self.controls[c]=b
        layout.addLayout(bar);self.timer=QTimer(self);self.timer.setInterval(33);self.timer.timeout.connect(self.refresh)
    def bind(self,session,slot=0,names=None,local=False):
        if self.session is not session:self.cues.reset();self.session=session;self.last_round=None;self.last_ack=0;self.canvas.bind_state(None);self.feedback.clear()
        self.slot=slot;self.names=names or {};self.local=local;self.canvas.names=self.names;self.canvas.slot=slot
        self.canvas.adventure_field=None;self.canvas.adventure_hero=None
        if getattr(session,'adventure',False):
            from behzad.core.adventure import field,avatar
            self.canvas.adventure_field=QPixmap(str(asset(field('words',session.field_index))));self.canvas.adventure_hero=QPixmap(str(asset(avatar('words',session.skin))))
        self.sync_timer();self.refresh()
    def sync_timer(self):
        if self.session and self.isVisible():
            if not self.timer.isActive():self.timer.start()
        else:self.timer.stop()
    def showEvent(self,event):
        super().showEvent(event);self.sync_timer()
    def hideEvent(self,event):
        self.timer.stop();super().hideEvent(event)
    def action(self,kind,word=''):
        if self.session and self.session.word_action(kind,word):self.feedback.setText('در حال بررسی…');self.refresh()
    def submit(self,word):self.action('submit',normalize(word))
    def submit_entry(self):
        word=self.entry.text();self.entry.clear()
        if word.strip():self.submit(word)
    def command(self,c):
        if self.session:self.session.command(c);self.refresh()
    def refresh(self):
        if not self.session or not self.isVisible():return
        if self.local:self.session.advance()
        s=self.session.snapshot();self.canvas.bind_state(s)
        if not s:return
        if self.isVisible():
            for cue in self.cues.snapshot("words",s):play(cue)
        if self.last_round!=s['round']:self.last_round=s['round'];self.last_ack=0;self.feedback.clear();self.entry.clear()
        self.title.setText('باغ واژه‌ها • '+MAP_NAMES[s['map']]+' • '+MODE_NAMES[s['mode']]);self.hud.setText('مرحله '+fa_number(s['level']+1)+' از '+fa_number(len(LEVELS))+'  |  زمان: '+fa_number(math.ceil(s['remaining']))+' ثانیه')
        me=next((r for r in s['players'] if r[0]==self.slot),None);playing=s['phase']=='playing';self.entry.setEnabled(playing);self.send.setEnabled(playing);self.shuffle.setEnabled(playing);self.hint.setEnabled(playing and bool(me and me[2]));self.hint.setText('راهنما ('+fa_number(me[2] if me else 0)+')')
        if me and me[3]>self.last_ack:
            self.last_ack=me[3];self.feedback.setText(STATUS[me[4]])
            if self.isVisible() and me[4] in ("invalid","duplicate","letters","nohint"):play("invalid")
        self.bonus.setText('واژه‌های جایزه: '+('، '.join(BONUSES[s['level']][i] for i,_ in s['bonus']) or '—'));self.score.setText('   •   '.join(self.names.get(r[0],fa_number(r[0]+1))+': '+fa_number(r[1]) for r in s['players']))
        if s['phase']=='finished':
            result=('جدول کامل شد!' if s['success'] else 'جدول کامل نشد') if s['mode']=='cooperative' else ('برنده: '+ '، '.join(self.names.get(i,fa_number(i+1)) for i in s['winners']) if len(s['winners'])==1 else 'نتیجه مساوی' if s['winners'] else 'پایان مسابقه');self.feedback.setText(result)
        if s['phase']=='paused':self.feedback.setText('مسابقه متوقف است')
        host=isinstance(self.session,HostSession);allowed={'pause':playing,'resume':s['phase']=='paused','finish':s['phase'] in ('playing','paused'),'restart':s['phase']=='finished','replay':s['phase']=='finished'}
        for c,b in self.controls.items():b.setVisible(host and (not hasattr(self.session,"token") or c in ("pause","resume")));b.setEnabled(host and allowed[c])

def practice_words(parent):
    setup=QDialog(parent);setup.setWindowTitle('تمرین باغ واژه‌ها');layout=QVBoxLayout(setup);levels=QComboBox();maps=QComboBox()
    for i,l in enumerate(LEVELS):levels.addItem('مرحله '+fa_number(i+1)+' • '+fa_number(len(l['letters']))+' حرف',i)
    for i,name in enumerate(MAP_NAMES):maps.addItem(name,i)
    layout.addWidget(QLabel('مرحله'));layout.addWidget(levels);layout.addWidget(QLabel('محیط'));layout.addWidget(maps);start=QPushButton('شروع تمرین');start.clicked.connect(setup.accept);layout.addWidget(start)
    if setup.exec()!=QDialog.DialogCode.Accepted:return
    d=QDialog(parent);d.setWindowTitle('تمرین باغ واژه‌ها');d.resize(1050,760);v=QVBoxLayout(d);panel=WordsPanel();v.addWidget(panel,1);b=QPushButton('بازگشت');b.clicked.connect(d.accept);v.addWidget(b);panel.bind(HostSession('local',(0,),game='words',practice=True,words_mode='cooperative',words_level=levels.currentData(),map_index=maps.currentData()),0,{0:'شما'},True);d.exec();panel.bind(None);d.deleteLater()
