import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk as G,Gdk,Gio,GLib,Pango
import subprocess,threading,ast,operator,math,os,time,shutil,urllib.parse
from hub import prefs,home,command
ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod,ast.USub:operator.neg,ast.UAdd:operator.pos}
def calc(q):
    def expr(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):return n.value
        if isinstance(n,ast.BinOp) and type(n.op) in ops:return ops[type(n.op)](expr(n.left),expr(n.right))
        if isinstance(n,ast.UnaryOp) and type(n.op) in ops:return ops[type(n.op)](expr(n.operand))
        raise ValueError()
    if len(q)>120:raise ValueError()
    v=expr(ast.parse(q.strip(),mode='eval').body)
    if not math.isfinite(v):raise ValueError()
    return str(v)
def score(q,s):
    s=s.casefold()
    if q==s:return 0
    if s.startswith(q):return 1
    if all(t in s for t in q.split()):return 2
    return 9
def files(q,extra,cancel):
    seen=set()
    roots=[home/d for d in ('Downloads','Desktop','Documents','Pictures','Music','Videos')]
    if extra:roots.append(home.__class__(extra).expanduser())
    roots.append(home)
    end=time.monotonic()+4
    for folder in roots:
        for root,dirs,names in os.walk(folder):
            if cancel.is_set() or time.monotonic()>end:return
            if root in seen:dirs.clear();continue
            seen.add(root)
            dirs[:]=[d for d in dirs if not d.startswith('.') and d not in ('node_modules','venv','patrick-env','__pycache__')]
            for f in dirs+names:
                if cancel.is_set():return
                if not f.startswith('.') and score(q,f)<9:
                    yield os.path.join(root,f)
def copy(v):
    c=G.Clipboard.get(Gdk.SELECTION_CLIPBOARD);c.set_text(v,-1);c.store()
