const {St,Gio,Meta,Pango}=imports.gi;
const Main=imports.ui.main, Loop=imports.mainloop;
let card, title, artist, toggle, proxy, tick=0, watches=[], epoch=0;
const {GLib}=imports.gi;
let players=new Map(), subscription=0, sourceLabel, art, bar, lastArt='', querying=false;
function attach(name,id){
    if(id!==epoch || !name.startsWith('org.mpris.MediaPlayer2.') || players.has(name))return;
    const slot={};
    players.set(name,slot);
    Gio.DBusProxy.new_for_bus(Gio.BusType.SESSION,Gio.DBusProxyFlags.DO_NOT_AUTO_START,null,name,
        '/org/mpris/MediaPlayer2','org.mpris.MediaPlayer2.Player',null,(_,res)=>{
        if(id!==epoch || players.get(name)!==slot)return;
        try{
            const obj=Gio.DBusProxy.new_for_bus_finish(res);
            slot.obj=obj;
            slot.signal=obj.connect('g-properties-changed',()=>update());
            update();
        }catch(e){players.delete(name);}
    });
}
function detach(name){
    const slot=players.get(name);
    if(slot && slot.obj && slot.signal)slot.obj.disconnect(slot.signal);
    players.delete(name);
}
function choose(){
    let best=null,rank=-1;
    for(const slot of players.values()){
        const p=slot.obj;
        if(!p || !p.get_name_owner())continue;
        const prop=p.get_cached_property('PlaybackStatus'), m=p.get_cached_property('Metadata');
        if(!prop || !m || !field(m.deep_unpack(),'xesam:title'))continue;
        const score=({Playing:4,Paused:2}[prop.deep_unpack()]||0)+(p===proxy?1:0);
        if(score>=2 && score>rank){best=p;rank=score;}
    }
    return best;
}
function progress(){
    if(!proxy || !card || !card.visible || querying)return;
    const p=proxy,id=epoch;
    const meta=p.get_cached_property('Metadata');
    const length=meta && Number(field(meta.deep_unpack(),'mpris:length'));
    if(!(length>0)){bar.hide();return;}
    querying=true;
    Gio.DBus.session.call(p.get_name(),'/org/mpris/MediaPlayer2','org.freedesktop.DBus.Properties','Get',
        new GLib.Variant('(ss)',['org.mpris.MediaPlayer2.Player','Position']),null,
        Gio.DBusCallFlags.NO_AUTO_START,900,null,(bus,res)=>{
        if(id!==epoch)return;
        querying=false;
        if(p!==proxy || !card)return;
        try{
            const pos=Number(bus.call_finish(res).deep_unpack()[0].deep_unpack());
            if(!Number.isFinite(pos)){bar.hide();return;}
            bar.set_width(Math.round(238*global.ui_scale*Math.max(0,Math.min(1,pos/length))));
            bar.show();
        }catch(e){bar.hide();}
    });
}
function cover(url){
    if(url===lastArt)return;
    lastArt=url;
    art.icon_name='audio-x-generic-symbolic';
    if(!/^file:\/\/\//.test(url) && !/^https:\/\/i\.scdn\.co\/image\/[a-zA-Z0-9]+$/.test(url))return;
    try{art.gicon=new Gio.FileIcon({file:Gio.File.new_for_uri(url)});}catch(e){}
}
function init(){}
function desktop(){
    const ws=global.workspace_manager.get_active_workspace();
    if(Main.layoutManager.primaryMonitor.inFullscreen || (Main.overview && Main.overview.visible) || (Main.expo && Main.expo.visible)) return false;
    return !ws.list_windows().some(w=>{
        const type=w.get_window_type();
        return type!==Meta.WindowType.DESKTOP && type!==Meta.WindowType.DOCK &&
            !w.minimized && w.showing_on_its_workspace();
    });
}
function field(data,key){
    let v=data[key];
    if(v && typeof v.deep_unpack==='function')v=v.deep_unpack();
    return (Array.isArray(v)?v.join(', '):String(v||'')).trim();
}
function update(){
    if(!card)return;
    try {
        proxy=choose();
        if(!proxy || !desktop()){card.hide();return;}
        const state=proxy.get_cached_property('PlaybackStatus');
        const meta=proxy.get_cached_property('Metadata');
        const s=state && state.deep_unpack(), data=meta && meta.deep_unpack();
        if(!data || !field(data,'xesam:title') || !['Playing','Paused'].includes(s)){card.hide();return;}
        const playing=s==='Playing';
        title.set_text(field(data,'xesam:title'));
        const name=proxy.get_name().split('.')[3]||'Music';
        sourceLabel.set_text(name.toUpperCase().slice(0,24));
        artist.set_text(field(data,'xesam:artist')||name);
        cover(field(data,'mpris:artUrl'));
        if(title._track!==title.text){title._track=title.text;bar.hide();}
        toggle.child.icon_name=playing?'media-playback-pause-symbolic':'media-playback-start-symbolic';
        toggle.accessible_name=playing?'Pause':'Play';
        const m=Main.layoutManager.primaryMonitor;
        card.show();
        card.set_position(Math.round(m.x+(m.width-card.get_preferred_width(-1)[1])/2),m.y+Math.round(54*global.ui_scale));
    } catch(e){card.hide();if(!card._reported){global.logError(e);card._reported=true;}}
}
function send(command){
    if(!proxy || !proxy.get_name_owner())return;
    if(command==='Toggle'){
        const s=proxy.get_cached_property('PlaybackStatus');
        if(!s)return;
        command=s.deep_unpack()==='Playing'?'Pause':'Play';
    }
    proxy.call(command,null,Gio.DBusCallFlags.NONE,1800,null,(p,res)=>{
        try{p.call_finish(res);}catch(e){global.logError(e);}
    });
}
function button(name,icon,main){
    const b=new St.Button({reactive:true,track_hover:true,can_focus:false});
    b.accessible_name=name;
    b.set_child(new St.Icon({icon_name:'media-'+icon+'-symbolic',icon_size:main?22:17}));
    function paint(){
        const bg=main?(b.hover?'#beffda':'#78efaf'):(b.hover?'#343f46':'#1d262b');
        b.set_style('background-color:'+bg+'; color:'+(main?'#09271e':'#eef4f7')+'; border-radius:24px; padding:0; width:'+(main?44:34)+'px; height:'+(main?44:34)+'px;');
    }
    paint(); b.connect('notify::hover',paint);
    b.connect('clicked',()=>send(name));
    const bin=new St.Bin({x_align:St.Align.MIDDLE,y_align:St.Align.MIDDLE});
    bin.set_child(b);card.add_actor(bin);return b;
}
function enable(){
    if(card)return;
    const id=++epoch;
    card=new St.BoxLayout({reactive:true,style:'background-color:rgba(13,19,23,0.97); border:1px solid #344447; border-radius:26px; padding:14px 18px; spacing:9px;'});
    card.hide();
    art=new St.Icon({icon_name:'audio-x-generic-symbolic',icon_size:48});
    card.add_actor(art);
    const lines=new St.BoxLayout({vertical:true,style:'spacing:3px; padding:0 14px 0 2px;'});
    card.add_actor(lines);
    function line(style){
        const l=new St.Label({style:'font-family:Sans; width:238px; '+style});
        l.clutter_text.set_ellipsize(Pango.EllipsizeMode.END);
        lines.add_actor(l);return l;
    }
    sourceLabel=line('font-size:10px; font-weight:bold; color:#78efaf;');
    title=line('font-size:17px; font-weight:bold; color:#f6fcfa;');
    artist=line('font-size:13px; color:#afbdc2;');
    bar=new St.Widget({style:'height:3px;background-color:#78efaf;border-radius:2px;'});
    const track=new St.Bin({x_align:St.Align.START,style:'width:238px;height:3px;background-color:#354344;border-radius:2px;'});
    track.set_child(bar);lines.add_actor(track);bar.hide();
    button('Previous','skip-backward',false);
    toggle=button('Toggle','playback-start',true);
    button('Next','skip-forward',false);
    Main.layoutManager.addChrome(card,{affectsStruts:false});
    function watch(obj,sig){try{watches.push([obj,obj.connect(sig,update)]);}catch(e){global.logError(e);}}
    watch(global.display,'notify::focus-window');
    watch(global.display,'window-created');
    watch(global.workspace_manager,'active-workspace-changed');
    watch(global.window_manager,'map');
    watch(global.window_manager,'unminimize');
    const bus=Gio.DBus.session;
    subscription=bus.signal_subscribe('org.freedesktop.DBus','org.freedesktop.DBus','NameOwnerChanged',
        '/org/freedesktop/DBus',null,Gio.DBusSignalFlags.NONE,(_bus,_sender,_path,_iface,_sig,args)=>{
        if(epoch!==id)return;
        const [name,old,owner]=args.deep_unpack();
        if(!name.startsWith('org.mpris.MediaPlayer2.'))return;
        if(old)detach(name);
        if(owner)attach(name,id);
        update();
    });
    bus.call('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','ListNames',null,null,
        Gio.DBusCallFlags.NONE,2000,null,(bus,res)=>{
        if(epoch!==id)return;
        try{for(const name of bus.call_finish(res).deep_unpack()[0])attach(name,id);}catch(e){global.logError(e);}
    });
    tick=Loop.timeout_add(1000,()=>{update();progress();return true;});
}
function disable(){
    epoch++;
    if(subscription)Gio.DBus.session.signal_unsubscribe(subscription);
    subscription=0;
    for(const name of Array.from(players.keys()))detach(name);
    querying=false;lastArt='';sourceLabel=bar=art=null;
    if(tick)Loop.source_remove(tick);
    tick=0;
    for(const [obj,id] of watches)obj.disconnect(id);
    watches=[];proxy=null;
    if(card){Main.layoutManager.removeChrome(card);card.destroy();}
    card=title=artist=toggle=null;
}
