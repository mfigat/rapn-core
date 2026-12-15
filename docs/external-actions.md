# External actions

This tutorial runs entirely with the core RAPN installation. It demonstrates
how an external executor supplies action completion, failure and timeout results.
A live ROS 2 bridge is not included in this release and is not required here.

## Run the complete example

From this repository root, with RAPN installed:

```bash
python examples/ros2/offline.py
python examples/ros2/offline.py --outcome failure
python examples/ros2/offline.py --outcome timeout
```

The example represents a navigation action with an initial energy of 20 units
and a consumption rate of one unit per observed second.

| Outcome | Observed time | Arrived | Failed | Energy |
| --- | --- | --- | --- | --- |
| Success | 3 seconds | 1 | 0 | 17 |
| Failure | 3 seconds | 0 | 1 | 17 |
| Timeout | 10 seconds | 0 | 1 | 10 |

Each outcome leaves `active_executions=0` and `reserved_energy=0`.
Energy is a modeled quantity; no robot or simulator is started.
The example is checked by `tests/test_ros2_example.py`.

## Understand the action lifecycle

Read `examples/ros2/net.yaml` alongside `examples/ros2/offline.py`.
With `completion_mode: external`, a transition waits for a correlated external
result or timeout instead of completing through the ordinary timed execution
rule. RAPN manages input/output tokens, modeled resource consumption and
reservations. The driver supplies observed elapsed time and the result.

Running this YAML through the ordinary headless CLI alone does not supply an
external result. Use the driver for this example. Inspect success and failure
arcs and verify that each terminal outcome releases the reservation.

## Middleware boundary

The legacy directory name `examples/ros2/` is retained for compatibility.
Its offline driver exercises the generic external-execution interface.
`bindings.yaml` is an illustrative mapping, not a ROS server or bridge.
The separate integration package is described in [ROS 2 Integration](integrations/ros2.md).
