import tempfile,unittest,os
from pathlib import Path
from unittest.mock import patch
from behzad import __version__
from behzad.core.expansion import COUNT
from behzad.core.release import portable_data_dir,resource_manifest,verify_manifest
from behzad.core.settings import Settings,data_dir
from behzad.core.resources import ASSETS

class ReleaseTests(unittest.TestCase):
    def test_version(self):self.assertEqual(__version__,'1.27.0')
    def test_portable_marker(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);self.assertIsNone(portable_data_dir(p));(p/'portable.mode').touch();self.assertEqual(portable_data_dir(p),p/'data')
            with patch('behzad.core.release.executable_dir',return_value=p):
                Settings('بهزاد').save();self.assertEqual(Settings.load().player_name,'بهزاد');self.assertEqual(data_dir(),p/'data')
    def test_installed_settings(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'LOCALAPPDATA':d}),patch('behzad.core.release.portable_data_dir',return_value=None):self.assertEqual(data_dir(),Path(d)/'BehzadGames')
    def test_manifest_detects_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'a').write_bytes(b'a');m=resource_manifest(p);self.assertEqual(verify_manifest(p,m),[]);(p/'a').write_bytes(b'b');(p/'b').touch();self.assertEqual(verify_manifest(p,m),['a','b'])
    def test_all_assets_manifest(self):
        import json
        m=json.loads((ASSETS.parent/'packaging'/'asset_manifest.json').read_text(encoding='utf-8'));self.assertEqual(verify_manifest(ASSETS,m),[])
