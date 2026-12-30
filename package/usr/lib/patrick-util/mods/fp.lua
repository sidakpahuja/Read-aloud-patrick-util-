-- Launch-only table overrides. Equip the medallion to apply, remove to stop.
local mod={name="patrick-fp",version="1.0.0",run_at="launch",permissions={"params"}}
function mod.on_launch(sdk)
  for _,id in ipairs({310000,310010,310020,20370000}) do
    local row=sdk.params.row(sdk.params.file.SpEffectParam,id)
    if row then
      row.artsConsumptionRate = 0
      row.magicConsumptionRate = 0
      row.miracleConsumptionRate = 0
      row.shamanConsumptionRate = 0
    end
  end
end
return mod
