import threading, queue, time
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QComboBox,QLineEdit,QListWidget,QListWidgetItem,QScrollArea
from behzad.network import Host,Client,discover,interfaces
from behzad.network.protocol import GAME_PORT,ipv4
from behzad.core.menu import fa_number
from .window import label,button,frame
from .lobby import LobbyPanel
from behzad.network.lobby import LobbyHost,LobbyGuest,game_capacity
from behzad.core.registry import GAMES

class NetworkPage(QWidget):
    def __init__(self,player_name):
        super().__init__(); self.player_name=player_name; self.host=None; self.client=None; self.scanning=False; self.scan_job=None; self.cancel=threading.Event(); self.results=queue.Queue(); self.mode=''; self.next_scan=0; self.last_notice=''; self.lobby=None; self.lobby_guest=None
        outer=QVBoxLayout(self); outer.setContentsMargins(3,3,3,3); outer.addWidget(label('اتاق چندنفره','heading'))
        scroll=QScrollArea(); scroll.setWidgetResizable(True); outer.addWidget(scroll,1); content=QWidget(); scroll.setWidget(content); body=QVBoxLayout(content); body.setSpacing(12)
        panel=frame('hero'); col=QVBoxLayout(panel); col.setContentsMargins(18,16,18,16); col.addWidget(label('اتصال بدون اینترنت','section')); col.addWidget(label('کابل، وای‌فای یا هات‌اسپات مشترک','sub'))
        r=QHBoxLayout(); self.adapter=QComboBox(); self.adapter.setAccessibleName('کارت شبکه'); self.refresh=button('تازه‌سازی',self.refresh_adapters); r.addWidget(self.adapter,1); r.addWidget(self.refresh); col.addLayout(r); body.addWidget(panel)
        self.setup_panel=panel; self.host_panel=frame('tile'); h=QVBoxLayout(self.host_panel); h.setContentsMargins(16,16,16,16); h.addWidget(label('ساخت اتاق','section')); self.room_name=QLineEdit('اتاق بهزاد'); self.room_name.setMaxLength(40); self.room_name.setAccessibleName('نام اتاق'); h.addWidget(self.room_name); self.initial_game=QComboBox(); self.initial_game.setAccessibleName('بازی اتاق'); [self.initial_game.addItem(g.title,g.id) for g in GAMES]; h.addWidget(self.initial_game); self.host_action=button('ایجاد اتاق',self.start_host,'primary'); h.addWidget(self.host_action); self.host_info=label('','sub'); h.addWidget(self.host_info); body.addWidget(self.host_panel)
        self.guest_panel=frame('tile'); g=QVBoxLayout(self.guest_panel); g.setContentsMargins(16,16,16,16); g.addWidget(label('جستجوی اتاق‌ها','section')); self.scan_action=button('جستجوی خودکار',self.toggle_scan,'secondary'); g.addWidget(self.scan_action); self.rooms=QListWidget(); self.rooms.setStyleSheet('QListWidget {background:#111a2e; border:1px solid #53688b; border-radius:10px; padding:6px;} QListWidget::item {padding:8px;} QListWidget::item:selected {background:#46417b;}'); self.rooms.setMinimumHeight(110); g.addWidget(self.rooms); self.rooms.itemDoubleClicked.connect(lambda _:self.connect_selected()); self.connect_action=button('اتصال به اتاق انتخاب‌شده',self.connect_selected,'primary'); g.addWidget(self.connect_action); r=QHBoxLayout(); self.ip=QLineEdit(); self.ip.setLayoutDirection(Qt.LayoutDirection.LeftToRight); self.ip.setPlaceholderText('192.168.1.10'); self.ip.setAccessibleName('نشانی دستی میزبان'); r.addWidget(self.ip,1); r.addWidget(button('اتصال دستی',self.connect_manual)); g.addLayout(r); body.addWidget(self.guest_panel)
        self.lobby_panel=LobbyPanel(self.select_game,self.set_ready,self.start_match,self.cancel_match,self.stop_all,self.select_pong_mode,self.select_words_mode); body.addWidget(self.lobby_panel); self.lobby_panel.hide(); metrics=frame('tile'); self.metrics=metrics; m=QVBoxLayout(metrics); m.setContentsMargins(16,16,16,16); m.addWidget(label('وضعیت اتصال','section')); self.status=label('آماده','sub'); m.addWidget(self.status); self.address=label('','sub'); m.addWidget(self.address); self.latency=label('تأخیر تی‌سی‌پی: —    |    تأخیر یو‌دی‌پی: —'); m.addWidget(self.latency); self.packets=label('بسته‌های آزمایشی: —','sub'); m.addWidget(self.packets); m.addWidget(button('قطع اتصال و توقف',self.stop_all)); body.addWidget(metrics); body.addStretch()
        self.refresh_adapters(); self.timer=QTimer(self); self.timer.setInterval(75); self.timer.setTimerType(Qt.TimerType.PreciseTimer); self.timer.timeout.connect(self.poll); self.timer.start(); self.fast_timer=QTimer(self); self.fast_timer.setTimerType(Qt.TimerType.PreciseTimer); self.fast_timer.setInterval(16); self.fast_timer.timeout.connect(self.fast_tick); self.open_mode('join',False)
    def fast_tick(self):
        if self.lobby: self.lobby.tick()
        if self.lobby_guest: self.lobby_guest.tick()
    def bind_arena(self,state,session):
        self.metrics.setVisible(not state or state['phase']!='running')
        if state and state['phase']=='running':
            self.lobby_panel.bind_arena(session,state['you'],{p['slot']:p['name'] for p in state['players']})
    def bind(self): return self.adapter.currentData() or '0.0.0.0'
    def refresh_adapters(self):
        if self.host or self.client or self.scanning or (self.scan_job and self.scan_job.is_alive()): return
        prev=self.bind(); self.adapter.clear(); self.adapter.addItem('انتخاب خودکار شبکه','0.0.0.0')
        try:
            for i in interfaces(): self.adapter.addItem(('آزمایش همین دستگاه' if i.loopback else i.name)+' — '+i.ip,i.ip)
        except OSError: self.status.setText('خواندن کارت‌های شبکه ناموفق بود.')
        n=self.adapter.findData(prev); self.adapter.setCurrentIndex(max(0,n))
    def open_mode(self,mode,auto=True):
        if mode!=self.mode:
            self.stop_all(); self.mode=mode; self.host_panel.setVisible(mode=='host'); self.guest_panel.setVisible(mode=='join')
        if mode=='join' and auto and not self.client and not self.scanning: self.toggle_scan()
    def start_host(self):
        if self.host: return
        try:
            ips=[self.bind()] if self.bind()!='0.0.0.0' else [i.ip for i in interfaces() if not i.loopback]
            self.host_ips=' ، '.join(ips) or '127.0.0.1'
            game=self.initial_game.currentData(); name=self.player_name(); self.host=Host(self.room_name.text().strip(),self.bind(),capacity=game_capacity(game)); self.lobby=LobbyHost(self.host,name,game); self.status.setText('اتاق فعال است.'); self.host_action.setEnabled(False); self.room_name.setEnabled(False); self.lock_adapter(True)
        except (OSError,ValueError):
            self.stop_all(); self.status.setText('ساخت اتاق ناموفق بود؛ نشانی شبکه یا اشغال درگاه را بررسی کنید.')
    def lock_adapter(self,value): self.adapter.setEnabled(not value); self.refresh.setEnabled(not value)
    def toggle_scan(self):
        if self.client: return
        if self.scanning:
            self.stop_scan(); self.status.setText('جستجو متوقف شد.'); return
        self.scanning=True; self.next_scan=0; self.scan_action.setText('توقف جستجو'); self.status.setText('در حال جستجوی اتاق‌های شبکه…'); self.lock_adapter(True)
    def stop_scan(self):
        self.scanning=False; self.cancel.set(); self.scan_action.setText('جستجوی خودکار')
        if not self.host and not self.client: self.lock_adapter(False)
    def scan(self):
        self.cancel=threading.Event(); cancel=self.cancel; bind=self.bind()
        def work():
            try: result=discover(bind,cancel=cancel); error=False
            except (OSError,ValueError): result=[]; error=True
            self.results.put((cancel,result,error))
        self.scan_job=threading.Thread(target=work,daemon=True); self.scan_job.start()
    def connect_selected(self):
        item=self.rooms.currentItem()
        if not item: self.status.setText('ابتدا یک اتاق را انتخاب کنید.'); return
        room=item.data(Qt.ItemDataRole.UserRole); self.connect_to(room.ip,room.port)
    def connect_manual(self):
        try: ip=ipv4(self.ip.text().strip())
        except ValueError: self.status.setText('نشانی عددی آی‌پی معتبر وارد کنید.'); return
        self.connect_to(ip,GAME_PORT)
    def connect_to(self,ip,port):
        self.stop_scan()
        if self.client: self.client.close(); self.client=None
        try: self.client=Client(ip,port,self.player_name(),self.bind()); self.lobby_guest=LobbyGuest(self.client); self.lock_adapter(True); self.status.setText('در حال اتصال…'); self.scan_action.setEnabled(False)
        except (OSError,ValueError): self.status.setText('تنظیمات اتصال نامعتبر است.'); self.lock_adapter(False)
    def poll(self):
        if self.host or self.client:
            if not self.fast_timer.isActive():self.fast_timer.start()
        else:self.fast_timer.stop()
        while True:
            try: cancel,rooms,error=self.results.get_nowait()
            except queue.Empty: break
            if cancel is not self.cancel or cancel.is_set() or not self.scanning: continue
            old=self.rooms.currentItem(); key=old.data(Qt.ItemDataRole.UserRole).id if old else None; self.rooms.clear()
            for r in rooms:
                item=QListWidgetItem(f'{r.name}   |   {fa_number(r.players)}/{fa_number(r.capacity)}   |   {r.ip}'); item.setData(Qt.ItemDataRole.UserRole,r); self.rooms.addItem(item)
                if r.id==key: self.rooms.setCurrentItem(item)
            if self.rooms.count() and self.rooms.currentRow()<0: self.rooms.setCurrentRow(0)
            self.status.setText('جستجو ناموفق بود.' if error else f'{fa_number(len(rooms))} اتاق پیدا شد؛ جستجو ادامه دارد.'); self.next_scan=time.monotonic()+1
        if self.scanning and (not self.scan_job or not self.scan_job.is_alive()) and time.monotonic()>=self.next_scan: self.scan()
        if self.host:
            state=self.lobby.snapshot(); self.lobby_panel.render(state,'host'); self.bind_arena(state,self.lobby.arena); self.host_panel.hide(); self.setup_panel.hide()
            self.address.setText(f'بازیکنان: {fa_number(self.host.count())} از {fa_number(self.host.capacity)}\nنشانی میزبان: '+self.host_ips)
            while True:
                try: kind,name=self.host.events.get_nowait()
                except queue.Empty: break
                self.status.setText(name+(' وارد شد.' if kind=='join' else ' خارج شد.'))
        if self.client:
            s=self.client.snapshot(); state=s['status']; texts={'connected':'متصل به '+s['room'],'connecting':'در حال اتصال…','reconnecting':'تلاش برای اتصال مجدد: '+fa_number(s['attempt']),'disconnected':'اتصال قطع شد.'}
            if s['reason']=='full' and state=='disconnected': texts['disconnected']='ظرفیت اتاق تکمیل است.'
            if s['reason']=='closed' and state=='disconnected': texts['disconnected']='مسابقه شروع شده است.'
            lobby_state=self.lobby_guest.snapshot(); self.lobby_panel.render(lobby_state,'join'); self.bind_arena(lobby_state,self.lobby_guest.arena); self.guest_panel.setVisible(not lobby_state); self.setup_panel.setVisible(not lobby_state)
            self.status.setText(texts[state]); fmt=lambda v: '—' if v is None else fa_number(v)+' میلی‌ثانیه'
            self.latency.setText('تأخیر تی‌سی‌پی: '+fmt(s['tcp_ms'])+'    |    تأخیر یو‌دی‌پی: '+fmt(s['udp_ms'])); self.packets.setText('بسته‌های دریافتی / ارسالی: '+fa_number(s['udp_received'])+' / '+fa_number(s['udp_sent']))
            if state=='disconnected': self.scan_action.setEnabled(True); self.client=None; self.lobby_guest=None; self.lock_adapter(False)
    def select_words_mode(self,mode):
        if self.lobby: self.lobby.select_words_mode(mode)
    def select_pong_mode(self,mode):
        if self.lobby: self.lobby.select_pong_mode(mode)
    def select_game(self,game):
        if self.lobby and not self.lobby.select_game(game): self.status.setText('ظرفیت بازی برای تعداد بازیکنان کافی نیست.')
    def set_ready(self,value):
        if self.lobby_guest: self.lobby_guest.ready(value)
    def start_match(self):
        if self.lobby: self.lobby.start()
    def cancel_match(self):
        if self.lobby: self.lobby.cancel()
    def stop_all(self):
        self.stop_scan()
        if self.client: self.client.close(); self.client=None
        if self.host: self.host.close(); self.host=None
        self.lobby=None; self.lobby_guest=None; self.metrics.show(); self.lobby_panel.render(None,self.mode); self.setup_panel.show(); self.host_panel.setVisible(self.mode=='host'); self.guest_panel.setVisible(self.mode=='join'); self.host_action.setEnabled(True); self.room_name.setEnabled(True); self.scan_action.setEnabled(True); self.lock_adapter(False); self.host_info.clear(); self.address.clear(); self.rooms.clear(); self.status.setText('آماده'); self.latency.setText('تأخیر تی‌سی‌پی: —    |    تأخیر یو‌دی‌پی: —'); self.packets.setText('بسته‌های آزمایشی: —')
    def shutdown(self):
        self.fast_timer.stop(); self.timer.stop(); self.stop_all()
        if self.scan_job: self.scan_job.join(timeout=.3)
