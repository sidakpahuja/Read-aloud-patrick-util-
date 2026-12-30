local api = core or minetest
if not api.is_singleplayer() then return end
local state={}
local fields={{"speed","Speed x2",2},{"jump","Jump x2",2},{"gravity","Gravity x0.5",0.5}}
local function restore(player,key)
  if state[key] ~= nil then
    player:set_physics_override({[key]=state[key]})
    state[key]=nil
  end
end
local function off(p)
  for _,f in ipairs(fields) do restore(p,f[1]) end
  state.god=nil
end
local function show(p)
  local function btn(y,k,title)
    return "button[0.5,"..y..";6,0.82;"..k..";"..title..(state[k] and "   ON" or "   off").."]"
  end
  local form="formspec_version[4]size[7,6.6]label[0.6,0.6;Patrick UTIL  /  Gracekit]"..btn(1,"god","God mode")
  for i,f in ipairs(fields) do form=form..btn(i+1,f[1],f[2]) end
  api.show_formspec(p:get_player_name(),"patrick_gracekit:tools",form.."button[0.5,5.3;6,0.82;reset;Restore all]")
end
api.register_chatcommand("gracekit",{description="Open solo controls",func=function(name)
  local p=api.get_player_by_name(name)
  if p then show(p) end
end})
api.register_on_player_receive_fields(function(p,form,values)
  if form~="patrick_gracekit:tools" then return end
  if values.quit then return true end
  if values.reset then off(p)
  elseif values.god then state.god=not state.god
  else
    for _,f in ipairs(fields) do
      local k=f[1]
      if values[k] then
        if state[k]~=nil then restore(p,k)
        else
          state[k]=p:get_physics_override()[k]
          p:set_physics_override({[k]=state[k]*f[3]})
        end
      end
    end
  end
  show(p)
  return true
end)
api.register_on_player_hpchange(function(_,delta)
  if state.god and delta<0 then return 0 end
  return delta
end,true)
api.register_on_leaveplayer(off)
api.register_on_dieplayer(off)
