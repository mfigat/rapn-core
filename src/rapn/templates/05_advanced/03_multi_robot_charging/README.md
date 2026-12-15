# Multi-Robot Charging and Transport System (RAPN)

## Overview

This example demonstrates a multi-agent robotic system modeled using Resource-Aware Petri Nets (RAPN).

The system consists of two cooperative robots performing a transport pipeline task with shared resource constraints.

---

## System Description

### Robots

- Robot A
  - Transports blocks from the source to the hangar

- Robot B
  - Transports blocks from the hangar to the construction site

---

## Environment

The environment is modeled using places:

- BoxesAtSource – available blocks
- BoxesAtHangar – intermediate storage
- BoxesAtConstruction – completed delivery

When a block reaches the construction site:
- it is consumed
- a new block appears at the source

This creates a continuous task loop.

---

## Energy and Charging

Each robot has an internal energy level:

- A_energy, B_energy

When energy drops below a threshold:

1. Robot transitions to charging mode
2. Moves to the charging station
3. Attempts to acquire the shared resource:

   ChargerAvailable

---

## Shared Resource: Charger

- Only one charger is available:

  ChargerAvailable = 1

- If both robots need charging:
  - one robot charges
  - the other waits near the charger

This models mutual exclusion / resource contention.

---

## Key Concepts Demonstrated

This example showcases:

- Multi-agent coordination
- Shared resource arbitration
- Resource-aware behavior (energy)
- Task pipeline (A to B to environment)
- Continuous production loop
- Priority-based decision making (charging vs working)

---

## File Structure

main.yaml                # global system integration
subnetworks/
  robot_a.yaml           # Robot A behavior
  robot_b.yaml           # Robot B behavior

---

## How to Run

rapn main.yaml --steps 100

Visualization:

rapn-draw main.yaml --steps 100

---

## Research Relevance

This example can be interpreted as:

- multi-robot logistics system
- warehouse automation scenario
- space robotics (resource-constrained operations)

It is suitable for:

- architectural analysis
- Monte Carlo simulations
- bottleneck identification (charger contention)

---

## Possible Extensions

- multiple chargers
- more robots
- stochastic durations
- communication delays
- task prioritization
