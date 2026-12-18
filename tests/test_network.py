import socket, time, unittest, threading, queue
from behzad.network import Host,Client,discover,interfaces
from behzad.network.protocol import encode,decode,Frames,ProtocolError,MAX_TCP,MAX_UDP,ipv4,send
from behzad.network.engine import payload_bytes

def wait_for(fn,timeout=4):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        value=fn()
        if value: return value
        time.sleep(.025)
    raise AssertionError('مهلت آزمون پایان یافت')

class ProtocolTests(unittest.TestCase):
    def test_fragmentation(self):
        f=Frames(); a=encode('hello',name='بهزاد')+b'\n'; b=encode('ping',seq=9)+b'\n'
        self.assertEqual(f.feed(a[:5]),[]); self.assertEqual([x['type'] for x in f.feed(a[5:]+b)],['hello','ping'])
    def test_invalid_messages(self):
        for raw in (b'[]',b'{}',b'\xff',b'{"magic":"BEHZAD-LAN","v":true,"type":"hello"}',b'{"magic":"BEHZAD-LAN","v":1,"type":"x","a":NaN}'):
            with self.assertRaises(ProtocolError): decode(raw)
        with self.assertRaises(ProtocolError): Frames().feed(b'x'*(MAX_TCP+1))
        with self.assertRaises(ProtocolError): decode(b'x'*(MAX_UDP+1),MAX_UDP)
    def test_ipv4_and_payload_bounds(self):
        self.assertEqual(ipv4('127.0.0.1'),'127.0.0.1')
        for bad in ('example.com','::1','0.0.0.0','224.0.0.1','255.255.255.255'):
            with self.assertRaises(ValueError): ipv4(bad)
        with self.assertRaises(ValueError): payload_bytes('udp',{'text':'x'*1300})
    def test_interfaces(self):
        self.assertTrue(any(i.loopback for i in interfaces()))

class SocketTests(unittest.TestCase):
    def setUp(self):
        self.host=Host('اتاق فارسی',bind='127.0.0.1',port=0,discovery_port=0,capacity=3,idle=1.5)
        self.addCleanup(self.host.close)
    def client(self,**kwargs):
        c=Client('127.0.0.1',self.host.port,interval=.1,idle=1.5,retries=0,**kwargs); self.addCleanup(c.close); return c
    def connected(self,c): return wait_for(lambda:c.snapshot()['udp_received']>0 and c.snapshot()['tcp_ms'] is not None)
    def test_discovery_deduplicates(self):
        rooms=discover('127.0.0.1',self.host.discovery_port,.65)
        self.assertEqual(len(rooms),1); self.assertEqual(rooms[0].name,'اتاق فارسی'); self.assertEqual(rooms[0].port,self.host.port); self.assertEqual(rooms[0].players,1)
    def test_discovery_cancel(self):
        cancel=threading.Event(); cancel.set(); start=time.monotonic(); self.assertEqual(discover('127.0.0.1',self.host.discovery_port,3,cancel=cancel),[]); self.assertLess(time.monotonic()-start,.5)
    def test_tcp_udp_latency(self):
        c=self.client(name='مهمان'); self.connected(c); s=c.snapshot(); self.assertEqual(s['status'],'connected'); self.assertGreaterEqual(s['udp_ms'],0); self.assertGreaterEqual(s['tcp_ms'],0); self.assertEqual(self.host.count(),2)
        c.close(); wait_for(lambda:self.host.count()==1)
    def test_bidirectional_payload(self):
        c=self.client(); self.connected(c); peer=next(iter(self.host.peers()))
        for transport in ('tcp','udp'):
            self.assertTrue(c.send_payload(transport,{'x':12})); self.assertEqual(self.host.messages.get(timeout=2),(transport,peer,{'x':12}))
            self.assertTrue(self.host.send_payload(peer,transport,{'x':24})); self.assertEqual(c.messages.get(timeout=2),(transport,'host',{'x':24}))
    def test_capacity(self):
        a=self.client(name='اول'); self.connected(a); b=self.client(name='دوم'); self.connected(b); c=self.client(name='سوم'); wait_for(lambda:c.snapshot()['status']=='disconnected'); self.assertEqual(c.snapshot()['reason'],'full'); self.assertEqual(self.host.count(),3)
    def test_host_disconnect(self):
        c=self.client(); self.connected(c); self.host.close(); wait_for(lambda:c.snapshot()['status']=='disconnected'); self.assertIsNone(c.snapshot()['tcp_ms'])
    def test_reconnect_after_host_restart(self):
        port,dp=self.host.port,self.host.discovery_port; c=Client('127.0.0.1',port,interval=.1,idle=1.5,retries=3); self.addCleanup(c.close); self.connected(c); self.host.close(); wait_for(lambda:c.snapshot()['status']=='reconnecting'); h=Host('اتاق تازه','127.0.0.1',port,dp,idle=1.5); self.addCleanup(h.close); wait_for(lambda:c.snapshot()['room']=='اتاق تازه' and c.snapshot()['udp_received']>0,5)
    def test_bad_handshake_and_idle(self):
        with socket.create_connection(('127.0.0.1',self.host.port),1) as s:
            s.sendall(b'{}\n'); s.settimeout(2); self.assertEqual(s.recv(4096),b'')
        with socket.create_connection(('127.0.0.1',self.host.port),1) as s:
            send(s,'hello',name='مهمان'); s.settimeout(3); self.assertEqual(decode(s.recv(4096).strip())['type'],'welcome'); wait_for(lambda:self.host.count()==2); wait_for(lambda:self.host.count()==1,3)
    def test_udp_reject_invalid_token(self):
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.settimeout(.3); s.sendto(encode('probe',token='invalid',seq=1),('127.0.0.1',self.host.port))
            with self.assertRaises(socket.timeout): s.recvfrom(2048)
    def test_busy_port(self):
        with self.assertRaises(OSError): Host('دوم','127.0.0.1',self.host.port,0)

class BroadcastTests(unittest.TestCase):
    def test_directed_broadcast(self):
        candidates=[i for i in interfaces() if not i.loopback and i.broadcast!=i.ip]
        if not candidates: self.skipTest('کارت شبکه غیر از حلقه محلی موجود نیست')
        i=candidates[0]; h=Host('کشف شبکه',port=0,discovery_port=0); self.addCleanup(h.close)
        rooms=discover(i.ip,h.discovery_port,.8,targets=[i.broadcast]); self.assertTrue(any(r.id==h.id for r in rooms))
        c=Client(i.ip,h.port,bind=i.ip,interval=.1,retries=0); self.addCleanup(c.close); wait_for(lambda:c.snapshot()['udp_received']>0)
