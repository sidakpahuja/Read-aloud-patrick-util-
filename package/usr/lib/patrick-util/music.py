from pathlib import Path
import shutil, tempfile, json, subprocess
from gi.repository import Gtk as G

uuid='patrick-island@sidak'
folder=Path.home()/'.local/share/cinnamon/extensions'/uuid
dest=folder/'extension.js'
backup=folder/'extension.js.before-universal'
source=Path(__file__).with_name('music.js')

def write(p,data):
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(data)
    Path(f.name).replace(p)

def install():
    if dest.exists() and dest.read_bytes()==source.read_bytes():return 'Universal player already installed.'
    folder.mkdir(parents=True,exist_ok=True)
    data=source.read_bytes()
    if dest.exists() and dest.read_bytes()!=data:
        if backup.exists() and dest.read_bytes()!=backup.read_bytes():
            raise ValueError('An earlier backup exists. Move it before replacing a modified island.')
        if not backup.exists(): shutil.copy2(dest,backup)
    meta=folder/'metadata.json'
    if not meta.exists():
        write(meta,json.dumps(dict(uuid=uuid,name='Patrick Dynamic Island',description='Desktop Spotify controls',**{'cinnamon-version':['6.6']})).encode())
    write(dest,data)
    return 'Installed. Restart Cinnamon with Alt + F2, r, Enter. Enable Patrick Dynamic Island in Extensions.'

def restore():
    if not backup.exists(): return 'No previous island saved. Disable Patrick Dynamic Island in Extensions.'
    if dest.read_bytes()!=source.read_bytes(): return 'Island changed since installation. Your edits were preserved.'
    write(dest,backup.read_bytes())
    return 'Previous island restored. Restart Cinnamon with Alt + F2, r, Enter.'

