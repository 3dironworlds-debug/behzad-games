import unittest, tempfile, json
from pathlib import Path
from behzad.core.menu import fa_number, column_count, filter_games
from behzad.core.settings import Settings
from behzad.core.expansion import ACTIVE
class MenuTests(unittest.TestCase):
    def test_digits(self): self.assertEqual(fa_number('0.3.0'), '۰.۳.۰')
    def test_columns(self): self.assertEqual([column_count(w) for w in [300,499,500,794,795,1200]],[1,1,2,2,3,3])
    def test_search(self):
        self.assertEqual(len(filter_games()),14+len(ACTIVE))
        self.assertEqual([g.id for g in filter_games('پينگ پنگ')],['pong'])
        self.assertEqual([g.id for g in filter_games('موش و گربه')],['catmouse'])
        self.assertEqual(filter_games('ناموجود'),())
    def test_category(self):
        self.assertEqual([g.id for g in filter_games(category='ورزشی')],['pong','volley']+[r[0] for r in ACTIVE if r[2]=='ورزشی'])
        self.assertEqual(filter_games('تانک','ورزشی'),())
    def test_motion_setting(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json'; p.write_text(json.dumps({'player_name':'بهزاد'})); self.assertTrue(Settings.load(p).animations)
            s=Settings(animations=False); s.save(p); self.assertFalse(Settings.load(p).animations)
