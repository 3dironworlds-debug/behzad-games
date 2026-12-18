import importlib.util, math, socket, time, unittest, queue, os
from unittest.mock import patch
from behzad.core.audio import TRACKS,EFFECTS
from behzad.core.registry import GAMES
from behzad.core.qa import Clock, dictionary_audit,audio_audit,simulation,impaired_link
from behzad.game2d.session import HostSession,GuestSession
from behzad.game2d.tanks import Bullet
from behzad.game2d.words import LEVELS
from behzad.network.engine import Host,Client,payload_bytes
from behzad.network.lobby import LobbyGuest,LobbyHost
from behzad.network.protocol import encode,ProtocolError

class QATests(unittest.TestCase):
    def test_dictionary(self):
        d=dictionary_audit();self.assertEqual(d['errors'],[]);self.assertEqual(d['duplicates'],0);self.assertEqual(d['levels'],35)
    def test_audio(self):self.assertEqual(audio_audit(),{'files':len(TRACKS)+len(EFFECTS),'errors':[]})
    def test_simulation_maps(self):
        r=simulation(3);self.assertEqual(len(r),3*len(GAMES));self.assertTrue(all(not v['invalid'] and v['tcp_packets'] for v in r))
    def test_delayed_lossy_link(self):
        for loss in (.25,1.):
            r=impaired_link(loss=loss,seconds=4);self.assertTrue(all(x['final_sync'] and x['snapshots_accepted']>0 for x in r));self.assertTrue(all(x['udp_dropped']==x['udp_sent'] for x in r) if loss==1 else any(x['udp_dropped'] for x in r))
    def test_snapshot_fallback_throttle(self):
        c=Clock();h=HostSession('a'*24,range(4),c,game='tanks');h.world.tick=2**53;h.world.event=2**53-8
        for _ in range(8):h.world.effect(950,520,'respawn')
        h.world.bullets=[Bullet(i%4,940,520,0,0) for i in range(32)];out=[]
        original=h.world.snapshot
        # Artificial padding guarantees an oversized wire message independent of current map.
        h.world.snapshot=lambda:dict(original(),qa_padding='x'*600)
        for i in range(20):
            c.now=i*.051;out.extend(h.packets())
        self.assertLessEqual(len(out),11);self.assertGreaterEqual(len(out),9);self.assertTrue(all(t=='tcp' for t,_ in out))
        h.command('pause');self.assertTrue(any(t=='tcp' and p['state']['phase']=='paused' for t,p in h.packets()))
    def test_old_packet_rejected_before_validation(self):
        h=HostSession('a',(0,1),game='tanks');g=GuestSession('a',(0,1),game='tanks');p=h.packets()[0][1];self.assertTrue(g.receive(p))
        with patch('behzad.game2d.session.valid_tanks',side_effect=AssertionError('duplicate validated')):self.assertFalse(g.receive(p))
    def test_bad_encode(self):
        for obj in [math.nan,object(),'\ud800']:
            with self.assertRaises(ProtocolError):encode('x',value=obj)
    def test_word_backpressure_order(self):
        class Fake:
            def __init__(self):self.messages=queue.Queue();self.accept=False;self.sent=[]
            def snapshot(self):return {'status':'connected','session':1,'tcp_ms':0}
            def send_payload(self,t,p):
                if not self.accept:return False
                self.sent.append(p['seq']);return True
        c=Clock();f=Fake();l=LobbyGuest(f,c);l.session=1;h=HostSession('a',(0,1),c,game='words');g=GuestSession('a',(0,1),c,game='words');g.receive(h.packets()[0][1]);l.arena=g
        self.assertTrue(g.word_action('submit',LEVELS[0]['targets'][0]));self.assertTrue(g.word_action('hint'));l.tick();self.assertEqual([p['seq'] for p in g.word_queue],[1,2]);f.accept=True;l.tick();self.assertEqual(f.sent,[1,2]);self.assertFalse(g.word_queue)
    def test_repeated_guest_reconnect(self):
        h=Host('آزمون','127.0.0.1',0,0,idle=1.5);self.addCleanup(h.close);c=Client('127.0.0.1',h.port,interval=.1,idle=1.5,retries=1);self.addCleanup(c.close);l=LobbyHost(h,'میزبان');g=LobbyGuest(c)
        def wait(fn):
            end=time.monotonic()+5
            while time.monotonic()<end:
                l.tick();g.tick()
                if fn():return
                time.sleep(.025)
            self.fail('اتصال مجدد ناموفق')
        wait(lambda:g.snapshot() and c.snapshot()['session']==1)
        for expected in (2,3):
            g.ready(True);wait(lambda:l.snapshot()['can_start']);
            with h.lock:conns=list(h.connections)
            for sock in conns:sock.shutdown(socket.SHUT_RDWR)
            wait(lambda:g.snapshot() and c.snapshot()['session']==expected and not l.snapshot()['can_start'])
            self.assertFalse(g.snapshot()['players'][1]['ready'])

@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class QAUI(unittest.TestCase):
    def test_resolution_and_inactive_timers(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from behzad.ui.window import MainWindow
        from behzad.core.scenes import Scene
        app=QApplication.instance() or QApplication([]);w=MainWindow();w.show();app.processEvents()
        try:
            self.assertFalse(w.network.fast_timer.isActive());self.assertFalse(w.network.lobby_panel.arena_panel.canvas.timer.isActive());self.assertFalse(w.network.lobby_panel.words_panel.timer.isActive())
            for width,height in [(1024,768),(1280,720),(1366,768),(1920,1080)]:
                w.resize(width,height);w.router.navigate(Scene.SETTINGS);app.processEvents();self.assertTrue(w.pages[Scene.SETTINGS].isVisible());self.assertGreater(w.centralWidget().width(),0)
            w.toggle_fullscreen();app.processEvents();self.assertTrue(w.isFullScreen());w.toggle_fullscreen();self.assertFalse(w.isFullScreen())
        finally:w.close();app.processEvents()
