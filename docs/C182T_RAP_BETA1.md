# RAP Skylane 1.0.0 Beta 1

[Windows x64 installer and setup guide](../windows/rap-skylane-beta1/README.md)

Build the CAP 487 Skylane 182T and Turbo Skylane T182T for X-Plane 12. Tested on Linux x86-64 with X-Plane 12.4.4. This tag covers the aircraft only. For simulation use only.

## Build locally

Close X-Plane. Use Python 3.10 or later with Pillow, DejaVu Sans Bold, Git, g++ with C++17 and the extracted [X-Plane SDK 4.x](https://developer.x-plane.com/sdk/plugin-sdk-downloads/). Set the SDK directory below to the one containing CHeaders/XPLM/XPLMSound.h. The commands assume the standard X-Plane folder, stock Cessna 172 SP G1000 and NACA 2412 airfoil.

Run in Bash from the root of the tagged cap-vsar checkout. Use empty destination paths. The builder checks the cockpit geometry and the pinned kit files. It uses two Linux plugins and an observer texture from the public CT206H kit. No payware aircraft is needed.

```bash
set -eu
sdk="$HOME/SDK"
export XPLANE_ROOT="$HOME/X-Plane 12"
work="$(mktemp -d)"
cap="$XPLANE_ROOT/Aircraft/CAP"
mkdir -p "$cap"
git clone https://github.com/rpcraighead/RAP-XP12-CT206H.git "$work/kit-source"
git -C "$work/kit-source" checkout --detach 54e2e37e5c11b77c42700ca6db91e0874af3b589
kit="$work/kit-source/kit"
python3 scripts/fetch_flightgear_c182.py
python3 scripts/build_c182t_package.py --target-dir "$work/base"
for variant in 182T T182T; do
    extra=()
    if [[ "$variant" == T182T ]]; then extra=(--turbo); fi
    dst="$cap/RAP $variant Beta 1"
    python3 scripts/build_c182t_rap_mission.py "$work/base" "$dst" "$kit" --sdk "$sdk" "${extra[@]}"
    python3 scripts/check_c182t_rap_mission.py "$dst" "${extra[@]}"
done
```

Choose the RAP Beta 1 entry in Flight Configuration. To uninstall, move just the generated Beta 1 folders outside Aircraft with the simulator closed. Keep the generated aircraft local. They include assets from your installation. See the [donor notes](FLIGHTGEAR_C182_GPL_PLAN.md).

## Cockpit checks

* Exercise the blue prop control, throttle, mixture and cowl flaps. Check both doors from outside, including the window and handle travel.
* Use XPPython3 with a running CAP-VSAR exercise for live DF. On the observer panel, scroll the volume knob up and select AUX for DF. COM3 MIC represents the CAP training radio. Voice transmission is outside this build.
* Check Log.txt for `RAP182: interior engine synthesis active`. The new interior engine layer uses three pulses per revolution and adds turbo spool sound on the T182T. The stock cockpit shell, systems and some native audio remain. Plugin startup was verified. Sound balance still needs a listening pass.
* Both aircraft use native X1000 pages. Turbo temperature indications are estimates. The oxygen controls are simulated.

## Simulator results

The turbo's idle schedule now changes below 47% travel. In a rising ground sweep, 0, 10, 20, 30, 35 and 45% lever gave 654, 724, 794, 854, 959 and 1,373 RPM. Native effective throttle still indicated zero through part of that range. The low-end RPM response comes from changing the idle setting.

Automated KCRQ runway 24 arrivals at approximately 2,950 lb produced the following samples immediately before ground contact. Neither rollout logged a return to airborne status.

| Model | Pitch | Vertical speed | Absolute centerline offset |
| --- | ---: | ---: | ---: |
| 182T | 6.0° | −259 ft/min | 0.34 m |
| T182T | 6.6° | −163 ft/min | 0.90 m |

## Low-speed behavior and rudder input

The beta changes the root and tip lift curves, flap lift and stall warning threshold. These tests compare two builds under the same automated control law. Each entry represents one idle deceleration from 5,200 ft at approximately 3,100 lb with a target deceleration of 0.92 kt/s. The measurement point is the first 5° bank after the warning. A negative roll rate means left roll.

| Model | Flaps | Preview 4 KIAS | Beta 1 KIAS | Beta 1 warning KIAS | Preview 4 roll °/s | Beta 1 roll °/s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 182T | Up | 52.5 | 49.9 | 57.5 | −22.7 | −7.4 |
| 182T | Full | 43.1 | 40.7 | 43.3 | −29.1 | −9.9 |
| T182T | Up | 52.4 | 49.6 | 57.5 | −21.1 | −12.6 |
| T182T | Full | 43.6 | 41.0 | 43.2 | −27.3 | −6.7 |

The initial controller commanded 1.1–4.6% left rudder at that point in all four beta runs. It also used aileron to keep the wings level. The table describes how the combined aircraft and controller behaved. It cannot isolate a tendency of the airframe.

The [event samples](C182T_RAP_BETA1.csv) include the original beta runs and repeats with stronger yaw damping and heading feedback. Rudder is the calculated command in percent of full travel, positive right. Baseline commands are reconstructed from logged sideslip and yaw rate. Repeat commands were recorded by the test controller. Neither measures actual surface deflection. Sideslip is X-Plane beta in degrees.

At 5° left bank the revised controller commanded 8.4–12.9% right rudder. Sideslip was still 2.0–2.4° and the bank continued increasing. The correction may have come too late. None of these runs establishes a coordinated break.

The controller also had a transient on the first clean turbo setup before the warning. Only post-warning bank crossings count. The test allowed continued aft input until a 32° bank cutoff, so late roll rates reflect prolonged inputs. IAS, equivalent airspeed and load factor differed substantially during the descending runs. These samples do not establish one-g stall speed, calibrated airspeed accuracy or behavior across the CG range.

For follow-up, record actual rudder and aileron deflections, ball displacement and control timing on matched simulator runs. Compare manual and automatic inputs at the same mass, CG and flap setting before tuning the airfoils further.
