from dataclasses import dataclass
import socket, threading, time, select, secrets, queue
from .protocol import (encode,decode,send,Frames,ProtocolError,MAX_TCP,MAX_UDP,DISCOVERY_PORT,GAME_PORT,ipv4,valid_port,valid_text)
from .interfaces import discovery_targets

@dataclass(frozen=True)
class Room:
    id: str
    name: str
    ip: str
    port: int
    players: int
    capacity: int

def udp_socket(bind='0.0.0.0',port=0,broadcast=False):
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try:
        if broadcast: s.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
        s.bind((bind,port)); return s
    except BaseException: s.close(); raise

def discover(bind='0.0.0.0',port=DISCOVERY_PORT,timeout=1.2,targets=None,cancel=None):
    nonce=secrets.token_hex(12); found={}; deadline=time.monotonic()+timeout
    with udp_socket(bind,broadcast=True) as s:
        dest=discovery_targets(bind) if targets is None else targets
        next_send=0
        while time.monotonic()<deadline and not (cancel and cancel.is_set()):
            now=time.monotonic()
            if now>=next_send:
                for ip in dest:
                    try: s.sendto(encode('discover',nonce=nonce),(ip,port))
                    except OSError: pass
                next_send=now+.35
            s.settimeout(max(.001,min(.1,deadline-now)))
            try: raw,addr=s.recvfrom(MAX_UDP+1)
            except socket.timeout: continue
            except OSError: continue
            try: m=decode(raw,MAX_UDP)
            except ProtocolError: continue
            if m.get('type')!='room' or m.get('nonce')!=nonce: continue
            rid,name,p,n,cap=(m.get(k) for k in ('id','name','port','players','capacity'))
            if not valid_text(rid,64) or not valid_text(name) or not valid_port(p) or type(n)is not int or type(cap)is not int or not 1<=n<=cap<=4: continue
            # Use source IP rather than trusting an advertised address.
            found[rid]=Room(rid,name,addr[0],p,n,cap)
    return sorted(found.values(),key=lambda r:(r.name,r.ip))

def payload_bytes(transport,payload,token='0'*48):
    if transport not in ('tcp','udp') or not isinstance(payload,dict): raise ValueError('داده یا مسیر نامعتبر')
    raw=encode('payload',payload=payload,**({'token':token} if transport=='udp' else {}))
    if len(raw)>(MAX_TCP if transport=='tcp' else MAX_UDP): raise ValueError('داده بیش از اندازه مجاز است')
    return raw

def deliver(inbox,transport,peer,payload):
    if not isinstance(payload,dict): raise ProtocolError('داده نامعتبر')
    try: inbox.put_nowait((transport,peer,payload))
    except queue.Full:
        if transport=='tcp': raise ProtocolError('صف دریافت پر است')

