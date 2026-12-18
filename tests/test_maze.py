import unittest,random,time,importlib.util,os
from behzad.game2d.maze import *
from behzad.game2d.session import HostSession,GuestSession
from behzad.network import Host,Client
from behzad.network.lobby import LobbyHost,LobbyGuest
from behzad.network.engine import payload_bytes
from behzad.core.resources import asset

class MazeTests(unittest.TestCase):
    def test_maps(self):
        layouts=[]
        for m in range(3):
            w=MazeWorld(range(4),map_index=m); layouts.append(w.crates)
            self.assertTrue(valid_maze(w.snapshot(),range(4)))
            self.assertFalse(w.walls&w.crates)
            for c in SPAWN:
                self.assertFalse(w.blocked(c)); self.assertEqual(sum(not w.blocked(n) for n in neighbors(c)),2)
            self.assertEqual(set(w.hidden.values()),{0,1,2})
            for k in ('field','wall','crate','closed'): self.assertTrue(asset(f'maze_battle/{k}_{m}.png').is_file())
        self.assertEqual(len({frozenset(c) for c in layouts}),3)
    def test_walk_and_solid(self):
        w=MazeWorld(); e=w.players[0]
        for _ in range(60): w.step(inputs={0:Input(-1,0)})
        self.assertEqual(e.cell,SPAWN[0]); self.assertEqual((e.x,e.y),xy(e.cell))
        for _ in range(16): w.step(inputs={0:Input(1,0)})
        self.assertEqual(e.cell,SPAWN[0]+1)
    def test_plant_and_fuse(self):
        w=MazeWorld(); e=w.players[0]; w.step(inputs={0:Input(0,0,True)}); self.assertIn(e.cell,w.bombs)
        for _ in range(100): w.step(inputs={0:Input(0,0,True)})
        self.assertEqual(len(w.bombs),1); self.assertTrue(e.alive)
        for _ in range(50): w.step()
        self.assertFalse(e.alive); self.assertEqual(w.winners,[1]); self.assertEqual(w.phase,'finished')
    def test_chain_and_wall(self):
        w=MazeWorld(); w.crates={22}; w.hidden={22:1}; w.bombs={18:Bomb(0,18,3,.001),20:Bomb(1,20,3)}
        w.step(); self.assertEqual(w.bombs,{}); self.assertIn(22,w.flames); self.assertNotIn(23,w.flames); self.assertNotIn(22,w.crates); self.assertNotIn(22,w.items)
        self.assertNotIn(36,w.flames) # stone blocks the downward ray from cell 19
    def test_hidden_and_upgrades(self):
        w=MazeWorld(); w.crates={21}; w.hidden={21:0}; w.bombs={19:Bomb(0,19,3,.001)}
        e=w.players[0]; e.cell=52; e.x,e.y=xy(52)
        w.step(); self.assertNotIn(21,w.items)
        for _ in range(40): w.step()
        self.assertEqual(w.items[21],0)
        for k,attr,expected in [(0,'power',3),(1,'speed',1),(2,'capacity',2)]:
            w.items[e.cell]=k; w.step(); self.assertEqual(getattr(e,attr),expected)
    def test_capacity(self):
        w=MazeWorld(); e=w.players[0]; self.assertTrue(w.plant(e)); e.x,e.y=xy(19); self.assertFalse(w.plant(e)); e.capacity=2; self.assertTrue(w.plant(e)); self.assertEqual(len(w.bombs),2)
    def test_shrink(self):
        w=MazeWorld(range(4)); w.remaining=45; w.step(); self.assertEqual(w.closed,1); self.assertEqual(w.phase,'finished'); self.assertEqual(w.winners,[])
        w=MazeWorld(); w.remaining=45.01; e=w.players[1]; e.cell=90; e.x,e.y=xy(90); w.step(); self.assertEqual(w.winners,[1])
    def test_pause_restart(self):
        w=MazeWorld(); w.plant(w.players[0]); w.command('pause'); w.step(); self.assertEqual(w.bombs[18].fuse,FUSE); self.assertTrue(w.command('resume')); w.command('finish'); self.assertTrue(w.command('restart')); self.assertEqual(w.map_index,1); self.assertEqual(w.round,2); self.assertEqual(w.bombs,{})
    def test_bot(self):
        w=MazeWorld(range(4),practice=True); start=(w.players[1].x,w.players[1].y)
        for _ in range(180): w.step()
        self.assertNotEqual((w.players[1].x,w.players[1].y),start); self.assertGreater(w.event,0)
    def test_random_states(self):
        rng=random.Random(44)
        for m in range(3):
            w=MazeWorld(range(4),map_index=m)
            for i in range(1800):
                w.step(inputs={s:Input(rng.randrange(-1,2),rng.randrange(-1,2),rng.random()<.05) for s in range(4)})
                if i%10==0: self.assertTrue(valid_maze(w.snapshot(),range(4)))
                if w.phase=='finished': w.command('restart')
    def test_validation(self):
        w=MazeWorld(); d=w.snapshot(); self.assertFalse(valid_maze(dict(d,crates=[-1]),(0,1))); self.assertFalse(valid_maze(dict(d,bombs=[[18,3,20]]),(0,1))); self.assertFalse(valid_maze(dict(d,closed=5),(0,1))); d['players'][0][3]=33; self.assertFalse(valid_maze(d,(0,1)))
    def test_packets(self):
        h=HostSession('a'*24,range(4),game='maze'); g=GuestSession(h.match,range(4),game='maze')
        for t,p in h.packets(): self.assertTrue(payload_bytes(t,p)); g.receive(p)
        self.assertIsNotNone(g.state); self.assertEqual(g.state['game'],'maze')
    def test_real_network(self):
        net=Host('اتاق','127.0.0.1',0,0,idle=3); self.addCleanup(net.close); h=LobbyHost(net,'میزبان',game='maze',countdown=.1)
        clients=[Client('127.0.0.1',net.port,'مهمان '+str(i),interval=.1,idle=3,retries=0) for i in range(3)]; guests=[LobbyGuest(x) for x in clients]
        for c in clients:self.addCleanup(c.close)
        def wait(pred,timeout=7):
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                h.tick()
                for g in guests:g.tick()
                if pred():return
                time.sleep(.012)
            self.fail('مهلت همگام‌سازی تمام شد')
        wait(lambda:all(g.snapshot() and len(g.snapshot()['players'])==4 for g in guests))
        for g in guests:g.ready(True)
        wait(lambda:h.snapshot()['can_start']); h.start(); wait(lambda:all(g.arena and g.arena.state for g in guests)); w=h.arena.world; self.assertIsInstance(w,MazeWorld)
        slot=guests[0].snapshot()['you']; guests[0].arena.set_input(Input(0,0,True)); wait(lambda:all(any(b[1]==slot for b in g.arena.state['bombs']) for g in guests)); guests[0].arena.set_input(Input()); wait(lambda:all(not next(p for p in g.arena.state['players'] if p[0]==slot)[7] for g in guests)); h.arena.command('finish'); wait(lambda:all(g.arena.state['phase']=='finished' for g in guests)); old=w.map_index; h.arena.command('restart'); wait(lambda:all(g.arena.state['round']==2 and g.arena.state['map']==(old+1)%3 for g in guests))

@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class MazeUI(unittest.TestCase):
    def test_render(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from behzad.ui.arena import ArenaPanel
        app=QApplication.instance() or QApplication([]); p=ArenaPanel(); p.resize(1000,700); p.show(); s=HostSession('local',(0,1),game='maze'); p.bind(s,0,{0:'شما'},True); app.processEvents(); p.canvas.frame(); self.assertFalse(p.canvas.grab().isNull()); p.refresh(); self.assertIn('هزارتوی انفجاری',p.title.text()); p.close()
