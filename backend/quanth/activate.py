"""Interactive, local-only paper activation. Never source user configuration as code."""
import os
import sys
import getpass
import json
import shlex
import tempfile
import plistlib
import subprocess
import webbrowser
import time
from pathlib import Path
from urllib.request import urlopen
from .engine import Lab

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT/'backend/quanth/.env'
EXAMPLE = PRIVATE.with_name('.env.example')
GROUPS = {
    'QUANTH_ASTRA': ('OpenAI Astra reports (metered API)', ['OPENAI_API_KEY']),
    'QUANTH_TELEGRAM': ('Telegram close alerts', ['TELEGRAM_BOT_TOKEN','TELEGRAM_CHAT_ID']),
    'QUANTH_EMAIL': ('Email close alerts', ['SMTP_HOST','SMTP_FROM','SMTP_TO','SMTP_USER','SMTP_PASSWORD']),
}
KEYS = ['ALPACA_API_KEY_ID','ALPACA_API_SECRET_KEY']
LABEL = 'local.quanth.paper'

def read(path):
    result = {}
    if path.exists():
        for line in path.read_text().splitlines():
            key,sep,raw=line.partition('=')
            if sep and key.strip().isidentifier():
                parts=shlex.split(raw,comments=True)
                if len(parts)<=1:
                    result[key.strip()]=parts[0] if parts else ''
    return result

def config():
    allowed=read(EXAMPLE)
    saved=read(PRIVATE)
    vector=read(ROOT/'backend/.env')
    for key in allowed:
        value=os.getenv(key) or saved.get(key) or (vector.get(key) if key in KEYS else '')
        if value:
            allowed[key]=value
    return allowed

def choose(prompt,default=False):
    ans=input(prompt+(' [Y/n] ' if default else ' [y/N] ')).strip().lower()
    return ans in ('yes','y') or (not ans and default)

def gather(c,keys):
    for k in keys:
        if not c.get(k):
            c[k]=getpass.getpass(k+' (hidden, Enter skips): ').strip()
        if not c[k]:
            return False
    return True

def save(c):
    # Preserve unrecognized settings and comments. Secrets stay in an ignored file.
    lines=PRIVATE.read_text().splitlines() if PRIVATE.exists() else []
    lines=[line for line in lines if line.partition('=')[0].strip() not in c]
    fd,name=tempfile.mkstemp(dir=PRIVATE.parent,prefix='.env.')
    temp=Path(name)
    try:
        with os.fdopen(fd,'w') as out:
            out.write('\n'.join(lines+[k+'='+shlex.quote(v) for k,v in c.items()])+'\n')
        temp.replace(PRIVATE)
    finally:
        temp.unlink(missing_ok=True)

def agent_path():
    return Path.home()/'Library/LaunchAgents'/(LABEL+'.plist')

def mac_service(remove=False):
    path=agent_path()
    domain='gui/'+str(os.getuid())
    if path.exists():
        if plistlib.loads(path.read_bytes()).get('Label')!=LABEL:
            raise SystemExit('Existing login item has an unexpected label. Left unchanged.')
        subprocess.run(['launchctl','bootout',domain+'/'+LABEL],check=False)
        path.unlink()
    if remove:
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    spec=dict(Label=LABEL,ProgramArguments=[sys.executable,'-m','quanth.activate','--worker'],
              WorkingDirectory=str(ROOT),EnvironmentVariables={'PYTHONPATH':str(ROOT/'backend')},
              RunAtLoad=True,KeepAlive=False,StandardErrorPath=str(ROOT/'data/local/agent.log'))
    path.write_bytes(plistlib.dumps(spec))
    subprocess.run(['launchctl','bootstrap',domain,str(path)],check=True)

def windows_login(remove=False, folder=None):
    if folder is None:
        folder=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Startup'
    path=folder/'QUANTH-paper.cmd'
    marker='@rem QUANTH daily paper launcher'
    if path.exists() and not path.read_text(encoding='ascii').startswith(marker):
        raise SystemExit('Existing startup file left untouched.')
    if remove:
        path.unlink(missing_ok=True)
        print('QUANTH sign-in startup removed. Stop a running console separately.')
        return
    # Use a fixed startup stub. Read the absolute path as UTF-8 data in PowerShell.
    folder.mkdir(parents=True,exist_ok=True)
    pointer=Path(os.environ['LOCALAPPDATA'])/'QUANTH'/'launcher.txt'
    pointer.parent.mkdir(parents=True,exist_ok=True)
    pointer.write_text(str(ROOT/'QUANTH Windows.cmd'),encoding='utf-8')
    path.write_text(marker+'\\n@echo off\\npowershell.exe -NoProfile -NonInteractive -Command "'
                    "$p = [IO.File]::ReadAllText((Join-Path $env:LOCALAPPDATA 'QUANTH/launcher.txt')); "
                    "& $p '--worker'"+'"\\n',encoding='ascii')
    print('QUANTH will start in a console when you sign in.')

