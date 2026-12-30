local mod = {name="torrent-rescue", version="1.0.0", run_at="events",permissions={"player","hooks"}}
local elapsed = 0
function mod.setup(sdk)
  sdk.hooks.on(sdk.hooks.event.on_present,function()
    local p = sdk.player
    if p.in_world() and p.steed_dead() then
      elapsed = elapsed + 1
      if elapsed == 180 then p.revive() end
    else
      elapsed = 0
    end
  end)
end
return mod
