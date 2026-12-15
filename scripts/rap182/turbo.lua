-- Low-end governor scheduling only. Leave X-Plane's throttle, mixture and
-- overboost authority in place. Return to the ACF baseline above taxi power.
lever = find_dataref("sim/cockpit2/engine/actuators/throttle_ratio")
low = find_dataref("sim/aircraft2/engine/low_idle_ratio")
high = find_dataref("sim/aircraft2/engine/high_idle_ratio")
function before_physics()
    local input = math.max(0, lever[0])
    local bump = math.max(0, math.min(input / .35, (.47 - input) / .12))
    low = 1.23 + .48 * bump
    high = low
end
function aircraft_unload()
    low = 1.23
    high = 1.23
end
