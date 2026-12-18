import hashlib, importlib.util, math, os, struct, tempfile, unittest
from behzad.core.adventure import DATA, story, assets, avatar, field
from behzad.core.career import IDS
from behzad.core.resources import ASSETS
from behzad.game2d.career import CareerSession
from behzad.game2d.session import HostSession
from behzad.game2d.world import Input

class AdventureTests(unittest.TestCase):
 def test_story_catalog(self):
    self.assertEqual(set(DATA),set(IDS)); self.assertEqual(len(DATA),30)
    self.assertEqual(len({DATA[g][0] for g in IDS}),30)
    for g in IDS:
     self.assertEqual(len({story(g,n)['title'] for n in range(1,6)}),5)
     for n in range(1,6):self.assertTrue(all(story(g,n).values()))
 def test_all_art(self):
    names=list(assets());self.assertEqual(len(names),540);self.assertEqual(len(set(names)),540)
    for name in names:
     with self.subTest(name=name):
      data=(ASSETS/name).read_bytes();self.assertEqual(data[:8],b'\x89PNG\r\n\x1a\n');self.assertTrue(all(v>0 for v in struct.unpack('>II',data[16:24])))
 def test_distinct_models(self):
    for g in IDS:
     self.assertEqual(len({hashlib.sha256((ASSETS/avatar(g,k)).read_bytes()).digest() for k in range(3)}),3,g)
 def test_story_sessions(self):
    for g in IDS:
     for n in range(1,6):
      s=CareerSession(g,level=n,adventure=True);self.assertEqual(s.field_index,n-1);self.assertEqual(s.snapshot()['game'],g)
      for _ in range(30):s.world.step(1/60,{0:Input()})
 def test_new_layouts_single_and_two(self):
    for g in IDS:
     for m in (3,4):
      for two in (False,True):
       with self.subTest(g=g,m=m,two=two):
        s=CareerSession(g,map_index=m,adventure=True,two=two,difficulty=2);self.assertEqual(s.world.adventure_layout,m-2);self.assertEqual(s.field_index,m)
        for i in range(240):s.world.step(1/60,{0:Input((i//80)%3-1,(i//120)%3-1,i%30<10),1:Input(-1,1,i%60<10)})
        snap=s.snapshot();self.assertIn(snap['phase'],('playing','finished'));self.assertEqual(snap['game'],g);self.assertGreater(snap['tick'],0)
        self.assertIn(snap['map'],range(3))
 def test_legacy_sessions(self):
    for g in IDS:
     s=HostSession('legacy',(0,1),game=g,map_index=2);self.assertFalse(hasattr(s.world,'adventure_layout'));self.assertEqual(s.snapshot()['map'],2)
 def test_layout_geometry(self):
    from behzad.game2d.adventure import NEW_TRACKS
    for m in (3,4):
     get=lambda g:CareerSession(g,map_index=m,adventure=True).world
     self.assertEqual(get('race').track_size,NEW_TRACKS[m-3]);self.assertEqual(get('soccer').goal_y,225 if m==3 else 315);self.assertEqual(get('volley').net_top,275 if m==3 else 325)
     self.assertNotEqual(get('maze').crates,HostSession('legacy',(0,1),game='maze',map_index=m-3).world.crates)
     self.assertEqual(get('words').level,25 if m==3 else 34)
 def test_fair_puzzles(self):
    for m in (3,4):
     for g,key in [('bubbles','grids'),('jewels','grids'),('blocks','boards')]:
      w=CareerSession(g,map_index=m,two=True,adventure=True).world;data=getattr(w,key);self.assertEqual(data[0],data[1]);self.assertIsNot(data[0],data[1])
 def test_race_new_tracks_ai(self):
    for m in (3,4):
     s=CareerSession('race',map_index=m,adventure=True,difficulty=2);w=s.world
     for _ in range(10500):
      w.step(1/60,{0:Input()})
      if w.phase=='finished':break
     self.assertEqual(w.players[1].score,3,m)

@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class AdventureUiTests(unittest.TestCase):
 def test_hub_and_new_map_render(self):
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication,QWidget
    from unittest.mock import patch
    from behzad.ui.career import CareerHub
    from behzad.ui.arena import ArenaPanel
    from behzad.ui.words import WordsPanel
    from behzad.core.settings import Settings
    app=QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'LOCALAPPDATA':d}):
     parent=QWidget();parent.settings=Settings();hub=CareerHub(parent);hub.show();app.processEvents();self.assertEqual(hub.maps.count(),5);self.assertEqual(hub.skin.count(),3);hub.close()
     for g in IDS:
      with self.subTest(game=g):
       panel=WordsPanel() if g=='words' else ArenaPanel();panel.resize(1000,700);panel.bind(CareerSession(g,map_index=4,adventure=True),local=True);panel.show();app.processEvents();self.assertGreater(panel.grab().width(),0);panel.bind(None);panel.close()
