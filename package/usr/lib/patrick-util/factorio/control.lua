-- Gracekit for solo Factorio 2.x. Only the active character is protected.
local gui = require("mod-gui")
local function reset(p,s)
  if s.body and s.body.valid then s.body.destructible=s.destructible end
  if s.run ~= nil then p.character_running_speed_modifier=s.run end
  if s.craft ~= nil then p.character_crafting_speed_modifier=s.craft end
  if s.clock ~= nil then game.speed=s.clock end
  storage.grace[p.index]={}
end
local function change(p,s,k)
  if k=="off" then reset(p,s)
  elseif k=="god" then
    if s.body then
      if s.body.valid then s.body.destructible=s.destructible end
      s.body=nil
    elseif p.character and p.character.valid then
      s.body=p.character
      s.destructible=s.body.destructible
      s.body.destructible=false
    end
  elseif k=="hit" then
    s.hit=not s.hit
  elseif k=="clock" then
    if s.clock~=nil then game.speed=s.clock s.clock=nil
    else s.clock=game.speed game.speed=math.min(10,game.speed*2) end
  else
    local field=k=="run" and "character_running_speed_modifier" or "character_crafting_speed_modifier"
    if s[k]~=nil then p[field]=s[k] s[k]=nil
    else s[k]=p[field] p[field]=(1+s[k])*(k=="run" and 2 or 5)-1 end
  end
end
local items={{"god","God mode"},{"hit","One-hit kills"},{"run","Run x2"},{"craft","Craft x5"},{"clock","Game speed x2"},{"off","Restore all"}}
local function draw(p)
  local top=gui.get_button_flow(p)
  if not top.patrick_open then top.add{type="button",name="patrick_open",caption="Gracekit"} end
  local panel=gui.get_frame_flow(p).patrick_util
  if not panel then return end
  local s=storage.grace[p.index] or {}
  panel.clear()
  for _,item in ipairs(items) do
    local k=item[1]
    local active=(k=="god" and s.body) or s[k]
    panel.add{type="button",name="patrick_"..k,caption=item[2]..(k=="off" and "" or (active and "   [ON]" or "   [off]"))}
  end
end
local function clean(p)
  if not p then return end
  storage.grace=storage.grace or {}
  reset(p,storage.grace[p.index] or {})
  if game.is_multiplayer() then
    local a=gui.get_button_flow(p).patrick_open
    if a then a.destroy() end
    local b=gui.get_frame_flow(p).patrick_util
    if b then b.destroy() end
  else draw(p) end
end
local function init()
  storage.grace=storage.grace or {}
  for _,p in pairs(game.players) do clean(p) end
end
script.on_init(init)
script.on_configuration_changed(init)
script.on_event({defines.events.on_player_joined_game,defines.events.on_pre_player_left_game,
  defines.events.on_player_respawned,defines.events.on_player_controller_changed,
  defines.events.on_pre_player_died},function(e) clean(game.get_player(e.player_index)) end)
script.on_event(defines.events.on_gui_click,function(e)
  if game.is_multiplayer() or not e.element.valid or e.element.get_mod()~=script.mod_name then return end
  local p=game.get_player(e.player_index)
  if not p then return end
  local key=e.element.name:match("^patrick_(.+)$")
  if key=="open" then
    local root=gui.get_frame_flow(p)
    if root.patrick_util then root.patrick_util.destroy() return end
    root.add{type="frame",direction="vertical",caption="Patrick UTIL",name="patrick_util"}
  else
    for _,item in ipairs(items) do
      if key==item[1] then
        if not p.character and key~="off" then p.print("Switch to character view first.") return end
        change(p,storage.grace[p.index],key)
      end
    end
  end
  draw(p)
end)
local function hit(e)
  if game.is_multiplayer() or not (e.cause and e.cause.valid and e.cause.type=="character") then return end
  local p=e.cause.player
  if not p or not (storage.grace[p.index] or {}).hit then return end
  local v=e.entity
  if v.valid and v.force.name=="enemy" and v.health and v.health>0 and e.final_damage_amount>0 and v.destructible then
    v.die(p.force,e.cause)
  end
end
script.on_event(defines.events.on_entity_damaged,hit)
