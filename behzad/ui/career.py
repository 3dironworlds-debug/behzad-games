"""Persian offline career hub. Legacy practice and LAN entry points stay available."""
import random
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QMessageBox,QScrollArea,QWidget
from behzad.core.career import Career,Cup,IDS,CHAPTERS,STORIES,GEAR,SKINS,COOP,chapter,outcome
from behzad.core.registry import GAMES,get_game
from behzad.core.resources import asset
from behzad.core.adventure import story, map_names, avatar_names, avatar, field, DATA
from behzad.game2d.career import CareerSession
from behzad.game2d.mastery import MasterySession
from behzad.core.mastery import ROLES, ROLE_HELP, UPGRADE_COST, mission_text
from .arena import ArenaPanel
from .words import WordsPanel

def run_round(parent,session,title):
    d=QDialog(parent);d.setWindowTitle(title);d.resize(1080,780);v=QVBoxLayout(d)
    title_label=QLabel(title);title_label.setWordWrap(True);title_label.setObjectName('section');v.addWidget(title_label)
    chapter_info=story(session.game,session.level) if session.level and session.adventure else None
    if chapter_info:
        briefing=QLabel(chapter_info['intro']+'\nمأموریت: '+chapter_info['mission']);briefing.setWordWrap(True);v.addWidget(briefing)
    mastery=getattr(session,'role',None) is not None
    mission_label=QLabel('');mission_label.setWordWrap(True)
    if mastery:v.addWidget(mission_label)
    panel=WordsPanel() if session.game=='words' else ArenaPanel();v.addWidget(panel,1)
    bar=QHBoxLayout();v.addLayout(bar);result=QLabel('');result.setWordWrap(True);v.addWidget(result)
    names={0:'بازیکن اول' if session.two else 'شما',1:'بازیکن دوم' if session.two else 'همراه رایانه‌ای' if session.game in COOP else 'حریف رایانه‌ای'}
    panel.bind(session,0,names,True)
    for key in ('finish','restart','replay'):panel.controls[key].hide()
    if session.two and session.game=='words':
        turn=QPushButton('نوبت بازیکن دوم');bar.addWidget(turn)
        def switch():
            session.active_word_slot=1-session.active_word_slot;panel.slot=session.active_word_slot;panel.canvas.slot=panel.slot;panel.last_ack=0;panel.entry.clear();panel.feedback.clear();panel.canvas.active=False;panel.canvas.drag=[];panel.canvas.pointer=None;turn.setText('نوبت بازیکن '+('اول' if panel.slot else 'دوم'));panel.refresh()
        turn.clicked.connect(switch)
    elif session.two:
        result.setText('بازیکن اول: W A S D و Space | بازیکن دوم: جهت‌ها و Enter | دو دسته XInput نیز قابل استفاده‌اند.')
    else:
        assist=QPushButton('قدرت: زمان اضافه');bar.addWidget(assist)
        restore=QPushButton('قدرت: بازیابی توان / راهنما');bar.addWidget(restore)
        def power(kind):
            if session.power(kind):
                exhausted=session.used>=session.power_limit if mastery else True
                assist.setEnabled(not exhausted);restore.setEnabled(not exhausted)
                if exhausted:assist.setText('قدرت مصرف شد')
                from .audio import play
                play('power');result.setText('قدرت ویژه فعال شد.')
            else:result.setText('اکنون بازیابی قابل استفاده نیست؛ هنوز قدرت مصرف نشده است.')
            if session.game!='words':panel.canvas.setFocus()
        assist.clicked.connect(lambda:power('time'));restore.clicked.connect(lambda:power('restore'))
        if mastery and session.level==4:assist.setEnabled(False);restore.setEnabled(False)
    close=QPushButton('بازگشت / انصراف');bar.addWidget(close);close.clicked.connect(d.accept)
    def refresh():
        s=session.snapshot()
        if mastery:
            m=s['mastery'];mission_label.setText(mission_text(session.game,session.level)+f' | پیشرفت: {m["progress"]}/{m["target"]} | توان: {m["used"]}/{m["limit"]} | کلاس: {m["skill"]} | دشواری: {m["difficulty"]+1}'+(' | '+m['elite'] if m['elite'] else ''))
        if s['phase']=='finished':
            close.setText('ثبت نتیجه و بازگشت');out=outcome(s)[0];result.setText({'win':'پیروزی بازیکن اول','draw':'نتیجه مساوی','loss':'هدف کامل نشد / پیروزی حریف'}[out]+('\n'+chapter_info['ending'] if chapter_info and out=='win' and (not mastery or s['mastery']['complete']) else '')+('\nمأموریت پیشرفته کامل شد.' if mastery and s['mastery']['complete'] else '\nشرط مأموریت پیشرفته کامل نشد.' if mastery else ''))
    timer=QTimer(d);timer.setInterval(100);timer.timeout.connect(refresh);timer.start()
    for b in d.findChildren(QPushButton):b.setAutoDefault(False);b.setDefault(False)
    if session.game!='words':QTimer.singleShot(0,panel.canvas.setFocus)
    d.exec();timer.stop();s=session.snapshot();panel.bind(None);d.deleteLater()
    return s if s['phase']=='finished' else None

