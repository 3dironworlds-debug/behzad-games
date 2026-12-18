"""Advanced local campaign: measurable goals and bounded upgrades.
The classic campaign, LAN contract and original save fields remain unchanged.
"""
from .career import IDS, COOP, outcome, scores

# Main objective units and thresholds for each genre. Final success also requires a normal win.
OBJECTIVES={
 'tanks':('انهدام تانک رقیب',(1,2,2,3,3)), 'maze':('صندوق‌های تخریب‌شده در میدان',(1,2,3,3,4)),
 'falling':('ثانیه بقا',(5,8,10,12,15)), 'catmouse':('پنیر جمع‌شده',(1,2,2,3,4)),
 'pong':('امتیاز راکت',(2,3,4,5,6)), 'words':('واژه هدف',(1,2,2,3,3)),
 'air':('انهدام هواپیما',(1,2,2,3,3)), 'race':('دور کامل',(1,1,2,2,3)),
 'archery':('تیر موفق',(1,2,2,3,3)), 'fireice':('پیشرفت گروهی',(5,5,5,5,5)),
 'volley':('امتیاز والیبال',(2,2,3,4,5)), 'bubbles':('امتیاز حباب',(3,6,9,12,15)),
 'kitchen':('سفارش تحویلی گروه',(8,8,8,8,8)), 'treasure':('ارزش گنج',(2,3,4,5,6)),
 'naval':('کشتی منهدم‌شده',(1,2,2,3,6)), 'robots':('ربات شکست‌خورده',(1,2,2,3,6)),
 'galaxy':('مهاجم شکست‌خورده',(3,5,7,9,20)), 'monsters':('دشمن دفع‌شده گروه',(24,24,24,24,24)),
 'soccer':('گل',(1,1,2,2,3)), 'basket':('امتیاز بسکتبال',(2,3,4,6,8)),
 'moto':('درصد مسیر',(25,40,60,80,100)), 'jetski':('درصد مسیر',(25,40,60,80,100)),
 'golf':('حفره موفق',(1,1,2,2,3)), 'jewels':('امتیاز جواهر',(6,12,18,24,30)),
 'blocks':('امتیاز بلوک',(4,6,8,10,12)), 'fishing':('امتیاز صید',(2,4,6,8,10)),
 'miners':('امتیاز استخراج',(2,4,6,8,10)), 'dinos':('تخم تحویلی',(1,2,2,3,4)),
 'rescue':('آتش خاموش / فرد نجات‌یافته گروه',(12,12,12,12,12)), 'wizards':('جادوگر شکست‌خورده',(1,2,2,3,6)),
}
UPGRADE_COST=(12,24,36)
ROLES=('زمان‌بان','متخصص ابزار','پشتیبان')
# Roles are deliberately asymmetric, and selected independently from the visual avatar.
ROLE_HELP=('مهلت شروع ۸ ثانیه بیشتر','توان اولیه یا بازیابی سریع‌تر متناسب با قوانین بازی','یک بار استفاده اضافه از قدرت کمکی')
ELITES={'naval':'ناو زرهی توفان','robots':'ربات نگهبان آهنین','wizards':'جادوگر سایه‌ها','galaxy':'فرمانروای کهکشان','monsters':'غول بزرگ جنگل'}

def objective(game,level):
    if game not in IDS or type(level) is not int or not 1<=level<=5:raise ValueError('مأموریت نامعتبر')
    label,targets=OBJECTIVES[game];return label,targets[level-1]

def mission_text(game,level):
    label,target=objective(game,level)
    return f'پیروزی و حداقل {target} {label}'+('؛ بدون مصرف قدرت کمکی' if level==4 else '')+('؛ رویارویی با '+ELITES[game] if level==5 and game in ELITES else '')

def progress(game,w,initial_crates=0):
    if game=='maze':return max(0,initial_crates-len(w.crates))
    if game=='words':return len(w.found)
    if game in COOP:return int(w.goal)
    return max(0,int(w.players[0].score))

def evaluate(game,level,s,used):
    """Only a real finished round can unlock a chapter. A draw never suffices."""
    if s.get('phase')!='finished':return False
    return outcome(s)[0]=='win' and s['mastery']['progress']>=s['mastery']['target'] and (level!=4 or used==0)