class Host:
    def __init__(self,name='اتاق آزمایشی',bind='0.0.0.0',port=GAME_PORT,discovery_port=DISCOVERY_PORT,capacity=4,idle=6):
        if not valid_text(name) or type(capacity)is not int or not 2<=capacity<=4: raise ValueError('تنظیمات اتاق نامعتبر')
        self.name=name; self.bind=bind; self.capacity=capacity; self.id=secrets.token_hex(12); self.idle=idle
        self.stop_event=threading.Event(); self.lock=threading.Lock(); self.admission_open=True; self.sessions={}; self.outboxes={}; self.endpoints={}; self.messages=queue.Queue(maxsize=256); self.connections=set(); self.workers=set(); self.events=queue.Queue(maxsize=256)
        self.tcp=socket.socket(socket.AF_INET,socket.SOCK_STREAM); self.udp=None; self.discovery=None
        try:
            if hasattr(socket,'SO_EXCLUSIVEADDRUSE'): self.tcp.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            else: self.tcp.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            self.tcp.bind((bind,port)); self.port=self.tcp.getsockname()[1]; self.tcp.listen(8); self.tcp.settimeout(.2)
            self.udp=udp_socket(bind,self.port); self.discovery=udp_socket('0.0.0.0',discovery_port); self.discovery_port=self.discovery.getsockname()[1]
        except BaseException:
            for s in (self.tcp,self.udp,self.discovery):
                if s: s.close()
            raise
        self.threads=[threading.Thread(target=f,daemon=True) for f in (self._accept,self._datagrams)]
        for t in self.threads: t.start()
    def count(self):
        with self.lock: return len(self.sessions)+1
    def peers(self):
        with self.lock: return {token:name for token,(_,name) in self.sessions.items()}
    def send_payload(self,peer,transport,payload):
        raw=payload_bytes(transport,payload,peer)
        with self.lock:
            if peer not in self.sessions: return False
            if transport=='tcp':
                try: self.outboxes[peer].put_nowait(raw); return True
                except queue.Full: return False
            endpoint=self.endpoints.get(peer)
        if not endpoint: return False
        try: self.udp.sendto(raw,endpoint); return True
        except OSError: return False
    def _event(self,kind,value):
        try: self.events.put_nowait((kind,value))
        except queue.Full: pass
    def _accept(self):
        while not self.stop_event.is_set():
            try: conn,addr=self.tcp.accept()
            except socket.timeout: continue
            except OSError: break
            conn.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1); conn.settimeout(.05)
            with self.lock:
                if self.stop_event.is_set() or len(self.connections)>=12: conn.close(); continue
                self.connections.add(conn)
                t=threading.Thread(target=self._peer,args=(conn,addr),daemon=True); self.workers.add(t); t.start()
    def _peer(self,conn,addr):
        token=None; name=''; frames=Frames(); last=time.monotonic()
        try:
            while not self.stop_event.is_set() and time.monotonic()-last<self.idle:
                if token:
                    with self.lock: out=self.outboxes[token]
                    for _ in range(16):
                        try: raw=out.get_nowait()
                        except queue.Empty: break
                        conn.sendall(raw+b'\n')
                try: data=conn.recv(4096)
                except socket.timeout: continue
                if not data: break
                for m in frames.feed(data):
                    kind=m['type']
                    if token is None:
                        if kind!='hello' or not valid_text(m.get('name'),24): raise ProtocolError('ورود نامعتبر')
                        name=m['name']; new=secrets.token_hex(24)
                        with self.lock:
                            full=len(self.sessions)>=self.capacity-1
                            closed=not self.admission_open
                            if not full and not closed: token=new; self.sessions[token]=(addr[0],name); self.outboxes[token]=queue.Queue(maxsize=128)
                        if full or closed: send(conn,'reject',reason='closed' if closed else 'full'); return
                        send(conn,'welcome',token=token,id=self.id,name=self.name,port=self.port); self._event('join',name); last=time.monotonic()
                    elif kind=='ping' and type(m.get('seq')) is int:
                        send(conn,'pong',seq=m['seq']); last=time.monotonic()
                    elif kind=='payload': deliver(self.messages,'tcp',token,m.get('payload'))
                    elif kind=='bye': return
                    else: raise ProtocolError('فرمان نامعتبر')
        except (OSError,ProtocolError): pass
        finally:
            with self.lock:
                if token: self.sessions.pop(token,None); self.outboxes.pop(token,None); self.endpoints.pop(token,None)
                self.connections.discard(conn); self.workers.discard(threading.current_thread())
            conn.close()
            if token: self._event('leave',name)
    def _datagrams(self):
        while not self.stop_event.is_set():
            try: ready,_,_=select.select([self.discovery,self.udp],[],[],.2)
            except (OSError,ValueError): break
            for s in ready:
                try:
                    raw,addr=s.recvfrom(MAX_UDP+1); m=decode(raw,MAX_UDP)
                    if s is self.discovery and m['type']=='discover' and valid_text(m.get('nonce'),64):
                        with self.lock: opened=self.admission_open; count=len(self.sessions)+1; capacity=self.capacity
                        if opened: self.udp.sendto(encode('room',nonce=m['nonce'],id=self.id,name=self.name,port=self.port,players=count,capacity=capacity),addr)
                    elif s is self.udp and isinstance(m.get('token'),str):
                        token=m['token']; kind=m['type']
                        with self.lock:
                            session=self.sessions.get(token)
                            valid=bool(session and session[0]==addr[0])
                            if valid and kind=='probe' and type(m.get('seq')) is int: self.endpoints[token]=addr
                            endpoint=self.endpoints.get(token)
                        if valid and endpoint==addr:
                            if kind=='probe' and type(m.get('seq')) is int: self.udp.sendto(encode('probe_ack',seq=m['seq'],token=token),addr)
                            elif kind=='payload': deliver(self.messages,'udp',token,m.get('payload'))
                except (OSError,ProtocolError): continue
    def close(self):
        self.stop_event.set()
        for s in (self.tcp,self.udp,self.discovery): s.close()
        with self.lock: conns=list(self.connections); workers=list(self.workers)
        for s in conns:
            try: s.shutdown(socket.SHUT_RDWR)
            except OSError: pass
        for t in self.threads+workers: t.join(timeout=.5)

