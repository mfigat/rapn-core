# ROS 2 Integration

RAPN Core is a middleware-independent framework. Integration with **ROS 2,
Nav2, and Gazebo** has already been demonstrated in the research presented in
*Resource-Aware Petri Nets for Robotic Architecture Evaluation*, published in
IEEE Robotics and Automation Letters.

The integration is intended to be distributed as a separate package and
repository named **`rapn-ros2`**, built on top of `rapn-core`. It is **not yet
publicly available**. No release date is announced.

RAPN Core can be installed and used independently, without ROS 2, Nav2, or
Gazebo. Its generic [external-action interfaces](../external-actions.md) remain
available for connecting external executors; the included offline example
does not reproduce a live middleware or simulator experiment.

The paper reports a reduced mission model connected to a ROS 2 control stack
with Nav2 navigation in Gazebo. These demonstrations are distinct from the
standalone Monte Carlo campaigns. The current RA-L companion does not supply
the bridge and simulator assets needed to reproduce them.

- Research paper: [10.1109/LRA.2026.3754631](https://doi.org/10.1109/LRA.2026.3754631).
- Current companion: [rapn-ral-2026](https://github.com/mfigat/rapn-ral-2026).
- Core installation: [independent Python environment](../installation.md).

The first Core and RA-L companion releases do not depend on publication of
`rapn-ros2`. Installation instructions for that future package will be provided
with its own release.
