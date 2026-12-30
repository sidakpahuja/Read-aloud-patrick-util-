-- Limit nearby bosses during fog-gate fights. Never heal a damaged body.
local mod = {name="boss-cap",version="1.0.0",run_at="events",permissions={"hooks","bosses"}}
local percent = 50
local frame = 0
function mod.setup(sdk)
  local b = sdk.bosses
  sdk.hooks.on(sdk.hooks.event.on_present,function()
    frame = frame + 1
    if frame % 45 ~= 0 or not b.in_fight() then return end
    local p = b.player_pos()
    if not p then return end
    for _, boss in ipairs(b.all) do
      local state = b.state(boss.id)
      if state and state.alive then
        for _, body in ipairs(state.bodies or {}) do
          local q = body.pos
          if q and body.hp_max and body.hp_max > 1 and body.hp and body.hp > 0 then
            local d = (q.x-p.x)^2 + (q.y-p.y)^2 + (q.z-p.z)^2
            local cap = math.max(1, math.floor(body.hp_max * percent / 100))
            if d < 80*80 and body.hp > cap then b.set_hp(boss.id,cap,body.entity) end
          end
        end
      end
    end
  end)
end
return mod