def launch(app):
    if app.get_active_window():app.get_active_window().present();return
    cfg=prefs()
    w=G.ApplicationWindow(application=app,title='Patrick Search',decorated=False)
    w.set_keep_above(True);w.set_position(G.WindowPosition.CENTER);w.set_default_size(660,440)
    css=G.CssProvider();css.load_from_data(b"""
    window, list, viewport {background:#101517;color:#eff6f4;}
    window {border:1px solid #374446;}
    entry {background:#192124;color:#f2faf8;border:1px solid #314446;border-radius:12px;padding:13px;font-size:18px;box-shadow:none;}
    row {border-radius:9px;padding:10px;color:#ebf2f0;}
    row:hover {background:#1a2426;}
    row:selected {background:#203e36;color:#a1f6d0;}
    #muted {color:#9eb4af;font-size:12px;}
    """);G.StyleContext.add_provider_for_screen(w.get_screen(),css,800)
    box=G.Box(orientation=G.Orientation.VERTICAL,spacing=10);box.set_border_width(16);w.add(box)
    e=G.Entry(placeholder_text='Search apps, settings, windows and files');e.set_icon_from_icon_name(0,'system-search-symbolic');box.pack_start(e,False,False,0)
    scroll=G.ScrolledWindow();scroll.set_policy(G.PolicyType.NEVER,G.PolicyType.AUTOMATIC);box.pack_start(scroll,True,True,0)
    lst=G.ListBox();scroll.add(lst)
    hint=G.Label(xalign=0);hint.set_name('muted');box.pack_start(hint,False,False,0)
    items=[]
    def add(name,kind,fn,icon='system-run-symbolic'):
        items.append((name,kind,fn,icon))
    for a in Gio.AppInfo.get_all():
        if a.should_show():add(a.get_display_name(),'App',lambda a=a:a.launch([],None),a.get_icon() or 'application-x-executable')
    for s in ('Sound','Display','Keyboard','Bluetooth','Notifications','Themes','Extensions','Power','Mouse','Backgrounds'):
        add(s+' settings','Settings',lambda s=s:command('cinnamon-settings',s.lower()),'preferences-system-symbolic')
    for name,args in [('Clipboard history',['copyq','toggle']),('Play or pause',['playerctl','play-pause']),('Next track',['playerctl','next']),('Previous track',['playerctl','previous']),('Mute audio',['pactl','set-sink-mute','@DEFAULT_SINK@','toggle']),('Open terminal',['x-terminal-emulator'])]:
        if shutil.which(args[0]):add(name,'Action',lambda a=args:command(*a))
    if cfg.get('windows',True) and shutil.which('wmctrl'):
        try:
            for line in subprocess.check_output(['wmctrl','-l'],text=True,errors='replace',timeout=.45).splitlines():
                parts=line.split(None,3)
                if len(parts)==4 and parts[1]!='-1':add(parts[3],'Window',lambda i=parts[0]:command('wmctrl','-ia',i),'view-restore-symbolic')
        except (OSError,subprocess.SubprocessError):pass
    for f in ['Downloads','Documents','Desktop','Pictures','Music','Videos']:
        if (home/f).is_dir():add(f,'Folder',lambda f=f:command('xdg-open',str(home/f)),'folder-symbolic')
    token=threading.Event()
    def render(rows,append=False):
        if not append:
            for r in lst.get_children():r.destroy()
        for name,kind,fn,ico in rows:
            row=G.ListBoxRow();row.action=fn;row.set_tooltip_text(name)
            line=G.Box(spacing=12);row.add(line)
            img=G.Image.new_from_icon_name(ico,2) if isinstance(ico,str) else G.Image.new_from_gicon(ico,2)
            line.pack_start(img,False,False,0)
            l=G.Label(label=name,xalign=0,ellipsize=Pango.EllipsizeMode.MIDDLE);l.set_max_width_chars(46);line.pack_start(l,True,True,0)
            t=G.Label(label=kind);t.set_name('muted');line.pack_start(t,False,False,0);lst.add(row)
        lst.show_all()
        if not lst.get_selected_row() and lst.get_row_at_index(0):lst.select_row(lst.get_row_at_index(0))
        if not append:scroll.get_vadjustment().set_value(0)
    def update(*_):
        nonlocal token
        token.set();token=threading.Event();stop=token
        raw=e.get_text().strip();q=raw.casefold()
        hint.set_text('↑ ↓   Select      Enter   Open      Esc   Close       /   Files       =   Calculate')
        if q.startswith('='):
            try:
                v=calc(q[1:]);render([(v,'Copy result',lambda:copy(v),'accessories-calculator-symbolic')])
            except Exception:render([]);hint.set_text('Try = 25 * (48 + 2)')
            return
        only=q.startswith('/')
        if only:q=q[1:].strip()
        rows=[] if only else sorted((x for x in items if score(q,x[0])<9),key=lambda x:(score(q,x[0]),x[0].casefold()))
        if not q and not only:rows=sorted(items,key=lambda x:x[1]!='Action')
        rows=rows[:60]
        if q.startswith('volume ') and q[7:].isdigit() and len(q)<11 and int(q[7:])<=100:
            rows.insert(0,('Set volume to '+q[7:]+'%','Audio',lambda:command('pactl','set-sink-volume','@DEFAULT_SINK@',q[7:]+'%'),'audio-volume-high-symbolic'))
        def tail():
            if q and not only and cfg.get('web',True):render([('Search the web for “'+raw+'”','Web',lambda:command('xdg-open','https://www.google.com/search?q='+urllib.parse.quote_plus(raw)),'web-browser-symbolic')],True)
            if not lst.get_children():hint.set_text('No matches. Try a different filename or check Search preferences.')
        render(rows)
        if len(q)<2 or not cfg.get('files',True):tail();return
        def worker():
            out=[]
            def flush(batch,last):
                if not stop.is_set():
                    render(batch,True)
                    if last:tail()
                return False
            for i,path in enumerate(files(q,cfg.get('folder'),stop)):
                out.append((path.replace(str(home)+'/','~/',1),'Local',lambda p=path:command('xdg-open',p),'text-x-generic-symbolic'))
                if i in (0,5,15):GLib.idle_add(flush,out,False);out=[]
                if i>=39:break
            GLib.idle_add(flush,out,True)
        def begin():
            if not stop.is_set():threading.Thread(target=worker,daemon=True).start()
            return False
        GLib.timeout_add(220,begin)
    def run(_,r):
        if r:
            try:r.action()
            except Exception as err:hint.set_text(str(err));return
            w.destroy()
    def key(_,ev):
        k=ev.keyval;r=lst.get_selected_row()
        if k==Gdk.KEY_Escape:w.destroy()
        elif k in (Gdk.KEY_Return,Gdk.KEY_KP_Enter):run(None,r)
        elif k in (Gdk.KEY_Up,Gdk.KEY_Down):
            i=r.get_index() if r else 0
            n=lst.get_row_at_index(max(0,i+(1 if k==Gdk.KEY_Down else -1)))
            if n:
                lst.select_row(n);a=n.get_allocation();scroll.get_vadjustment().clamp_page(a.y,a.y+a.height)
        else:return False
        return True
    lst.connect('row-activated',run);e.connect('changed',update);w.connect('key-press-event',key)
    w.connect('destroy',lambda *_:token.set())
    w.show_all();update();e.grab_focus();w.present()
if __name__=='__main__':
    app=G.Application(application_id='io.patrickutil.Search')
    app.connect('activate',launch);app.run([])
