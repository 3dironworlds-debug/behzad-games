import unittest
from behzad.core.menu import filter_games
from behzad.core.english import TITLES
from behzad.core.registry import GAMES
class PublicationTests(unittest.TestCase):
    def test_english_catalogue(self):
        self.assertEqual(set(TITLES), {g.id for g in GAMES})
        self.assertEqual([g.id for g in filter_games('Turbo Ping Pong')], ['pong'])
        self.assertEqual([g.id for g in filter_games('پینگ‌پنگ')], ['pong'])
