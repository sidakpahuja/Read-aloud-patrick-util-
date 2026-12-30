import gi,subprocess,shutil,json,os
from pathlib import Path
from gi.repository import Gio,GLib,Gtk as G
import music
home=Path.home()
config=home/'.config/patrick-util/search.json'
def prefs():
    try:
        d=json.loads(config.read_text())
        if isinstance(d,dict):return d
    except (ValueError,OSError):pass
    return {}
def save(d):
    config.parent.mkdir(parents=True,exist_ok=True)
    if config.exists():shutil.copy2(config,config.with_suffix('.bak'))
    music.write(config,json.dumps(d).encode())

def settings(name,path=None):
    schema=Gio.SettingsSchemaSource.get_default().lookup(name,True)
    if not schema: raise RuntimeError('Cinnamon settings unavailable. Use Keyboard → Custom Shortcuts.')
    return Gio.Settings.new_full(schema,None,path)

def shortcut(enable):
    root='org.cinnamon.desktop.keybindings'
    base=settings(root)
    ids=list(base.get_strv('custom-list'))
    def custom(k):return settings(root+'.custom-keybinding','/org/cinnamon/desktop/keybindings/custom-keybindings/'+k+'/')
    own=None
    for k in ids:
        if not k or k.startswith('__'): continue
        obj=custom(k)
        if obj.get_string('command')=='/usr/bin/patrick-search' and obj.get_string('name')=='Patrick Search':
            own=k
        elif enable and any(conflict(b) for b in obj.get_strv('binding')):
            raise ValueError('Shortcut in use by '+obj.get_string('name')+'. Open Keyboard to change it.')
    if enable:
        for s in ('wm','media-keys'):
            obj=settings(root+'.'+s)
            for k in obj.props.settings_schema.list_keys():
                value=obj.get_value(k)
                if value.get_type_string()=='as' and any(conflict(b) for b in value.unpack()):
                    raise ValueError('Shortcut in use by '+k)
        key=own or next('custom'+str(i) for i in range(1000) if 'custom'+str(i) not in ids and not custom('custom'+str(i)).get_string('command'))
        obj=custom(key)
        if not all([obj.set_string('name','Patrick Search'),obj.set_string('command','/usr/bin/patrick-search'),obj.set_strv('binding',['<Control><Shift>grave'])]):raise ValueError('Shortcut is locked.')
        if not own:ids.append(key)
    elif own:
        ids.remove(own)
    if not base.set_strv('custom-list',ids):raise ValueError('Shortcut list is locked.')
    if not enable and own:
        for k in ('binding','command','name'):custom(own).reset(k)
    Gio.Settings.sync()
    return 'Shortcut enabled. Try Ctrl + Shift + `.' if enable else 'Patrick Search shortcut removed.'
def conflict(b):
    b=b.lower().replace('<primary>','<control>').replace('<ctrl>','<control>')
    return '<control>' in b and ('<shift>' in b or 'asciitilde' in b) and b.endswith(('grave','asciitilde','0x31'))

def command(*args):
    if args[0]=='/usr/bin/python3' and not Path(args[1]).exists():raise ValueError('Patrick Studio was not found in your home folder.')
    subprocess.Popen(args,start_new_session=True)
    return 'Command sent.'
def service(action):
    r=subprocess.run(['systemctl','--user','--no-block',action,'patrick.service'],capture_output=True,text=True,timeout=3)
    return r.stderr.strip() or 'Voice service request sent.'
def island(active):
    obj=settings('org.cinnamon')
    names=list(obj.get_strv('enabled-extensions'))
    if active and not music.dest.exists():raise ValueError('Install the player first.')
    names=[s for s in names if s.lstrip('!')!=music.uuid]
    if active:names.append(music.uuid)
    if not obj.set_strv('enabled-extensions',names):raise ValueError('Extension settings locked.')
    Gio.Settings.sync()
    return 'Island enabled.' if active else 'Island disabled.'
