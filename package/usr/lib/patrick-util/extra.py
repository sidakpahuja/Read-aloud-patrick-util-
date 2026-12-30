from pathlib import Path
import json, shutil, subprocess, os, tempfile
import core,discovery

def factorio():
    folder=discovery.games().get('427520')
    if not folder:raise ValueError('Install the native Steam version of Factorio and run it once first.')
    version=json.loads((folder/'data/base/info.json').read_text())['version']
    minor='.'.join(version.split('.')[:2])
    if minor not in ('2.0','2.1') or not (folder/'bin/x64/factorio').is_file():
        raise ValueError('Requires native Linux Factorio 2.0 or 2.1.')
    client=shutil.which('steam')
    if not client:raise ValueError('Native Steam is required to launch this profile.')
    mods=core.BASE/('factorio-'+minor)
    mods.mkdir(mode=0o700,parents=True,exist_ok=True)
    dest=mods/'patrick-gracekit_1.0.0'
    info=json.loads((core.ROOT/'factorio/info.json').read_text())
    info['factorio_version']=minor
    expected={'info.json':json.dumps(info).encode(),'control.lua':(core.ROOT/'factorio/control.lua').read_bytes()}
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=core.BASE) as d:
            stage=Path(d)/dest.name
            stage.mkdir()
            for k,v in expected.items():(stage/k).write_bytes(v)
            stage.rename(dest)
    if {p.name:p.read_bytes() for p in dest.iterdir()}!=expected:
        raise ValueError('Mod copy changed. Check '+str(dest))
    subprocess.Popen([client,'-applaunch','427520','--mod-directory',str(mods)])
    return 'Sent launch request to Steam. Open the Gracekit button in a solo map.'

def luanti(folder):
    if not folder or not folder.is_dir():raise ValueError('Choose your Luanti mods directory.')
    target=folder/'patrick_gracekit'
    if target.exists():raise ValueError('Already exists. No files overwritten: '+str(target))
    with tempfile.TemporaryDirectory(dir=folder) as d:
        staging=Path(d)/'mod'
        shutil.copytree(core.ROOT/'luanti',staging)
        staging.rename(target)
    return 'Installed. Enable patrick_gracekit in your solo world and type /gracekit.'
