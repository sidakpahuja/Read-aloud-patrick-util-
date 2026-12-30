import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk as G
from pathlib import Path
import extra,switches

def build(panel,box,add,label):
    def button(parent,title,fn,primary=False):
        b=add(parent,G.Button(label=title))
        if primary:b.set_name('play')
        b.connect('clicked',lambda *_:attempt(fn))
        return b
    def attempt(fn):
        try:
            msg=fn()
            if msg:notice.set_text(str(msg))
        except Exception as e:notice.set_text(str(e))
    def picker(folder=False):
        d=G.FileChooserDialog(title='Select Luanti mods folder' if folder else 'Select game settings file',transient_for=panel,action=G.FileChooserAction.SELECT_FOLDER if folder else G.FileChooserAction.OPEN)
        d.add_buttons('Cancel',G.ResponseType.CANCEL,'Select',G.ResponseType.OK)
        found=d.get_filename() if d.run()==G.ResponseType.OK else None
        d.destroy()
        return Path(found) if found else None
    def card(parent,title,hint):
        area=add(parent,box(True,5))
        area.set_name('row')
        add(area,label(title))
        add(area,label(hint,'hint'))
        return area
    def page(name,title):
        body=box(True,13)
        sc=G.ScrolledWindow()
        sc.set_policy(G.PolicyType.NEVER,G.PolicyType.AUTOMATIC)
        sc.add(body)
        panel.stack.add_named(sc,name)
        add(body,label(title,'hero'))
        return body
    def install():
        d=picker(True)
        if d:return extra.luanti(d)
    f=page('factory','Factorio')
    add(f,label('NATIVE STEAM    /    2.0 + 2.1','tag'))
    card(f,'God mode  ·  One-hit kills','Protect your character and kill enemies hit directly by your character. Turrets and vehicles are excluded.')
    card(f,'Run 2×  ·  Craft 5×  ·  Game speed 2×','Each switch remembers your previous modifier. Game speed is capped at 10×.')
    card(f,'Open Gracekit inside the game','Close Factorio first. Launch here with Steam open. In a solo map, click Gracekit in the top bar. Use Restore all before saving, removing the mod or switching profiles.')
    add(f,label('Use a separate save. This launch uses a dedicated mods folder and excludes your normal community mods. Mods can affect achievements.','hint'))
    button(f,'Launch through Steam',extra.factorio,True)
    l=page('luanti','Luanti')
    add(l,label('SINGLE-PLAYER WORLDS    /    LUA MOD','tag'))
    card(l,'God mode  ·  Run 2×  ·  Jump 2×  ·  Half gravity','Blocks negative health changes handled by Luanti. Physics switches restore the original values for your player.')
    card(l,'1    Choose your mods folder','Usually ~/.minetest/mods. Use Ctrl + H to show hidden folders. Create the mods folder if missing.')
    card(l,'2    Enable patrick_gracekit for your world','Select your solo world, open its mod settings and enable the mod. Compatibility depends on the game and other mods.')
    card(l,'3    Type /gracekit in chat','Toggle each effect in the game or choose Restore all. Effects clear on death or departure.')
    button(l,'Install into mods folder…',install,True)
    c=page('custom','Custom switches')
    add(c,label('FOR OTHER GAMES    /    FILE SETTINGS','tag'))
    add(c,label('Close the game first. Choose an existing numeric or true/false setting in a game config. Changes apply when the game reads that file. Restore before uninstalling.','hint'))
    line=add(c,box())
    current={}
    keys=G.ComboBoxText()
    keys.set_hexpand(True)
    value=G.Entry(placeholder_text='New value',width_chars=11)
    title=G.Entry(placeholder_text='Name this switch, e.g. My game • FOV')
    def pick():
        path=picker()
        if not path:return
        table=switches.entries(switches.read(path))
        if not table:raise ValueError('No unique numeric or boolean key = value settings found.')
        current['path']=path
        keys.remove_all()
        for k,(_,v) in table.items():keys.append(k,k[:36]+'  =  '+v[:14])
        keys.set_active(0)
        notice.set_text(str(path))
    def create():
        if not current:raise ValueError('Choose a settings file first.')
        store.add(current['path'],keys.get_active_id(),value.get_text().strip(),title.get_text().strip())
        refresh()
        value.set_text('')
        title.set_text('')
        return 'Switch added. Turn it on to save the original and apply the change.'
    button(line,'File…',pick)
    add(line,keys,True)
    add(line,value)
    line=add(c,box())
    add(line,title,True)
    button(line,'Add switch',create,True)
    rows=add(c,box(True,8))
    store=switches.Store()
    def toggle(r):
        try:store.toggle(r)
        finally:refresh()
        return 'Applied. Original saved.' if 'old' in r else 'Original setting restored.'
    def remove(r):
        if 'old' in r:raise ValueError('Restore first.')
        store.rows.remove(r)
        store.commit()
        refresh()
    def restore():
        for r in store.rows:
            if 'old' in r:toggle(r)
        return 'No active custom switches.'
    def refresh():
        for child in rows.get_children():child.destroy()
        for r in store.rows:
            line=add(rows,box())
            line.set_name('row')
            left=add(line,box(True),True)
            add(left,label(r['title'][:42]))
            add(left,label(Path(r['path']).name[:26]+'  ·  '+r['key'][:34]+'  →  '+r['value'],'hint')).set_tooltip_text(r['path'])
            if 'old' in r:button(line,'Restore '+r['old'][:14],lambda r=r:toggle(r),True)
            else:
                button(line,'Enable',lambda r=r:toggle(r))
                button(line,'Remove',lambda r=r:remove(r))
        rows.show_all()
    refresh()
    button(c,'Restore all custom switches',restore)
    notice=add(panel.outer,label('','status'))
    panel.notice=notice
    panel.store=store
