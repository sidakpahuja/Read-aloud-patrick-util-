import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk as G, Gdk, GLib
import threading
import core, discovery, pages

STYLE=b"""
#tile {background:#192426;border:1px solid #2c3d40;padding:24px;border-radius:16px;color:#91eac6;}
#tile:hover {background:#203533;border-color:#75d4ad;}
#tiletitle {font-size:19px;font-weight:700;}
#primary {background:#8ce3be;}
#primary label {color:#0d211e;}

entry, combobox entry {color:#efefe8;background:#1b2628;}
menu, menuitem {background:#26393b;}
menuitem:hover {background:#396054;}
#brand {font-size:22px;font-weight:900;color:#8ce3be;}
textview text {background:#1b2628;color:#f5f2e8;}
window, viewport {background:#101718;color:#f5f2e8}
label {color:#f5f2e8;font-size: 15px;}
#hero {font-size:32px;font-weight:800;}
#tag {color:#e8c582;font-size:12px;font-weight:800;letter-spacing:1.6px;}
#hint {color:#aec0bd;font-size:13px;}
#status {color:#94dec6;font-size:13px;}
#row {background:#1b2628;border-radius:9px;padding:11px 16px;}
switch {background:#3c5051;border:0;min-width:48px;min-height:25px;}
switch:checked {background:#50b99b;}
switch slider {background:#f6f7ed;border:0;min-width:23px;min-height:23px;}
button {background:#28383a;color:#ffffff;border:0;border-radius:7px;padding:10px 17px;box-shadow:none;text-shadow:none;}
button:hover {background:#384d4f;}
button label {font-weight:600;}
#play {background:#edca89;}
#play:hover {background:#ffdda5;}
#play label {color:#18201d;}
#play:disabled {background:#716952;}
"""
def box(vertical=False,space=6):
    return G.Box(orientation=G.Orientation.VERTICAL if vertical else G.Orientation.HORIZONTAL,spacing=space)
def label(text,style=''):
    w=G.Label(label=text,xalign=0)
    w.set_name(style)
    w.set_line_wrap(True)
    w.set_max_width_chars(64)
    return w
def add(parent,widget,fill=False):
    parent.pack_start(widget,fill,fill,0)
    return widget