class Client:
    """One background connection; state snapshots can be read from any thread."""
    def __init__(self,ip,port=GAME_PORT,name='بازیکن',bind='0.0.0.0',interval=1,idle=6,retries=3):
        self.ip=ipv4(ip)
        if not valid_port(port) or not valid_text(name,24): raise ValueError('تنظیمات اتصال نامعتبر')
        self.port=port; self.name=name; self.bind=bind; self.interval=interval; self.idle=idle; self.retries=retries
        self.lock=threading.Lock(); self.stop_event=threading.Event(); self.state={'status':'connecting','tcp_ms':None,'udp_ms':None,'room':'','reason':'','attempt':0,'udp_sent':0,'udp_received':0,'session':0}
        self.messages=queue.Queue(maxsize=256); self.outbox=queue.Queue(maxsize=128)
        self.thread=threading.Thread(target=self._run,daemon=True); self.thread.start()
    def _set(self,**changes):
        with self.lock: self.state.update(changes)
    def snapshot(self):
        with self.lock: return dict(self.state)
    def send_payload(self,transport,payload):
        raw=payload_bytes(transport,payload)
        with self.lock:
            if self.state['status']!='connected': return False
            try: self.outbox.put_nowait((transport,raw)); return True
            except queue.Full: return False
    def _run(self):
        attempt=0
        while not self.stop_event.is_set():
            self._set(status='connecting' if not attempt else 'reconnecting',attempt=attempt,tcp_ms=None,udp_ms=None,udp_sent=0,udp_received=0,room='')
            for q in (self.outbox,self.messages):
                while True:
                    try: q.get_nowait()
                    except queue.Empty: break
            reason='network'; previous_session=self.snapshot()['session']
            try: reason=self._session()
            except (OSError,ProtocolError): pass
            if self.stop_event.is_set(): break
            if self.snapshot()['session']>previous_session:attempt=0
            if reason in ('full','closed') or attempt>=self.retries:
                self._set(status='disconnected',reason=reason,tcp_ms=None,udp_ms=None); return
            attempt+=1; self._set(status='reconnecting',reason=reason,tcp_ms=None,udp_ms=None,attempt=attempt)
            self.stop_event.wait(min(attempt,3))
        self._set(status='disconnected',reason='stopped',tcp_ms=None,udp_ms=None)
    def _session(self):
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as tcp, udp_socket(self.bind) as udp:
            tcp.settimeout(min(2,self.idle)); tcp.bind((self.bind,0)); tcp.connect((self.ip,self.port)); tcp.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1); tcp.settimeout(.4)
            udp.connect((self.ip,self.port)); send(tcp,'hello',name=self.name); frames=Frames(); token=None; last=time.monotonic(); next_ping=last; seq=0; tp={}; up={}; sent=received=0
            while not self.stop_event.is_set():
                now=time.monotonic()
                if now-last>=self.idle: return 'timeout'
                if token and now>=next_ping:
                    seq+=1; tp[seq]=now; up[seq]=now; send(tcp,'ping',seq=seq)
                    try: udp.send(encode('probe',token=token,seq=seq)); sent+=1
                    except OSError: pass
                    self._set(udp_sent=sent); next_ping=now+self.interval
                    tp={k:v for k,v in tp.items() if now-v<self.idle}; up={k:v for k,v in up.items() if now-v<self.idle}
                    if len(up)>=max(2,int(3/self.interval)): self._set(udp_ms=None)
                if token:
                    for _ in range(16):
                        try: transport,raw=self.outbox.get_nowait()
                        except queue.Empty: break
                        if transport=='tcp': tcp.sendall(raw+b'\n')
                        else:
                            try: udp.send(payload_bytes('udp',decode(raw,MAX_UDP)['payload'],token))
                            except OSError: pass
                ready,_,_=select.select([tcp,udp],[],[],.1)
                if tcp in ready:
                    data=tcp.recv(4096)
                    if not data: return 'network'
                    for m in frames.feed(data):
                        kind=m['type']
                        if not token:
                            if kind=='reject': return m['reason'] if m.get('reason') in ('full','closed') else 'network'
                            if kind!='welcome' or not valid_text(m.get('token'),48) or len(m['token'])!=48 or any(c not in '0123456789abcdef' for c in m['token']) or not valid_text(m.get('name')): raise ProtocolError('پاسخ ورود نامعتبر')
                            token=m['token']; last=time.monotonic(); self._set(status='connected',room=m['name'],reason='',session=self.snapshot()['session']+1)
                        elif kind=='pong' and type(m.get('seq')) is int and m['seq'] in tp:
                            last=time.monotonic(); self._set(tcp_ms=round((last-tp.pop(m['seq']))*1000,1))
                        elif kind=='payload': deliver(self.messages,'tcp','host',m.get('payload'))
                if udp in ready:
                    try: m=decode(udp.recv(MAX_UDP+1),MAX_UDP)
                    except (ProtocolError,OSError): continue
                    if token and m['type']=='probe_ack' and m.get('token')==token and type(m.get('seq')) is int and m['seq'] in up:
                        received+=1; self._set(udp_ms=round((time.monotonic()-up.pop(m['seq']))*1000,1),udp_received=received)
                    elif token and m['type']=='payload' and m.get('token')==token: deliver(self.messages,'udp','host',m.get('payload'))
            if token:
                try: send(tcp,'bye')
                except OSError: pass
        return 'stopped'
    def close(self): self.stop_event.set(); self.thread.join(timeout=2.5)
