# Multi-Robot Charging and Transport System: Two A Robots and One B Robot

## Overview
This RAPN example models a small multi-robot logistics system with three robots and one shared charging station.

- `A1` and `A2` are robots of type A.
- `B` is a robot of type B.
- `A1` and `A2` transport blocks from the source area to the hangar.
- `B` transports blocks from the hangar to the construction site.

The example demonstrates a pipeline-like logistics process with shared resources, battery-aware behavior, and charger contention.

## Main Idea

The system contains two transport stages:

1. Source -> Hangar, performed by robots `A1` and `A2`.
2. Hangar -> Construction site, performed by robot `B`.

When `B` delivers a block to the construction site:

- the block is counted in `BoxesAtConstruction`,
- a new block appears at the source through `BoxesAtSource`.

This creates a continuous production loop.

## Shared Charger

The system has only one charging station:

```yaml
ChargerAvailable: 1
```

All robots use the same charging resource. If one robot is charging, another robot that arrives at the charger must wait in its `AtCharger` place until `ChargerAvailable` becomes available again.

This models mutual exclusion and resource contention.

## Battery Behavior

Each robot has its own energy variable:

- `A1_energy`
- `A2_energy`
- `B_energy`

Working transitions decrease energy using `action_updates`, for example:

```yaml
A1_energy: "max(0, A1_energy - drain_move * dt)"
```

Charging transitions increase energy:

```yaml
A1_energy: "min(100, A1_energy + charge_rate * dt)"
```

When energy drops below the threshold, the robot switches to charging behavior:

```yaml
guard: "A1_energy < 20"
```

## File Structure

```text
main.yaml
subnetworks/
  robot_a1.yaml
  robot_a2.yaml
  robot_b.yaml
```

## How to Run

```bash
rapn main.yaml --steps 100
```

Draw the model after simulation:

```bash
rapn-draw main.yaml --steps 100
```

## What This Example Demonstrates

- Multi-robot task decomposition
- Two robots of the same type working in parallel
- Shared resource arbitration through a single charger
- Battery-aware robot behavior
- Waiting for a shared resource to become available
- Pipeline logistics: Source -> Hangar -> Construction
- Continuous replenishment of source blocks

## Possible Extensions

- Add more robots of type A or B.
- Add multiple chargers.
- Add stochastic transition durations.
- Add explicit spatial positions and travel distances.
- Add priority policies for deciding which robot charges first.
- Add Monte Carlo experiments to analyze throughput and charger bottlenecks.
