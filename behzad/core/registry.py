from dataclasses import dataclass
@dataclass(frozen=True, slots=True)
class Game:
    id: str
    title: str
    category: str
    players: str
    cover: str
    accent: str
    phase: str
    available: bool = False
GAMES = (
    Game('tanks','نبرد تانک‌ها','اکشن','۲ تا ۴ نفر','covers/tanks.svg','#68DFC2','0.7.0',True),
    Game('maze','هزارتوی انفجاری','رقابتی','۲ تا ۴ نفر','covers/maze.svg','#FFAB60','0.8.0',True),
    Game('falling','زمین در حال سقوط','بقا','۲ تا ۴ نفر','covers/falling.svg','#F6CB6D','0.9.0',True),
    Game('catmouse','موش و گربه','تعقیب و گریز','۲ نفر','covers/catmouse.svg','#FF91BE','0.10.0',True),
    Game('pong','پینگ‌پنگ توربو','ورزشی','۲ نفر','covers/pong.svg','#92B9FF','0.11.0',True),
    Game('words','باغ واژه‌ها','واژه‌سازی فارسی','۲ تا ۴ نفر','covers/words.svg','#B4E77D','0.12.0',True),
    Game('air','نبرد هواپیماها','نبرد هوایی','۲ نفر','covers/air.svg','#7ae4ff','1.1.0',True),
    Game('race','مسابقه ماشین‌های توربو','مسابقه‌ای','۲ نفر','covers/race.svg','#ffc66d','1.2.0',True),
    Game('archery','نبرد کمانداران','مهارتی','۲ نفر','covers/archery.svg','#f5bd65','1.3.0',True),
    Game('fireice','قهرمانان آتش و یخ','همکاری','۲ نفر','covers/fireice.svg','#8ddcff','1.4.0',True),
    Game('volley','والیبال ساحلی','ورزشی','۲ نفر','covers/volley.svg','#ffbc75','1.5.0',True),
    Game('bubbles','سرزمین حباب‌ها','فکری','۲ نفر','covers/bubbles.svg','#e9a1f6','1.6.0',True),
    Game('kitchen','آشپزخانه دیوانه','همکاری','۲ نفر','covers/kitchen.svg','#ffab86','1.7.0',True),
    Game('treasure','شکارچیان گنج','ماجراجویی','۲ نفر','covers/treasure.svg','#f6d173','1.8.0',True),
)
from .expansion import ACTIVE
GAMES += tuple(Game(g,title,category,'۲ نفر',f'covers/{g}.svg',accent,f'1.{9+i}.0',True) for i,(g,title,category,maps,hint,accent) in enumerate(ACTIVE))
def get_game(game_id):
    return next((g for g in GAMES if g.id == game_id), None)
