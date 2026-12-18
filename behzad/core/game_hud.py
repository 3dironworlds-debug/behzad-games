"""Persian, game-specific HUD derived exclusively from authoritative snapshots."""
from .menu import fa_number as n

def player_status(game,row,target):
    s,x,y,angle,score,moving,act,energy,aux=row
    val=n(round(energy));pts=n(score);extra=n(aux);progress=min(100,round(score*100/max(1,target)))
    if game in ('naval','robots','wizards'):
        return round(energy),'انهدام: '+pts+' • سلامتی: '+val+'٪'+(' • سپر فعال' if aux==1 else ' • قدرت ویژه' if aux==2 else '')
    if game=='galaxy':return round(energy),'مهاجم نابودشده: '+pts+' • سلامتی: '+val+'٪'
    if game=='monsters':return round(energy),'دفاع موفق: '+pts+' • سلامت پایگاه: '+val+'٪'
    if game=='soccer':return progress,'گل: '+pts+' • هدف: '+n(target)
    if game=='basket':return progress,'امتیاز سبد: '+pts+' • هدف: '+n(target)
    if game in ('moto','jetski'):return round(energy),'مسیر: '+pts+'٪ • سرعت: '+extra+'٪ • نیترو: '+val+'٪'
    if game=='golf':return progress,'حفره: '+pts+' از '+n(target)+' • ضربه: '+extra+' • قدرت: '+val+'٪'
    if game=='jewels':return progress,'جواهرات حذف‌شده: '+pts+' • زنجیره: '+extra+' • هدف: '+n(target)
    if game=='blocks':return progress,'ردیف: '+n(score//5)+' • امتیاز: '+pts
    if game=='fishing':return progress,'امتیاز صید: '+pts+(' • ماهی روی قلاب' if aux else '')
    if game=='miners':return progress,'الماس: '+n(score//2)+' • امتیاز: '+pts
    if game=='dinos':return round(energy),'تخم‌های نجات‌یافته: '+pts+' • انرژی: '+val+'٪'+(' • در حال حمل' if aux else '')
    if game=='rescue':return round(energy),'عملیات موفق: '+pts+' • آب: '+val+'٪'
    if game=='archery':return round(energy),'امتیاز: '+pts+' • قدرت: '+val+' • زاویه: '+extra
    if game=='kitchen':return progress,'سفارش: '+pts+' • '+('آماده تحویل' if aux>3 else 'مواد خام' if aux else 'دست خالی')
    return round(energy) if game=='treasure' else progress,'امتیاز: '+pts

def match_status(state,names):
    if state['phase']=='finished':
        if state['mode']=='cooperative':return 'ماموریت موفق!' if state['success'] else 'ماموریت کامل نشد'
        return 'برنده: '+names.get(state['winners'][0],n(state['winners'][0]+1)) if state['winners'] else 'نتیجه مساوی'
    label='هدف مشترک' if state['mode']=='cooperative' else 'هدف امتیاز'
    if state['game']=='golf':label='حفره‌های کامل؛ برتری با ضربه کمتر'
    if state['game'] in ('moto','jetski'):return 'پیشرفت پیشتاز: '+n(state['goal'])+'٪'
    return label+': '+n(state['goal'])+' / '+n(state['target'])
