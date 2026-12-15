# External navigation action (offline)

This example runs with RAPN alone. The driver supplies elapsed time and external
action results while RAPN manages tokens, modeled energy and reservations.
No ROS installation, private repository, simulator or robot is required.

From the RAPN repository root:

```bash
python examples/ros2/offline.py
python examples/ros2/offline.py --outcome failure
python examples/ros2/offline.py --outcome timeout
```

Success after three observed seconds gives `Arrived=1`, `Failed=0`, `Energy=17`.
Failure after three seconds gives `Arrived=0`, `Failed=1`, `Energy=17`.
Timeout at ten seconds gives `Arrived=0`, `Failed=1`, `Energy=10`.
All three outcomes release the reservation and leave no active execution.

`net.yaml` uses `completion_mode: external`; the ordinary headless CLI alone
leaves the action waiting for an external result. Use `offline.py` to provide it.
`bindings.yaml` illustrates a future ROS action mapping. It is not executed by
this driver, and the separate ROS bridge is not part of this public release.
See [External actions](../../docs/external-actions.md) for the execution contract.