class CareerHub(QDialog):
    def __init__(self,parent,game=None):
        super().__init__(parent);self.setWindowTitle('باشگاه قهرمانان بهزاد');self.resize(750,770);self.profile=Career(name=parent.settings.player_name)
        outer=QVBoxLayout(self);scroll=QScrollArea();scroll.setWidgetResizable(True);outer.addWidget(scroll);content=QWidget();scroll.setWidget(content);v=QVBoxLayout(content)
        title=QLabel('باشگاه قهرمانان بهزاد');title.setObjectName('heading');v.addWidget(title);self.summary=QLabel();self.summary.setWordWrap(True);v.addWidget(self.summary)
        self.games=QComboBox();self.games.setAccessibleName('انتخاب بازی')
        for g in GAMES:self.games.addItem(g.title,g.id)
        if game in IDS:self.games.setCurrentIndex(self.games.findData(game))
        v.addWidget(self.games);self.cover=QLabel();self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter);self.cover.setMinimumHeight(168);v.addWidget(self.cover)
        self.story=QLabel();self.story.setWordWrap(True);v.addWidget(self.story);self.stats=QLabel();self.stats.setWordWrap(True);v.addWidget(self.stats)
        self.level=QComboBox();self.level.setAccessibleName('مرحله داستانی');v.addWidget(self.level)
        self.mode=QComboBox();self.mode.addItem('داستان و مراحل','story');self.mode.addItem('مأموریت پیشرفته','mastery');self.mode.addItem('تمرین تطبیقی','adaptive');self.mode.addItem('دونفره روی یک رایانه','two');v.addWidget(self.mode)
        self.maps=QComboBox();self.maps.addItems(['محیط اول','محیط دوم','محیط سوم','محیط چهارم','محیط پنجم']);v.addWidget(self.maps)
        self.gear=QComboBox();self.gear.addItems(GEAR);v.addWidget(self.gear);buy=QPushButton('باز کردن تجهیز انتخابی • ۱۵ سکه');buy.clicked.connect(self.buy);v.addWidget(buy)
        self.skin=QComboBox();self.skin.addItems(SKINS);self.skin.setCurrentIndex(self.profile.skin);v.addWidget(self.skin);self.model_preview=QLabel();self.model_preview.setAlignment(Qt.AlignmentFlag.AlignCenter);self.model_preview.setMinimumHeight(85);v.addWidget(self.model_preview)
        self.role=QComboBox();self.role.addItems(ROLES);v.addWidget(self.role);self.role_hint=QLabel();self.role_hint.setWordWrap(True);v.addWidget(self.role_hint);self.role.currentIndexChanged.connect(self.refresh_role)
        self.upgrade_button=QPushButton();self.upgrade_button.clicked.connect(self.buy_upgrade);v.addWidget(self.upgrade_button)
        note=QLabel('تجهیز زمان اضافه: ۱۵ ثانیه. تجهیز آماده‌سازی: کاهش زمان بازیابی در بازی‌های دارای cooldown، بازیابی نیترو ماشین یا یک راهنمای اضافه در باغ واژه‌ها. سه طرح مستقل برای قهرمان اول در هر بازی وجود دارد؛ در باغ واژه‌ها شخصیت راهنما است. ظاهر به تنهایی ویژگی فیزیکی را تغییر نمی‌دهد؛ در مأموریت پیشرفته کلاس مستقل و ابزار چندسطحی، قابلیت بازی را تغییر می‌دهند. باغ واژه‌ها از یک ماوس و نوبت دستی استفاده می‌کند.');note.setWordWrap(True);v.addWidget(note)
        self.start=QPushButton('شروع بازی انتخابی');self.start.setObjectName('primary');self.start.clicked.connect(self.launch);v.addWidget(self.start)
        cup=QPushButton('جام بهزاد • پنج بازی متفاوت');cup.clicked.connect(self.cup);v.addWidget(cup);self.cup_result=QLabel();self.cup_result.setWordWrap(True);v.addWidget(self.cup_result)
        close=QPushButton('بازگشت');close.clicked.connect(self.reject);v.addWidget(close);self.games.currentIndexChanged.connect(self.refresh);self.mode.currentIndexChanged.connect(self.refresh_mode);self.level.currentIndexChanged.connect(self.refresh_briefing);self.maps.currentIndexChanged.connect(self.refresh_briefing);self.skin.currentIndexChanged.connect(self.refresh_briefing);self.refresh()
    def persist(self):
        try:self.profile.save();return True
        except OSError as e:QMessageBox.warning(self,'ذخیره پیشرفت',str(e));return False
    def refresh_role(self,*_):
        game=self.games.currentData();tier=self.profile.upgrades.get(game,0);self.role_hint.setText(ROLE_HELP[max(0,self.role.currentIndex())]+f' | سطح ارتقا: {tier}/۳')
        self.upgrade_button.setText('ارتقای ابزار • '+str(UPGRADE_COST[tier])+' سکه' if tier<3 else 'تمام ارتقاها آزاد شده‌اند');self.upgrade_button.setEnabled(tier<3 and self.mode.currentData()=='mastery')
    def buy_upgrade(self):
        if self.profile.upgrade(self.games.currentData()):self.persist();self.refresh()
        else:QMessageBox.information(self,'ارتقا','سکه کافی نیست یا ارتقا کامل شده است.')
    def load_levels(self):
        game=self.games.currentData();old=self.level.currentData();cleared=self.profile.mastery.get(game,0) if self.mode.currentData()=='mastery' else self.profile.stats(game)['cleared']
        self.level.blockSignals(True);self.level.clear()
        for n in range(1,min(5,cleared+1)+1):self.level.addItem(f'{n}. {story(game,n)["title"]}',n)
        self.level.setCurrentIndex(self.level.count()-1 if old is None else max(0,self.level.findData(old)));self.level.blockSignals(False)
    def refresh_mode(self,*_):
        mode=self.mode.currentData();self.load_levels();self.level.setEnabled(mode in ('story','mastery'));self.maps.setEnabled(mode not in ('story','mastery'));self.gear.setEnabled(mode!='two');self.skin.setEnabled(True);self.role.setVisible(mode=='mastery');self.role_hint.setVisible(mode=='mastery');self.upgrade_button.setVisible(mode=='mastery');self.refresh_role();self.refresh_briefing()
    def refresh(self,*_):
        game=self.games.currentData();g=get_game(game);stats=self.profile.stats(game);self.summary.setText(f'سکه: {self.profile.coins}   |   جام‌های قهرمانی: {self.profile.cups}'+('   |   '+self.profile.warning if self.profile.warning else ''))
        self.story.setText(DATA[game][0])
        self.stats.setText(f'مسابقه: {stats["played"]} | برد: {stats["wins"]} | باخت: {stats["losses"]} | مساوی: {stats["draws"]} | رکورد: {stats["best"]}\nفصل‌های تکمیل‌شده: {stats["cleared"]}/۵ | مأموریت پیشرفته: {self.profile.mastery.get(game,0)}/۵\nمدال‌ها: '+('، '.join(self.profile.medals(game)) or 'هنوز مدالی ندارید'))
        self.load_levels()
        idx=max(0,self.maps.currentIndex());self.maps.blockSignals(True);self.maps.clear();self.maps.addItems(['محیط اول بازطراحی‌شده','محیط دوم بازطراحی‌شده','محیط سوم بازطراحی‌شده',*map_names(game)]);self.maps.setCurrentIndex(min(idx,4));self.maps.blockSignals(False)
        idx=self.profile.skin;self.skin.blockSignals(True);self.skin.clear();self.skin.addItems(avatar_names(game));self.skin.setCurrentIndex(idx);self.skin.blockSignals(False);self.refresh_mode()
    def refresh_briefing(self,*_):
        game=self.games.currentData();level=self.level.currentData();skin=self.skin.currentIndex()
        if game not in IDS or skin<0:return
        if self.mode.currentData() in ('story','mastery') and level:
            info=story(game,level);self.story.setText(info['intro']+'\nمأموریت: '+info['mission']+('\n'+mission_text(game,level) if self.mode.currentData()=='mastery' else ''));idx=level-1
        else:
            idx=max(0,self.maps.currentIndex());self.story.setText(DATA[game][0]+('\nمیدان: '+map_names(game)[idx-3] if idx>=3 else ''))
        pix=QPixmap(str(asset(field(game,idx))));self.cover.setPixmap(pix.scaled(430,180,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        pix=QPixmap(str(asset(avatar(game,skin))));self.model_preview.setPixmap(pix.scaled(92,92,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def buy(self):
        i=self.gear.currentIndex()
        if self.profile.buy(i):self.persist();self.refresh();QMessageBox.information(self,'تجهیزات','تجهیز باز شد.')
        else:QMessageBox.information(self,'تجهیزات','تجهیز از قبل باز است یا سکه کافی نیست.')
    def launch(self):
        game=self.games.currentData();mode=self.mode.currentData();gear=self.gear.currentIndex();skin=self.skin.currentIndex()
        if mode!='two' and gear not in self.profile.gear:QMessageBox.information(self,'تجهیزات','ابتدا تجهیز را باز کنید.');return
        self.profile.skin=skin;level=self.level.currentData() if mode in ('story','mastery') else 0
        s=MasterySession(game,level=level,gear=gear,skin=skin,role=self.role.currentIndex(),upgrade=self.profile.upgrades.get(game,0)) if mode=='mastery' else CareerSession(game,two=mode=='two',level=level,map_index=self.maps.currentIndex(),difficulty=self.profile.adaptive(game),gear=gear,skin=skin,adventure=True)
        state=run_round(self,s,get_game(game).title+' • '+(story(game,level)['title'] if level else map_names(game)[s.field_index-3] if s.field_index>=3 else 'مسابقه محلی'))
        if state and mode!='two':
            if mode=='mastery':self.profile.record_mastery(game,state,s.token,level)
            else:self.profile.record(game,state,s.token,level)
            self.persist()
        self.refresh()
    def cup(self):
        games=random.sample(list(IDS),5);cup=Cup(games)
        if QMessageBox.question(self,'جام بهزاد','پنج مسابقه: '+ '، '.join(get_game(g).title for g in games)+'\nبرد ۳، مساوی ۱؛ قهرمانی با حداقل ۱۰ امتیاز. شروع؟')!=QMessageBox.StandardButton.Yes:return
        while cup.next_game:
            game=cup.next_game;s=CareerSession(game,difficulty=1,skin=self.profile.skin,adventure=True,map_index=random.randrange(5))
            result=run_round(self,s,f'جام بهزاد • دور {len(cup.results)+1}/۵ • {get_game(game).title}')
            if not result:break
            cup.add(result);self.profile.record(game,result,s.token);self.persist()
        if cup.won:self.profile.cups+=1;self.profile.coins+=20;self.persist()
        self.cup_result.setText(f'جام: {len(cup.results)} از ۵ مسابقه | امتیاز {cup.points}/۱۵ | '+('قهرمانی!' if cup.won else 'تکمیل نشد' if len(cup.results)<5 else 'پایان جام'))
        self.refresh()