class Panel(G.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app,title='Patrick UTIL')
        self.set_default_size(800,min(840,Gdk.Screen.get_default().get_height()-100))
        self.set_icon_name('patrick-util')
        css=G.CssProvider()
        css.load_from_data(STYLE)
        G.StyleContext.add_provider_for_screen(self.get_screen(),css,800)
        self.outer=box(True,10)
        self.outer.set_border_width(22)
        self.add(self.outer)
        line=add(self.outer,box(False,16))
        add(line,label('Patrick UTIL','brand'))
        home=add(line,G.Button(label='Home'))
        home.connect('clicked',lambda *_:self.nav.set_active_id('home') if self.nav.get_sensitive() else None)
        add(line,label('','tag'),True)
        self.nav=add(line,G.ComboBoxText())
        for k,v in [('ring','Elden Ring'),('factory','Factorio'),('luanti','Luanti'),('custom','Custom switches')]:
            self.nav.append(k,v)
        self.stack=add(self.outer,G.Stack(),True)
        self.stack.set_vhomogeneous(False)
        self.stack.set_hhomogeneous(False)
        outer=box(True,10)
        self.stack.add_named(outer,'ring')
        line=add(outer,box())
        add(line,label('Elden Ring','hero'),True)
        self.steam=add(line,label('Steam   •   Proton','status'))
        scroll=add(outer,G.ScrolledWindow(),True)
        scroll.set_policy(G.PolicyType.NEVER,G.PolicyType.AUTOMATIC)
        self.list=box(True,6)
        scroll.add(self.list)
        self.values=core.load()
        self.controls={}
        self.busy=False
        for key,(title,hint) in core.OPTIONS.items():
            if key in ('ward','boss','level60'):
                section=label({'ward':'CRIMSON AMBER MEDALLION    /    EXPERIMENTAL','boss':'SESSION TOOLS','level60':'NEW CHARACTERS    /    PERMANENT STARTING VALUES'}[key],'tag')
                section.set_margin_top(9)
                section.set_margin_bottom(3)
                add(self.list,section)
            if key=='ward':
                add(self.list,label('Equip the talisman to apply these four effects. Unequip it to stop them.','hint'))
            row=add(self.list,box())
            row.set_name('row')
            desc=add(row,box(True,3),True)
            add(desc,label(title))
            add(desc,label(hint,'hint'))
            if key in core.RANGES:
                control=G.ComboBoxText()
                for v in core.RANGES[key]:
                    control.append(str(v),str(v)+('×' if key=='attack' else '%') if v else 'Off')
                control.set_active_id(str(self.values.get(key,0)))
                control.connect('changed',self.changed)
            else:
                control=G.Switch(active=bool(self.values.get(key)))
                control.connect('notify::active',self.changed)
            control.set_valign(G.Align.CENTER)
            self.controls[key]=add(row,control)
        add(outer,label('Separate save  •  Clear choices and relaunch to continue without mods. Damage and character creation persist.','hint'))
        self.status=add(outer,label('','status'))
        buttons=add(outer,box(False,10))
        self.reset=add(buttons,G.Button(label='Clear choices'))
        self.reset.connect('clicked',self.clear)
        self.backup=add(buttons,G.Button(label='Back up saves'))
        self.backup.connect('clicked',self.start,None)
        self.test=add(buttons,G.Button(label='Check setup'))
        self.test.connect('clicked',self.start,False)
        self.play=add(buttons,G.Button(label='Launch solo'),True)
        self.play.set_name('play')
        self.play.connect('clicked',self.start,True)
        pages.build(self,box,add,label)
        import hub
        hub.build(self,box,add,label)
        self.nav.connect('changed',self.navigate)
        self.connect('delete-event',self.closing)
        self._scanned=False
        self.show_all()
        self.nav.set_active_id('home')
    def closing(self,*_):
        if self.busy:return True
        if any('old' in r for r in self.store.rows):
            d=G.MessageDialog(transient_for=self,modal=True,message_type=G.MessageType.WARNING,text='Custom switches are still applied.')
            d.format_secondary_text('They remain active in your settings files until restored. Close the game before restoring.')
            d.add_button('Show switches',G.ResponseType.CANCEL)
            d.add_button('Keep active and quit',G.ResponseType.OK)
            result=d.run()
            d.destroy()
            if result!=G.ResponseType.OK:
                self.nav.set_active_id('custom')
                return True
        return False
    def navigate(self,w):
        self.stack.set_visible_child_name(w.get_active_id())
        self.notice.set_text('')
        if w.get_active_id()=='ring' and not getattr(self,'_scanned',False):
            self._scanned=True
            self.scan()
            self.refresh()
    def scan(self):
        folder=discovery.games().get('1245620')
        self.steam.set_text('Steam   /   Game found' if folder else 'Steam   /   Game not detected')
        if folder:self.steam.set_tooltip_text(str(folder))
    def refresh(self):
        n=sum(bool(v) for v in self.values.values())
        self.status.set_text(f'{n} selected   •   Keep Steam running and close the game first.' if n else 'All off   •   Continue your ermod save with an empty mod folder.')
        self.play.set_label('Launch solo' if n else 'Launch without mods')
    def changed(self,*_):
        self.values={k:int(c.get_active_id() if k in core.RANGES else c.get_active()) for k,c in self.controls.items()}
        self.refresh()
        try:core.save(self.values)
        except OSError as exc:self.status.set_text('Settings could not be saved: '+str(exc))
    def clear(self,*_):
        for k,c in self.controls.items():
            if k in core.RANGES:c.set_active_id('0')
            else:c.set_active(False)
    def start(self,button,launch):
        if self.busy:return
        self.scan()
        if launch:
            permanent=any(self.values.get(k) for k in ('level60','class_flasks','boss','revive'))
            if permanent:
                warn=G.MessageDialog(transient_for=self,modal=True,message_type=G.MessageType.WARNING,text='Some choices cannot be undone.')
                warn.format_secondary_text('Starting stats, flask grants, boss damage and reviving Torrent can change progress. Turning off the mod stops future effects only. Use a spare character.')
                warn.add_button('Cancel',G.ResponseType.CANCEL)
                warn.add_button('Continue',G.ResponseType.OK)
                accept=warn.run()
                warn.destroy()
                if accept!=G.ResponseType.OK:return
            d=G.MessageDialog(transient_for=self,modal=True,message_type=G.MessageType.WARNING,text='Start an offline session?')
            d.format_secondary_text('Use only in single player. Back up your saves first. Mods can cause crashes, lost progress or account penalties. Never take modified saves online.\n\nGracekit uses ermod-engine 0.9.0 and its active profile. A first launch may offer to copy your characters.')
            d.add_button('Cancel',G.ResponseType.CANCEL)
            d.add_button('Launch solo',G.ResponseType.OK)
            answer=d.run()
            d.destroy()
            if answer!=G.ResponseType.OK:return
        self.busy=True
        for c in (self.nav,self.list,self.reset,self.backup,self.test,self.play):c.set_sensitive(False)
        self.status.set_text('Copying vanilla saves…' if launch is None else 'Checking engine and mod files…')
        opts=self.values.copy()
        if launch is False and not any(opts.values()):opts={k:core.RANGES.get(k,(0,1))[1] for k in core.OPTIONS}
        def worker():
            try:
                result=core.backup(discovery.prefixes('1245620')) if launch is None else core.run(opts,launch,lambda s:GLib.idle_add(self.status.set_text,s))
                GLib.idle_add(self.done,result,False)
            except Exception as exc:GLib.idle_add(self.done,str(exc),True)
        threading.Thread(target=worker,daemon=True).start()
    def done(self,msg,error):
        self.busy=False
        for c in (self.nav,self.list,self.reset,self.backup,self.test,self.play):c.set_sensitive(True)
        self.refresh()
        self.status.set_text('Operation failed. See details.' if error else msg.splitlines()[0])
        if error or '\n' in msg:
            dialog=G.Dialog(title='Gracekit  /  Details',transient_for=self,modal=True)
            dialog.add_button('Close',G.ResponseType.CLOSE)
            dialog.set_default_size(560,310)
            area=dialog.get_content_area()
            area.set_border_width(15)
            scroll=add(area,G.ScrolledWindow(),True)
            view=G.TextView(editable=False,wrap_mode=G.WrapMode.WORD_CHAR)
            view.get_buffer().set_text(('Open Steam, run Elden Ring normally once, exit it and retry. Keep the game closed while checking.\n\n' if error else '')+msg)
            scroll.add(view)
            dialog.show_all()
            dialog.run()
            dialog.destroy()

if __name__=='__main__':
    app=G.Application(application_id='io.patrickutil.Desktop')
    def activate(app):
        (app.get_active_window() or Panel(app)).present()
    app.connect('activate',activate)
    app.run([])
