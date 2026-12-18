import unittest,tempfile,importlib.util,os
from pathlib import Path
from behzad.core.career import Career,Cup,IDS,chapter,outcome,STORIES
from behzad.game2d.career import CareerSession
from behzad.game2d.world import Input
from behzad.game2d.session import GuestSession
from behzad.game2d.words import LEVELS

def finished(game,win=True):return dict(game=game,phase='finished',players=[[0,0,0,0,5,0,0],[1,0,0,0,2,0,0]],winners=[0 if win else 1])
class CareerTests(unittest.TestCase):
 def test_all_chapters(self):
    self.assertEqual(len(IDS),30);self.assertEqual(set(IDS),set(STORIES))
    for g in IDS:
     for n in range(1,6):
      with self.subTest(g=g,n=n):
       s=CareerSession(g,level=n);self.assertEqual(s.snapshot()['game'],g);self.assertEqual(s.world.phase,'playing');self.assertEqual(s.elite,n==5);self.assertEqual(s.snapshot()['map'],(n-1)%3)
       for _ in range(120):s.world.step(1/60,{0:Input(1,0,True)})
       self.assertIn(s.snapshot()['phase'],('playing','finished'))
 def test_all_two_player(self):
    for g in IDS:
     with self.subTest(game=g):
      t=[0.];s=CareerSession(g,two=True,clock=lambda:t[0]);self.assertFalse(s.world.practice);self.assertEqual(tuple(s.world.slots),(0,1));s.set_input(Input(1,0,True));s.set_secondary(Input(-1,0,True));t[0]=.1;s.advance();self.assertGreater(s.snapshot()['tick'],0);self.assertFalse(s.power());self.assertFalse(s.command('finish'))
 def test_local_words(self):
    s=CareerSession('words',two=True);s.active_word_slot=1;word=LEVELS[0]['targets'][0];self.assertTrue(s.word_action('submit',word));self.assertEqual(s.world.scores[1],10*len(word));self.assertEqual(s.world.scores[0],0)
 def test_secondary_moves_independently(self):
    t=[0.];s=CareerSession('robots',two=True,clock=lambda:t[0]);x=s.world.players[1].x;s.set_secondary(Input(-1,0));t[0]=.15;s.advance();self.assertLess(s.world.players[1].x,x);self.assertEqual(s.world.players[0].x,100)
 def test_power_and_gear(self):
    s=CareerSession('robots',gear=1);self.assertAlmostEqual(s.world.remaining,s.world.duration+15);before=s.world.remaining;self.assertTrue(s.power());self.assertAlmostEqual(s.world.remaining,before+10);self.assertFalse(s.power());self.assertTrue(s.command('pause'));self.assertFalse(s.power());self.assertFalse(s.command('restart'))
    t=[0.];s=CareerSession('robots',gear=2,clock=lambda:t[0]);s.world.players[0].cooldown=1;t[0]=.1;s.advance();self.assertLess(s.world.players[0].cooldown,.9)
 def test_restore_context(self):
    s=CareerSession('robots');self.assertFalse(s.power('restore'));s.world.players[0].energy=40;self.assertTrue(s.power('restore'));self.assertEqual(s.world.players[0].energy,75);self.assertFalse(s.power())
    s=CareerSession('words',gear=2);self.assertTrue(s.word_action('hint'));self.assertEqual(s.world.credits[0],3);self.assertTrue(s.word_action('hint'));self.assertEqual(s.world.credits[0],2);self.assertTrue(s.power('restore'));self.assertEqual(s.world.credits[0],3)
    s=CareerSession('race');s.world.players[0].nitro=10;self.assertTrue(s.power('restore'));self.assertEqual(s.world.players[0].nitro,45)
 def test_elite_galaxy(self):
    s=CareerSession('galaxy',level=5);w=s.world;w.step(1/60,{});self.assertEqual(w.boss[2],18);self.assertTrue(w.boss_shots);self.assertTrue(any(r[0]=='alien' and r[4]==1 for r in w.snapshot()['objects']))
    w.boss[2]=1;w.shots=[[0,w.boss[0],w.boss[1]+9.5]];w.step(1/60,{});self.assertEqual(w.phase,'finished');self.assertEqual(w.winners,[0])
 def test_elite_monsters(self):
    s=CareerSession('monsters',level=5);w=s.world;w.step(1/60,{});self.assertEqual(w.boss[2],24);w.boss[2]=1;p=w.players[0];p.x,p.y=w.boss[:2];p.cooldown=0;w.step(1/60,{0:Input(0,0,True)});self.assertTrue(w.success);self.assertEqual(w.phase,'finished')
 def test_profile_save_and_duplicates(self):
    with tempfile.TemporaryDirectory() as d:
     p=Path(d)/'profile.json';c=Career(p);self.assertTrue(c.record('robots',finished('robots'),'a',1));self.assertFalse(c.record('robots',finished('robots'),'a',1));self.assertEqual(c.stats('robots')['cleared'],1);self.assertEqual(c.coins,10);self.assertFalse(c.buy(1));c.record('robots',finished('robots'),'b',2);self.assertTrue(c.buy(1));c.save();r=Career(p);self.assertEqual(r.stats('robots')['cleared'],2);self.assertIn(1,r.gear);self.assertFalse(r.record('robots',finished('robots'),'a',1))
 def test_adaptive_and_medals(self):
    with tempfile.TemporaryDirectory() as d:
     c=Career(Path(d)/'p');self.assertEqual(c.adaptive('robots'),1)
     for i in range(5):c.record('robots',finished('robots'),str(i),i+1)
     self.assertEqual(c.adaptive('robots'),2);self.assertEqual(len(c.medals('robots')),4)
     for i in range(4):c.record('air',finished('air',False),'a'+str(i))
     self.assertEqual(c.adaptive('air'),0)
 def test_cup(self):
    games=('tanks','air','race','pong','robots');c=Cup(games);self.assertFalse(c.add(finished('air')))
    for g in games:c.add(finished(g))
    self.assertEqual(c.points,15);self.assertTrue(c.won);self.assertIsNone(c.next_game)
 def test_coop_outcome(self):
    s=dict(game='words',phase='finished',mode='cooperative',success=True,players=[[0,20,3,1,'target']],winners=[0]);self.assertEqual(outcome(s),('win',20));s['success']=False;self.assertEqual(outcome(s),('loss',20))
 def test_corrupt_save_not_overwritten(self):
    with tempfile.TemporaryDirectory() as d:
     p=Path(d)/'p';p.write_text('broken');c=Career(p);self.assertTrue(c.warning)
     with self.assertRaises(OSError):c.save()
     self.assertEqual(p.read_text(),'broken')
 def test_lan_unchanged(self):
    from behzad.game2d.session import HostSession
    s=HostSession('a',(0,1),game='galaxy');self.assertFalse(s.world.elite_mode);self.assertFalse(hasattr(s,'two'));self.assertFalse(hasattr(s,'skin'))

@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class CareerUiTests(unittest.TestCase):
 def test_hub_and_local_canvas(self):
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication,QWidget
    from behzad.ui.career import CareerHub
    from behzad.ui.arena import ArenaPanel
    from behzad.core.settings import Settings
    from unittest.mock import patch
    app=QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'LOCALAPPDATA':d}):
     parent=QWidget();parent.settings=Settings();hub=CareerHub(parent);hub.show();app.processEvents();self.assertEqual(hub.games.count(),30);hub.close()
     panel=ArenaPanel();s=CareerSession('galaxy',two=True);panel.bind(s,local=True);panel.show();app.processEvents();panel.canvas.frame();self.assertTrue(panel.canvas.grab().width()>0);panel.bind(None);panel.close()
