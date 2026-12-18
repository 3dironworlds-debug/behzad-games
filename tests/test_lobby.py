import time, unittest
from xml.etree import ElementTree
from behzad.network import Host,Client,discover
from behzad.network.lobby import LobbyHost,LobbyGuest,valid_state
from behzad.core.resources import asset

class LobbyTests(unittest.TestCase):
    def setUp(self):
        self.net=Host('اتاق بهزاد','127.0.0.1',0,0,idle=2); self.addCleanup(self.net.close)
        self.host=LobbyHost(self.net,'بهزاد',countdown=.65); self.guests=[]
    def pump(self):
        self.host.tick()
        for g in self.guests: g.tick()
    def wait(self,predicate,timeout=4):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            self.pump()
            if predicate(): return
            time.sleep(.015)
        self.fail('مهلت آزمون پایان یافت')
    def guest(self,name='مهمان'):
        c=Client('127.0.0.1',self.net.port,name,interval=.1,idle=2,retries=0); self.addCleanup(c.close)
        g=LobbyGuest(c); self.guests.append(g); return g
    def roster(self,n):
        self.wait(lambda:len(self.host.snapshot()['players'])==n and all(g.snapshot() and len(g.snapshot()['players'])==n for g in self.guests))
    def ready_all(self):
        for g in self.guests: self.assertTrue(g.ready(True))
        self.wait(lambda:self.host.snapshot()['can_start'] and all(g.snapshot()['can_start'] for g in self.guests))
    def test_no_start_alone(self):
        self.assertFalse(self.host.start()); self.assertFalse(self.host.snapshot()['can_start'])
    def test_four_players_and_simultaneous_ready(self):
        for i in range(3): self.guest('بازیکن '+str(i))
        self.roster(4); self.assertFalse(self.host.start()); self.ready_all()
        self.assertTrue(self.host.start()); self.assertFalse(self.net.admission_open)
        self.wait(lambda:all(g.snapshot()['phase']=='countdown' for g in self.guests))
        self.wait(lambda:all(g.snapshot()['phase']=='running' for g in self.guests)); match=self.host.snapshot()['match']
        self.assertTrue(all(g.snapshot()['match']==match for g in self.guests)); self.host.cancel(); self.wait(lambda:all(g.snapshot()['phase']=='waiting' for g in self.guests)); self.assertFalse(self.host.snapshot()['can_start'])
    def test_ready_toggle(self):
        g=self.guest(); self.roster(2); self.ready_all(); self.assertTrue(g.ready(False)); self.wait(lambda:not self.host.snapshot()['can_start']); self.assertFalse(self.host.start())
    def test_game_change_and_stale_ready(self):
        g=self.guest(); self.roster(2); self.ready_all(); rev=g.snapshot()['revision']; self.assertTrue(self.host.select_game('pong'))
        g.client.send_payload('tcp',{'lobby':1,'kind':'ready','value':True,'revision':rev}); self.wait(lambda:g.snapshot()['game']=='pong'); self.assertFalse(self.host.snapshot()['can_start']); self.assertEqual(self.net.capacity,2)
    def test_two_player_capacity(self):
        self.assertTrue(self.host.select_game('catmouse')); self.guest(); self.roster(2)
        c=Client('127.0.0.1',self.net.port,retries=0); self.addCleanup(c.close); self.wait(lambda:c.snapshot()['status']=='disconnected'); self.assertEqual(c.snapshot()['reason'],'full')
    def test_cannot_shrink_over_capacity(self):
        self.guest('اول'); self.guest('دوم'); self.roster(3); self.assertFalse(self.host.select_game('pong')); self.assertEqual(self.host.game,'tanks')
    def test_late_join_and_discovery(self):
        self.guest(); self.roster(2); self.ready_all(); self.host.start(); c=Client('127.0.0.1',self.net.port,retries=0); self.addCleanup(c.close); self.wait(lambda:c.snapshot()['status']=='disconnected'); self.assertEqual(c.snapshot()['reason'],'closed'); self.assertEqual(discover('127.0.0.1',self.net.discovery_port,.2),[])
    def test_leave_cancels_countdown(self):
        g=self.guest(); self.roster(2); self.ready_all(); self.host.start(); g.client.close(); self.wait(lambda:self.host.snapshot()['phase']=='waiting'); self.assertTrue(self.net.admission_open); self.assertFalse(self.host.snapshot()['can_start'])
    def test_forged_start_ignored(self):
        g=self.guest(); self.roster(2); self.ready_all(); g.client.send_payload('tcp',{'lobby':1,'kind':'start'}); g.client.send_payload('udp',{'lobby':1,'kind':'ready','value':False,'revision':g.snapshot()['revision']}); end=time.monotonic()+.35
        while time.monotonic()<end: self.pump(); time.sleep(.02)
        self.assertEqual(self.host.snapshot()['phase'],'waiting'); self.assertTrue(self.host.snapshot()['can_start'])
    def test_host_exit(self):
        g=self.guest(); self.roster(2); self.net.close(); self.wait(lambda:g.snapshot() is None)
    def test_slot_reassignment(self):
        a=self.guest('اول'); b=self.guest('دوم'); self.roster(3); a.client.close(); self.guests.remove(a); self.roster(2); self.assertTrue(self.host.select_game('pong')); self.wait(lambda:b.snapshot()['game']=='pong'); self.assertEqual(b.snapshot()['you'],1)
    def test_invalid_state(self):
        self.assertFalse(valid_state({})); g=self.guest(); self.roster(2); self.assertTrue(valid_state(g.snapshot())); bad=dict(g.snapshot(),you=9); self.assertFalse(valid_state(bad))
    def test_art(self):
        for name in ['empty']+['player'+str(i) for i in range(4)]: self.assertTrue(ElementTree.parse(asset('lobby/'+name+'.svg')).getroot().tag.endswith('svg'))
