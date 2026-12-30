-- Launch-only table overrides. Equip the medallion to apply, remove to stop.
local mod={name="patrick-ward",version="1.0.0",run_at="launch",permissions={"params"}}
function mod.on_launch(sdk)
  for _,id in ipairs({310000,310010,310020,20370000}) do
    local row=sdk.params.row(sdk.params.file.SpEffectParam,id)
    if row then
      row.slashDamageCutRate = 0
      row.blowDamageCutRate = 0
      row.thrustDamageCutRate = 0
      row.neutralDamageCutRate = 0
      row.magicDamageCutRate = 0
      row.fireDamageCutRate = 0
      row.thunderDamageCutRate = 0
      row.darkDamageCutRate = 0
    end
  end
end
return mod
