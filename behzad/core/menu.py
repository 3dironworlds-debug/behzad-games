from .registry import GAMES
from .english import TITLES

FA_DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')

def fa_number(value):
    return str(value).translate(FA_DIGITS)

def column_count(width):
    """Available grid width, not physical display width."""
    return 3 if width >= 795 else 2 if width >= 500 else 1

def normalize(text):
    return ' '.join(text.casefold().replace('ي','ی').replace('ك','ک').replace('\u200c',' ').split())

def filter_games(query='', category='همه'):
    tokens = normalize(query).split()
    return tuple(g for g in GAMES if (category == 'همه' or g.category == category)
                 and all(t in normalize(g.title+' '+g.category+' '+g.players+' '+TITLES[g.id]+' '+g.id) for t in tokens))