def run_windows(open_browser):
    from .__main__ import main as serve
    sys.argv=['quanth']+(['--open'] if open_browser else [])
    serve()

def main():
    os.umask(0o077)
    os.chdir(ROOT)
    args=sys.argv[1:]
    if args==['--uninstall'] and sys.platform=='win32':
        windows_login(True)
        return
    if args==['--uninstall'] and sys.platform=='darwin':
        mac_service(True)
        return
    c=config()
    if args==['--status']:
        for key in KEYS+[v for _,keys in GROUPS.values() for v in keys]:
            print(key,'present' if c[key] else 'missing')
        return
    if args==['--worker']:
        if not all(c[k] for k in KEYS) or c['QUANTH_MODE']!='market':
            raise SystemExit('Paper configuration incomplete')
        os.environ.update(c)
        if sys.platform=='win32':
            return run_windows(True)
        os.execv(sys.executable,[sys.executable,'-m','quanth'])
    if args:
        raise SystemExit('Use --status or --uninstall')
    if not sys.stdin.isatty():
        raise SystemExit('Run from a private interactive terminal.')
    try:
        with urlopen('http://127.0.0.1:8765/state',timeout=3):
            raise SystemExit('Stop the current local QUANTH server before activating another.')
    except OSError:
        pass
    print('QUANTH • daily paper trading only. No broker orders. Keep this folder private.')
    print('Use Alpaca paper keys. Saved values are reused. No secrets go to GitHub.')
    c['QUANTH_MODE']='market'
    if sys.platform=='win32':
        c['QUANTH_EMAIL']='0'
        if any(c.get(k) for k in KEYS) and choose('Replace saved Alpaca and Telegram settings?',False):
            for name in KEYS+GROUPS['QUANTH_TELEGRAM'][1]:
                c[name]=''
    if not gather(c,KEYS):
        raise SystemExit('Missing Alpaca keys. Market mode was not enabled.')
    for key,(title,fields) in GROUPS.items():
        if sys.platform=='win32' and key=='QUANTH_EMAIL':
            continue
        enabled=choose('Enable '+title+'?',c[key]=='1' or (key=='QUANTH_TELEGRAM' and sys.platform=='win32'))
        c[key]='1' if enabled and gather(c,fields) else '0'
        print(title,'configured' if c[key]=='1' else 'off')
    print('Private configuration will be stored in backend/quanth/.env. Use a private, non-shared folder.')
    if not choose('Save and check the latest completed market session?',True):
        return
    os.environ.update(c)
    save(c)
    if c['QUANTH_TELEGRAM']=='1' and sys.platform=='win32':
        from .alerts import deliver
        if choose('Send a test alert to your configured Telegram chat?',True):
            if deliver('QUANTH paper • Telegram test. No broker orders.'):
                print('Telegram test failed. Check your bot token and chat ID.')
            else:
                print('Telegram accepted the test alert.')
    lab=Lab()
    with lab.db() as db:
        if lab.paused(db):
            if sys.platform!='win32' or not choose('Checks paused. Retry with these settings?'):
                raise SystemExit('Checks paused. Review System in the saved dashboard.')
            lab.pause(False)
    lab.run()
    v=lab.view()
    print('Latest check:',v['log'][:2])
    if v['paused'] or not v.get('paper'):
        raise SystemExit('Market check failed. Verify paper credentials, IEX coverage and network. No login item installed.')
    print('Last paper date:',v['paper']['dates'][-1],'Risk lock:',v['paper']['halt'] or 'clear')
    if sys.platform=='win32':
        if choose('Start QUANTH automatically at Windows sign-in?',True):
            windows_login()
        return run_windows(True)
    if sys.platform=='darwin' and choose('Start QUANTH now and at each Mac login?',True):
        mac_service()
        for _ in range(20):
            time.sleep(1)
            try:
                with urlopen('http://127.0.0.1:8765/state',timeout=3) as response:
                    if json.load(response).get('mode')=='market':
                        webbrowser.open('http://127.0.0.1:8765/')
                        return
            except OSError:
                continue
        raise SystemExit('Could not verify startup. Check data/local/agent.log and Mac folder permissions.')
    os.execv(sys.executable,[sys.executable,'-m','quanth','--open'])

if __name__=='__main__':
    main()
