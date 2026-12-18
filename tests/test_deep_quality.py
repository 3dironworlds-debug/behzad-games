"""Targeted regressions for 1.24.2 gameplay improvements."""
import unittest
from behzad.game2d.expansion import Basket,Blocks,Jewels,Naval,Rescue,ALL
from behzad.game2d.festival import Bubbles,Kitchen,WORLDS,valid_festival
from behzad.game2d.session import HostSession,GuestSession
from behzad.game2d.world import Input
from behzad.network.engine import payload_bytes
class Clock:
    def __init__(self):self.now=0.
    def __call__(self):return self.now
class DeepQuality(unittest.TestCase):
    def test_short_tap_network(self):
        c=Clock();h=HostSession('test',(0,1),c,game='blocks');g=GuestSession('test',(0,1),c,game='blocks');self.assertTrue(g.receive(h.packets()[0][1]));g.packets();c.now=.01;g.set_input(Input(0,0,True));g.set_input(Input());self.assertEqual(g.packets(),[]);c.now=.051;out=g.packets();self.assertEqual({t for t,p in out},{'tcp','udp'});self.assertTrue(all(p['input'][2] for _,p in out));self.assertTrue(h.receive(1,out[-1][1]));c.now=.08;h.advance();self.assertTrue(h.world.boards[1]);c.now=.11;self.assertFalse(g.packets()[0][1]['input'][2])
    def test_replay_same_map_and_round(self):
        for game in ('tanks','maze','falling','catmouse','pong','words','air','race',*WORLDS):
            c=Clock();h=HostSession('m',(0,3),c,game=game,map_index=2);g=GuestSession('m',(0,3),c,game=game);self.assertTrue(g.receive(h.packets()[0][1]));self.assertFalse(h.command('replay'));h.command('finish');h.command('replay');self.assertEqual(h.world.map_index,2);self.assertEqual(h.world.round,2);self.assertTrue(g.receive(h.packets()[-1][1]));self.assertEqual(g.state['round'],2)
    def test_bubble_fair_start(self):
        for m in range(3):
            w=Bubbles(map_index=m,slots=(0,3));self.assertEqual(w.grids[0],w.grids[3]);self.assertIsNot(w.grids[0],w.grids[3]);self.assertEqual(w.next[0],w.next[3]);w.grids[0]={(0,0):2};self.assertEqual({w.choose_color(0) for _ in range(20)},{2})
    def test_jewel_independent_refills(self):
        w=Jewels();_,a,b=w.legal_moves(w.grids[0])[0];self.assertTrue(w.swap(0,a,b));self.assertTrue(w.swap(1,a,b));self.assertEqual(w.grids[0],w.grids[1]);self.assertEqual(w.players[0].score,w.players[1].score);self.assertGreater(w.players[0].aux,0)
    def test_blocks_ghost_and_next(self):
        w=Blocks();state=w.snapshot();o=state['objects'];self.assertEqual(sum(r[4]==2 for r in o),8);self.assertEqual(sum(r[4]==3 for r in o),8);self.assertTrue(valid_festival(state,w.slots,'blocks'));q=w.piece[0][:];self.assertNotEqual(q[1],9);self.assertEqual(sum(r[4]==1 for r in o),8);payload_bytes('tcp',state)
        for _ in range(20):w.spawn(0);self.assertTrue(w.bags[0])
    def test_basket_near_shot_and_far(self):
        for x in (100,480,810):
            w=Basket();p=w.players[0];p.x=x;w.players[1].x=110;w.owner=0;w.step(inputs={0:Input(0,0,True)})
            for i in range(125):
                w.step()
                if p.score:break
            self.assertEqual(p.score,3 if 850-x>400 else 2,x)
    def test_combat_spawn_protection(self):
        w=Naval();a,b=w.players.values();b.x,b.y=860,270;b.energy=1;w.shots=[[0,850,270,300,0,1,0],[0,850,270,300,0,1,0]];w.step();self.assertEqual(a.score,1);self.assertEqual(b.energy,100);self.assertGreater(w.protected_until[1],w.elapsed)
    def test_health_pack_not_wasted(self):
        w=Naval();a=w.players[0];a.x,a.y=w.pickups[0];w.step();self.assertEqual(w.recharge[0],0);a.energy=25;w.step();self.assertEqual(a.energy,75);self.assertGreater(w.recharge[0],0)
    def test_rescue_refill_committed(self):
        w=Rescue(practice=True);p=w.players[1];p.energy=15;self.assertFalse(w.bot(p).act);p.energy=35;self.assertFalse(w.bot(p).act);p.energy=90;self.assertTrue(w.bot(p).act)
    def test_kitchen_bot_replaces_wrong_cooked_order(self):
        w=Kitchen(practice=True);p=w.players[1];p.aux=(w.order+1)%3+4;p.x,p.y=w.stations[w.order];i=w.bot(p);self.assertTrue(i.act);self.assertEqual((i.x,i.y),(0,0));w.step();self.assertEqual(p.aux,w.order+1)
    def test_lost_pulse_recovered_by_later_packet(self):
        c=Clock();h=HostSession('m',(0,1),c,game='blocks');g=GuestSession('m',(0,1),c,game='blocks');g.receive(h.packets()[0][1]);g.packets();c.now=.02;g.set_input(Input(0,0,True));g.set_input(Input());c.now=.06;g.packets() # both transports lost
        c.now=.12;p=g.packets()[0][1];self.assertFalse(p['input'][2]);self.assertEqual(p['pulse'],1);self.assertTrue(h.receive(1,p));c.now=.14;h.advance();self.assertEqual(len(h.world.boards[1]),4);c.now=.18;p=g.packets()[0][1];h.receive(1,p);c.now=.20;h.advance();self.assertEqual(len(h.world.boards[1]),4)
    def test_hard_bot_golf_and_mining_finish_all_maps(self):
        for game,target in [('golf',3),('miners',20)]:
            for m in range(3):
                w=WORLDS[game](map_index=m,practice=True,difficulty=2)
                for _ in range(3600):
                    w.step()
                    if w.players[1].score>=target:break
                self.assertEqual(w.players[1].score,target,(game,m))
    def test_long_play_and_snapshot_limits(self):
        # Full one-minute simulated matches across 22 games, including sparse slots.
        for g,cls in WORLDS.items():
            with self.subTest(g=g):
                w=cls(slots=(0,3),map_index=2,practice=True,difficulty=2,duration=60)
                for i in range(3601):
                    w.step(inputs={0:Input((i//97)%3-1,(i//67)%3-1,i%43<18)})
                    if i%90==0 or w.phase=='finished':
                        state=w.snapshot();self.assertTrue(valid_festival(state,w.slots,g),(g,i));payload_bytes('tcp',{'arena':1,'kind':'snapshot','match':'test','revision':i,'state':state})
                    if w.phase=='finished':break
                self.assertEqual(w.phase,'finished')
