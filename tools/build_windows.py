"""Build Windows x64 distribution on Windows only; fail closed on errors."""
import argparse, hashlib, json, os, shutil, struct, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NAME='BehzadGames'; VERSION='1.27.0'

def run(args,**kw):
    print('>',subprocess.list2cmdline([str(x) for x in args]),flush=True)
    subprocess.run([str(x) for x in args],cwd=ROOT,check=True,**kw)

def compiler(explicit=None):
    options=[explicit,os.environ.get('INNO_ISCC'),shutil.which('ISCC.exe')]
    for key in ('ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA'):
        if os.environ.get(key):
            base=Path(os.environ[key]);options.extend([base/'Inno Setup 6'/'ISCC.exe',base/'Programs'/'Inno Setup 6'/'ISCC.exe'])
    return next((Path(p).resolve() for p in options if p and Path(p).is_file()),None)

def build(portable_only=False,iscc=None):
    if sys.platform!='win32' or struct.calcsize('P')!=8:raise RuntimeError('ساخت فقط روی پایتون ۶۴ بیتی ویندوز انجام می‌شود.')
    compiler_path=None if portable_only else compiler(iscc)
    if not portable_only and compiler_path is None:raise RuntimeError('ابتدا Inno Setup 6.4 یا جدیدتر نصب کنید یا مسیر ISCC.exe را با --iscc مشخص کنید.')
    sys.path.insert(0,str(ROOT))
    from behzad.core.release import verify_manifest
    from behzad.core.resources import ASSETS
    from PySide6.QtWidgets import QApplication
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput,QSoundEffect
    from PIL import Image
    import PyInstaller,psutil
    m=json.loads((ROOT/'packaging/asset_manifest.json').read_text(encoding='utf-8'))
    if verify_manifest(ASSETS,m):raise RuntimeError('منابع با فهرست انتشار تطابق ندارند.')
    release=ROOT/'release';release.mkdir(exist_ok=True)
    for name in ('BUILD_RESULT.json','SHA256SUMS.txt','frozen_diagnostics.json',f'{NAME}-{VERSION}-Setup-x64.exe',f'{NAME}-{VERSION}-Portable-x64.zip'):
        (release/name).unlink(missing_ok=True)
    # Run actual Qt tests on build host before packaging; isolate settings.
    with tempfile.TemporaryDirectory() as temp:
        env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LOCALAPPDATA=temp)
        run([sys.executable,'-m','unittest','discover','-s','tests','-v'],env=env)
    dist=ROOT/'dist'/NAME
    if dist.exists():shutil.rmtree(dist)
    run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--windowed','--name',NAME,
         '--icon',ROOT/'assets/app.ico','--version-file',ROOT/'packaging/windows/version_info.txt',
         '--add-data',f'{ROOT / "assets"}:assets','--hidden-import','PySide6.QtMultimedia',
         '--hidden-import','PySide6.QtSvg','--hidden-import','psutil','--distpath',ROOT/'dist',
         '--workpath',ROOT/'build/pyinstaller','--specpath',ROOT/'build',ROOT/'main.py'])
    exe=dist/(NAME+'.exe')
    if not exe.is_file() or exe.open('rb').read(2)!=b'MZ':raise RuntimeError('فایل اجرایی معتبر پیدا نشد.')
    packaged_assets=dist/'_internal'/'assets'
    if verify_manifest(packaged_assets,m):raise RuntimeError('منابع نسخه اجرایی ناقص یا متفاوت هستند.')
    for file in ('firewall.ps1','Enable_LAN.bat','Remove_LAN.bat','DIAGNOSE.bat'):
        shutil.copy2(ROOT/'packaging/windows'/file,dist/file)
    shutil.copytree(ROOT/'docs',dist/'docs',dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.py','__pycache__'))
    shutil.copy2(ROOT/'packaging/asset_manifest.json',dist/'asset_manifest.json')
    with tempfile.TemporaryDirectory() as temp:
        env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LOCALAPPDATA=temp)
        run([exe,'--smoke-test'],env=env,timeout=45)
        report=Path(temp)/'diagnostics.json'
        run([exe,'--diagnose','--output',report],env=env,timeout=45)
        if not report.is_file():raise RuntimeError('گزارش نسخه اجرایی تولید نشد.')
        shutil.copy2(report,release/'frozen_diagnostics.json')
    # No marker inside installer source; installed settings live in LOCALAPPDATA.
    portable=ROOT/'build'/'portable'/NAME
    if portable.exists():shutil.rmtree(portable)
    shutil.copytree(dist,portable);(portable/'portable.mode').write_text('1.27.0\n',encoding='utf-8')
    with tempfile.TemporaryDirectory() as temp:
        env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LOCALAPPDATA=temp)
        run([portable/(NAME+'.exe'),'--smoke-test'],env=env,timeout=45)
        if not (portable/'data/logs/behzad.log').is_file():raise RuntimeError('تنظیمات قابل حمل تأیید نشد.')
        shutil.rmtree(portable/'data')
    zip_path=Path(shutil.make_archive(str(release/f'{NAME}-{VERSION}-Portable-x64'),'zip',root_dir=portable.parent,base_dir=NAME))
    artifacts=[zip_path]
    if compiler_path:
        setup=release/f'{NAME}-{VERSION}-Setup-x64.exe'
        if setup.exists():setup.unlink()
        run([compiler_path,ROOT/'packaging/windows/BehzadGames.iss'])
        if not setup.is_file() or setup.open('rb').read(2)!=b'MZ':raise RuntimeError('نصب‌کننده تولید نشد.')
        artifacts.append(setup)
    (release/'SHA256SUMS.txt').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in artifacts),encoding='utf-8')
    (release/'BUILD_RESULT.json').write_text(json.dumps({'version':VERSION,'platform':sys.platform,'python':sys.version,'artifacts':[p.name for p in artifacts],'frozen_smoke':'passed','physical_acceptance':'pending','signed':False},indent=2),encoding='utf-8')
    print('ساخت موفق. خروجی در پوشه release قرار دارد. پذیرش فیزیکی ویندوز هنوز لازم است.')

def main():
    p=argparse.ArgumentParser();p.add_argument('--portable-only',action='store_true');p.add_argument('--iscc');a=p.parse_args()
    try:build(a.portable_only,a.iscc)
    except (OSError,RuntimeError,subprocess.SubprocessError) as e:
        print('ساخت ناموفق:',e,file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
