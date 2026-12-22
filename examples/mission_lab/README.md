# Repeated sample return

This teaching extension uses the same Drive–Collect–Return model builder as T2.
It is not a reproduction of an RA-L scenario. Generate fresh inputs with:

```bash
python examples/mission_lab/prepare.py --output generated/mission-lab
rapn --config generated/mission-lab/run.yaml
rapn-pygame generated/mission-lab/scene.yaml
rapn-mc --config generated/mission-lab/mc.yaml
rapn-campaign --config generated/mission-lab/campaign.yaml
```

The first model has a 100-unit battery, a five-sample goal and no charger.
Return restores Ready and increments Delivered. Each travel leg draws its own
uniform duration from 8 to 12 seconds. Collection takes 5 seconds. The route is
symbolic: independently drawn outbound/return times do not describe an exact map.
The GUI uses `mission-view.yaml` with a 0.02 s time step and 50 steps per real
second. One rover moves along the schematic route according to each recorded
task's start time and sampled duration, then waits during collection. The CLI
and Monte Carlo inputs keep their original 0.5 s time step. Space plays/pauses,
S steps, R resets, +/− changes playback speed, Q/Esc closes.
Regenerate into a fresh output directory to update inputs made by older versions.

The campaign compares speed 1/2 and charger rate 2/8, with charging thresholds
30/70. Each scenario repeats each threshold 20 times (160 runs overall).
Travel duration is 10/speed with half-width 2/speed and power 1+speed². Charging
is available only at base. A one-second Recharge is admitted only if its complete
increment fits the capacity, and it repeats while energy is at/below the threshold.
A low threshold may release a rover without enough energy for a full round trip.
This deliberately exposes policy failures, not an optimal recharge controller.
All travel/collection actions in the campaign have completion probability 0.995.

Report delivery counts, mission success, remaining energy and time together.
A short failed run is not fast successful delivery. MC initial energy does not
change capacity (100). These are illustrative model units and parameters.
