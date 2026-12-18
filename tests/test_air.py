import unittest, math, time, importlib.util, os
from behzad.game2d.air import AirWorld,Shot,valid_air
from behzad.game2d.world import Input,STEP
from behzad.game2d.session import HostSession,GuestSession
from behzad.network.lobby import LobbyHost,LobbyGuest,game_capacity
from behzad.network import Host,Client

class AirTests(unittest.TestCase):
    def test_motion_turn_throttle(self):
        w=AirWorld();p=w.players[0];old=p.x;w.step(inputs={0:Input(0,-1)});self.assertGreater(p.x-old,3);w.step(inputs={0:Input(1,0)});self.assertGreater(p.angle,0)
    def test_hit_and_respawn(self):
        w=AirWorld();a,b=w.players.values();b.shield=0;b.hp=25;w.bullets=[Shot(0,b.x-10,b.y,550,0)];w.step();self.assertEqual((a.score,b.hp),(1,0));self.assertTrue(b.respawn>0)
        for _ in range(125):w.step()
        self.assertEqual(b.hp,100);self.assertGreater(b.shield,0)
    def test_shield(self):
        w=AirWorld();w.damage(w.players[1],0);self.assertEqual(w.players[1].hp,100)
    def test_items(self):
        for k in range(3):
            w=AirWorld();p=w.players[0];p.x,p.y=w.items()[k];p.hp=25;p.shield=0;w.step();self.assertGreater(w.pickups[k],0)
            self.assertTrue(p.hp==75 if k==0 else p.shield>4 if k==1 else p.boost>6)
    def test_end_restart(self):
        w=AirWorld();w.players[0].score=4;w.players[1].shield=0;w.players[1].hp=25;w.damage(w.players[1],0);self.assertEqual(w.winners,[0]);self.assertTrue(w.command('restart'));self.assertEqual((w.round,w.map_index,w.players[0].score),(2,1,0));self.assertTrue(w.command('pause'));w.step();self.assertEqual(w.elapsed,0)
    def test_practice_and_validation(self):
        for m in range(3):
            w=AirWorld(map_index=m,practice=True,difficulty=m)
            for i in range(900):
                w.step(inputs={0:Input(1 if i%90<45 else -1,-1,True)});self.assertTrue(valid_air(w.snapshot(),w.slots))
            self.assertFalse(valid_air(dict(w.snapshot(),bullets=[[0,float('nan'),0]]),w.slots))
    def test_packets(self):
        h=HostSession('a',(0,1),game='air');g=GuestSession('a',(0,1),game='air');self.assertTrue(g.receive(h.packets()[0][1]));self.assertFalse(g.receive(dict(arena=1,match='a',kind='snapshot',revision=999,state=dict(h.snapshot(),items=[9]))));self.assertEqual(game_capacity('air'),2)
    def test_socket_lobby(self):
        net=Host('اتاق','127.0.0.1',0,0,idle=3);self.addCleanup(net.close);h=LobbyHost(net,'میزبان',game='air',countdown=.15);c=Client('127.0.0.1',net.port,'مهمان',interval=.1,idle=3,retries=0);self.addCleanup(c.close);g=LobbyGuest(c)
        def wait(pred):
            end=time.monotonic()+5
            while time.monotonic()<end:
                h.tick();g.tick()
                if pred():return
                time.sleep(.015)
            self.fail('مهلت آزمون')
        wait(lambda:g.snapshot() and g.snapshot()['game']=='air');self.assertTrue(g.ready(True));wait(lambda:h.snapshot()['can_start']);self.assertTrue(h.start());wait(lambda:g.arena and g.arena.state);g.arena.set_input(Input(0,-1,True));wait(lambda:bool(h.arena.world.bullets) and any(e[3]=='shot' for e in g.arena.state['effects']));h.arena.command('finish');wait(lambda:g.arena.state['phase']=='finished');h.arena.command('restart');wait(lambda:g.arena.state['round']==2)
    @unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
    def test_render(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from behzad.ui.arena import ArenaPanel
        app=QApplication.instance() or QApplication([]);p=ArenaPanel();p.resize(960,700);p.show();p.bind(HostSession('local',(0,1),game='air',practice=True),local=True);p.canvas.frame();p.refresh();app.processEvents();self.assertFalse(p.canvas.grab().isNull());p.close()
