"""ابزار عیب‌یابی فارسی، بدون اینترنت؛ اجرا از پوشه اصلی."""
import argparse,json,sys,time,platform,psutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from behzad.core.qa import quick,simulation,impaired_link
from behzad.network.engine import Host,Client,discover
from behzad.network.protocol import GAME_PORT,DISCOVERY_PORT

def loopback():
    host=client=None
    try:
        host=Host('آزمون',bind='127.0.0.1',port=0,discovery_port=0);rooms=discover(bind='127.0.0.1',port=host.discovery_port,timeout=.5,targets=['127.0.0.1']);client=Client('127.0.0.1',host.port,interval=.1,idle=2,retries=0);deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            s=client.snapshot()
            if s['tcp_ms'] is not None and s['udp_ms'] is not None:break
            time.sleep(.025)
        s=client.snapshot();return {'discovery':any(r.id==host.id for r in rooms),'tcp_ms':s['tcp_ms'],'udp_ms':s['udp_ms'],'connected':s['status']=='connected'}
    finally:
        if client:client.close()
        if host:host.close()

def main():
    p=argparse.ArgumentParser(description='عیب‌یابی آفلاین مجموعه بازی‌های بهزاد');p.add_argument('--full',action='store_true',help='شبیه‌سازی همه بازی‌ها و اختلال شبکه');p.add_argument('--output',default='diagnostics.json');a=p.parse_args();proc=psutil.Process();rss=proc.memory_info().rss;cpu=time.process_time();start=time.perf_counter();d=quick()
    try:d['loopback']=loopback()
    except (OSError,ValueError) as e:d['loopback']={'discovery':False,'connected':False,'tcp_ms':None,'udp_ms':None,'error':str(e)}
    if a.full:
        d['simulation']=simulation();d['impairment']=impaired_link();d['udp_blocked']=impaired_link(loss=1.)
    d['process']={'rss_before_mib':round(rss/2**20,2),'rss_after_mib':round(proc.memory_info().rss/2**20,2),'cpu_seconds':round(time.process_time()-cpu,3),'wall_seconds':round(time.perf_counter()-start,3)}
    Path(a.output).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    print('گزارش عیب‌یابی مجموعه بازی‌های بهزاد')
    print('منابع گمشده:',len(d['missing_assets']),'| خطاهای صوتی:',len(d['audio']['errors']),'| خطاهای ساختاری واژه‌ها:',len(d['dictionary']['errors']))
    print('رابط گرافیکی:', 'در دسترس' if d['qt_available'] else 'PySide6 نصب نیست')
    print('کشف اتاق داخلی:', 'موفق' if d['loopback']['discovery'] else 'ناموفق','| تأخیر TCP / UDP:',d['loopback']['tcp_ms'],d['loopback']['udp_ms'],'میلی‌ثانیه')
    print('نتیجه در',a.output,'ذخیره شد. آزمون داخلی جایگزین آزمون دو رایانه نیست.')
    bad=bool(d['missing_assets'] or d['audio']['errors'] or d['dictionary']['errors'] or not d['loopback']['discovery'] or not d['loopback']['connected'] or d['loopback']['tcp_ms'] is None or d['loopback']['udp_ms'] is None or any(x['invalid'] for x in d.get('simulation',[])) or any(not x['final_sync'] for x in d.get('impairment',[])+d.get('udp_blocked',[])))
    return int(bad)
if __name__=='__main__':sys.exit(main())
