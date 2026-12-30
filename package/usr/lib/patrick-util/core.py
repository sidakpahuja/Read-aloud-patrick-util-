from pathlib import Path
import hashlib, json, os, shutil, subprocess, tarfile, tempfile

ROOT = Path(__file__).resolve().parent
BASE = Path(os.getenv('XDG_DATA_HOME') or Path.home()/'.local/share')/'patrick-util'
ENGINE = 'ermod-engine-v0.9.0-linux-x86_64'
SHA = '93627dbce456e9bb4f6a03ab131a898e335352280521edc15bb9b6ddfe3a519d'
RANGES={'boss':(0,75,50,25),'attack':(0,2,5,10,99)}
OPTIONS = {
 'ward': ('Damage shield','Block standard physical and elemental hits. Falls and status can still kill.'),
 'attack': ('Attack multiplier','Boost physical and elemental damage. Even 99× can take multiple hits.'),
 'stamina': ('No action stamina cost','Reduce the stamina cost of actions to zero.'),
 'fp': ('Free casting','Set FP costs for spells and weapon arts to zero.'),

 'boss': ('Boss health cap','Nearby bosses in fog fights • experimental, may skip phases'),
 'summon_anywhere': ('Spirit ashes anywhere','Summon one spirit outside the usual zones.'),
 'revive': ('Revive Torrent','Attempt a revive after 180 frames without remounting.'),
 'overlay': ('Session tracker','Show runes earned, last pickup and deaths on screen.'),
 'level60': ('Start at level 60','Each class keeps a distinct attribute spread.'),
 'class_flasks': ('Extra flasks','6 Crimson and 4 Cerulean. Wretch also gets 3 Golden Seeds.'),
}
def validate(opts):
    for key,value in opts.items():
        if key not in OPTIONS or type(value) != int or value not in RANGES.get(key,(0,1)):
            raise ValueError('Invalid setting: '+key)
    return opts

def load():
    try:
        return validate(json.loads((BASE/'settings.json').read_text()))
    except (OSError,ValueError,AttributeError):
        return {}

def save(opts):
    BASE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=BASE,mode='w',delete=False) as f:
        json.dump(validate(opts),f)
    os.replace(f.name,BASE/'settings.json')

def prepare(opts):
    validate(opts)
    archive = ROOT/'eng.tgz'
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA:
        raise ValueError('Engine archive damaged. Reinstall Patrick UTIL.')
    BASE.mkdir(mode=0o700,parents=True,exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=BASE))
    try:
        with tarfile.open(archive) as bundle:
            bundle.extractall(work,filter='data')
        target=BASE/ENGINE
        if not target.exists():
            (work/ENGINE).rename(target)
        for name in ('ermod-engine','ermod-launcher.exe','ermod-runtime.dll'):
            if (work/ENGINE).exists() and (work/ENGINE/name).read_bytes() != (target/name).read_bytes():
                raise ValueError('Engine files changed. Remove '+str(target)+' and retry.')
        mods = work/'mods'
        mods.mkdir()
        for key, value in opts.items():
            if value:
                src = (ROOT/'mods'/(key+'.lua')).read_text()
                if key=='attack':
                    src=src.replace(' = 10',f' = {value}')
                if key=='boss':
                    src=src.replace('local percent = 50',f'local percent = {value}')
                (mods/(key+'.lua')).write_text(src)
        exe = target/'ermod-engine'
        if any(opts.values()):check([exe,'mod','verify',*sorted(mods.glob('*.lua'))])
        token=''.join(f'{opts.get(k,0):02}' for k in OPTIONS)
        ready=BASE/('v2-mods-'+token)
        if not ready.exists():
            mods.rename(ready)
        elif {x.name:x.read_bytes() for x in mods.iterdir()} != {x.name:x.read_bytes() for x in ready.iterdir()}:
            raise ValueError('Unexpected mod files in '+str(ready))
        return ready
    finally:
        shutil.rmtree(work,ignore_errors=True)

def check(cmd):
    result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=45,text=True,errors='replace')
    if result.returncode:
        raise RuntimeError(result.stdout[-1600:] or 'Engine check failed.')
    return result.stdout

def run(opts,launch,report):
    mods=prepare(opts)
    cmd=[BASE/ENGINE/'ermod-engine','--mods',mods]
    report('Checking Steam and Proton…')
    details=check(cmd+['--dry-run'])
    if not launch:
        return 'Setup check passed. Game not launched.\n'+details[-1100:]
    report('Starting Elden Ring…   •   Keep this window open.')
    with (BASE/'last-launch.log').open('w') as out:
        result=subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError((BASE/'last-launch.log').read_text(errors='replace')[-1300:] or 'Launch failed. See engine logs.')
    return 'Launcher finished. Close the game before starting another session.'

def backup(prefixes):
    import zipfile
    saves=[]
    for i,p in enumerate(prefixes):
        folder=p/'drive_c/users/steamuser/AppData/Roaming/EldenRing'
        for path in folder.glob('*/ER0000.sl2*'):
            if path.is_file() and path.name in {'ER0000.sl2','ER0000.sl2.bak'} and path.parent.name.isdigit():
                saves.append((path,f'prefix-{i}/{path.parent.name}/{path.name}'))
    if not any(p.suffix=='.sl2' for p,_ in saves):
        raise ValueError('No standard Elden Ring save found in Steam Proton prefixes. Create a character first.')
    folder=BASE/'backups'
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    import datetime
    dest=folder/(datetime.datetime.now().strftime('EldenRing-%Y%m%d-%H%M%S-%f')+'.zip')
    with tempfile.NamedTemporaryFile(dir=folder) as f:
        with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for path,name in saves:
                before=path.stat()
                z.write(path,name)
                if not before.st_size or path.stat().st_mtime_ns!=before.st_mtime_ns:
                    raise ValueError('A save is empty or changing. Close Elden Ring and try again.')
        f.flush()
        with zipfile.ZipFile(f.name) as z:
            if z.testzip():raise ValueError('Backup verification failed.')
        os.link(f.name,dest)
    return 'Vanilla save backup verified.\n'+str(dest)