def build(w,box,add,label):
    def page(k,title,desc):
        w.nav.append(k,title)
        p=box(True,16)
        w.stack.add_named(p,k)
        add(p,label(title,'hero'))
        add(p,label(desc,'hint'))
        return p
    start=page('home','Your workspace','Choose a tool. Your saved settings stay in place when you close this window.')
    grid=add(start,G.Grid(column_spacing=14,row_spacing=14,column_homogeneous=True))
    for i,(key,title,desc,icon) in enumerate([
        ('search','Patrick Search','Apps, files and quick actions','system-search-symbolic'),
        ('island','Dynamic Island','Desktop media player','audio-x-generic-symbolic'),
        ('voice','Patrick Voice','Listening and assistant settings','audio-input-microphone-symbolic'),
        ('reader','Read aloud','PDF narration and writing mode','audio-speakers-symbolic'),
        ('games','Gracekit','Games and custom switches','applications-games-symbolic')]):
        b=G.Button();b.set_name('tile');inner=box(True,9);b.add(inner)
        pic=add(inner,G.Image.new_from_icon_name(icon,G.IconSize.LARGE_TOOLBAR));pic.set_halign(G.Align.START)
        add(inner,label(title,'tiletitle'));add(inner,label(desc,'hint'))
        b.connect('clicked',lambda _,k=key:w.nav.set_active_id(k))
        grid.attach(b,i%2,i//2,1,1)
    add(start,label('PATRICK UTIL    /    2.6','tag'))
    games=page('games','Gracekit','Choose a game or manage your custom switches.')
    for key,name in [('ring','Elden Ring'),('factory','Factorio'),('luanti','Luanti'),('custom','Custom switches')]:
        b=add(games,G.Button(label=name))
        b.connect('clicked',lambda _,k=key:w.nav.set_active_id(k))
    for k,title,desc in [('search','Patrick Search','Ctrl + Shift + `    ·    Search by name, use / for files or = for maths.'),('island','Dynamic Island','Only visible on an empty desktop. Keep your current player or install the universal version.'),('voice','Patrick Voice','Voice runs independently. Stop it to release the microphone. Studio contains voice and model preferences.')]:
        p=page(k,title,desc)
        status=label('','status')
        # Bind each row to its own status label.
        def actions(entries,p=p,status=status):
            row=add(p,box(False,8))
            def call(_,fn):
                try: status.set_text(str(fn() or ''))
                except Exception as e:status.set_text(str(e))
            for i,(text,fn) in enumerate(entries):
                b=add(row,G.Button(label=text));b.connect('clicked',call,fn)
                if not i:b.set_name('primary')
        if k=='search':
            actions([('Try search',lambda:command('/usr/bin/patrick-search')),('Bind shortcut',lambda:shortcut(True)),('Remove shortcut',lambda:shortcut(False))])
            d=prefs();checks={}
            for key,name in [('files','Include local filenames'),('web','Offer web search on Enter'),('windows','Include open windows')]:
                c=add(p,G.CheckButton(label=name));c.set_active(d.get(key,True));checks[key]=c
            add(p,label('Optional extra folder for file search, such as your HDD mount point','hint'))
            path=add(p,G.Entry());path.set_text(d.get('folder',''))
            def commit():
                extra=path.get_text().strip()
                if extra and not Path(extra).expanduser().is_dir():return 'Choose an existing folder.'
                save(dict(folder=extra,**{k:v.get_active() for k,v in checks.items()}))
                return 'Saved for the next search.'
            actions([('Save preferences',commit),('Keyboard',lambda:command('cinnamon-settings','keyboard'))])
        if k=='island':
            actions([('Enable',lambda:island(True)),('Disable',lambda:island(False)),('Extensions',lambda:command('cinnamon-settings','extensions'))])
            add(p,label('Universal player   /   Spotify, browsers and other MPRIS players','tiletitle'))
            add(p,label('Disable the island first. After installation or restore, press Alt + F2, type r and press Enter on X11. Then enable it again.','hint'))
            actions([('Install universal player',music.install),('Restore previous',music.restore)])
        if k=='voice':
            actions([('Open Studio',lambda:command('/usr/bin/python3',str(home/'.local/share/patrick-studio/studio.py'))),('Start',lambda:service('start')),('Stop',lambda:service('stop')),('Restart',lambda:service('restart'))])
            add(p,label('Ollama can keep the Patrick model in video memory after Voice stops.','hint'))
            actions([('Unload Patrick model',lambda:command('ollama','stop','patrick'))])
        add(p,status)

    import reader
    w.reader = reader.ReaderPage(w,box,add,label)
