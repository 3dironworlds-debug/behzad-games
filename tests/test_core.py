import unittest, tempfile, json
from pathlib import Path
from xml.etree import ElementTree
from behzad.core.registry import GAMES, get_game
from behzad.core.expansion import ACTIVE
from behzad.core.resources import asset, verify_assets
from behzad.core.settings import Settings
from behzad.core.scenes import Scene, SceneManager
class CoreTests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(len(GAMES),14+len(ACTIVE)); self.assertEqual(len({g.id for g in GAMES}),14+len(ACTIVE))
        self.assertTrue([g.id for g in GAMES if g.available]==['tanks','maze','falling','catmouse','pong','words','air','race','archery','fireice','volley','bubbles','kitchen','treasure']+[r[0] for r in ACTIVE]); self.assertEqual(get_game('pong').title,'پینگ‌پنگ توربو'); self.assertIsNone(get_game('unknown'))
    def test_assets(self):
        self.assertEqual(verify_assets(),[])
        for p in ['logo.svg',*(g.cover for g in GAMES)]:
            self.assertTrue(ElementTree.parse(asset(p)).getroot().tag.endswith('svg'))
    def test_traversal(self):
        with self.assertRaises(ValueError): asset('../main.py')
    def test_missing(self):
        with self.assertRaises(FileNotFoundError): asset('not_found.svg')
    def test_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json'; s=Settings('بهزاد',False,42,True); s.save(p)
            self.assertEqual(Settings.load(p),s); self.assertEqual(list(Path(d).iterdir()),[p])
    def test_settings_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json'; p.write_text('{'); self.assertEqual(Settings.load(p),Settings())
            p.write_text(json.dumps({'volume':500,'sound':'false','player_name':'  '})); self.assertEqual(Settings.load(p),Settings(volume=100))
    def test_default_settings(self):
        with tempfile.TemporaryDirectory() as d: self.assertEqual(Settings.load(Path(d)/'missing'),Settings())
    def test_navigation(self):
        m=SceneManager(); visited=[]; m.subscribe(visited.append); m.navigate(Scene.LIBRARY); m.navigate(Scene.LIBRARY); m.navigate(Scene.SETTINGS)
        self.assertEqual(visited,[Scene.LIBRARY,Scene.SETTINGS]); self.assertEqual(m.current,Scene.SETTINGS)
        with self.assertRaises(ValueError): m.navigate('bad')
if __name__=='__main__': unittest.main()
