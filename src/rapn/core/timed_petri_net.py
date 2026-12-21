import ast
import math  # math - for mathematical functions, e.g., checking for infinity: math.isinf()

# Any -- it is used to indicate that a variable can hold any type of value, e.g., in action_ctx we can have variables of different types (float, int, str, etc.)
# Literal -- is used to specify that a variable can only take on specific string values, e.g., "priority" or "random" for selection_policy in the Petri net simulator
import random  # random - for generating random values in the Petri net simulator - used here to extend Petri net to stochastic Petri nets
import time
from dataclasses import (  # used for defining default methods for classes - e.g. for generating unique IDs for transitions
    dataclass,
    field,
)
from itertools import count  # count - for generating unique IDs for transitions
from pathlib import Path
from typing import (  # List and Dict, Optional - for default None values in the dataclass
    Any,
    Literal,
)

from .actions import (  # compile_expr - for compiling expressions connected with actions on transitions - defined in actions.py
    compile_expr,
    eval_expr,
)
from .external_execution import ExternalExecutionMixin
from .guards import (  # eval_guard - for evaluating guards on transitions - defined in guards.py
    GuardError,
    eval_guard,
)
from .simulation_trace import (
    SimulationTrace,  # SimulationTrace - for logging the execution of the Petri net simulation - defined in simulation_trace.py
)


def _resource_tolerance(*values: float) -> float:
    """Allow floating-point roundoff, not physically meaningful overdrafts.

    Absolute tolerance is 1e-9 model units; the relative term is 1e-12.
    No energy is clipped or created when accepting a near-boundary value.
    """
    return 1e-9 + 1e-12 * max([1.0] + [abs(v) for v in values if math.isfinite(v)])


RESOURCE_ERROR = (
    "_resource_error"  # Special key for marking resource errors in the Petri net marking
)

UNIFORM = "uniform"  # Constant for uniform distribution
NORMAL = "normal"  # Constant for normal distribution

DEBUG = False  # Set to True to enable debug prints, useful for tracing the execution of the Petri net simulator


_TRANSITION_ID_GEN = count(1)  # Global counter for generating unique transition IDs


# Transition class represents a transition (as a structural element of a Timed Petri net)
@dataclass
class Transition:
    """Model definition with named input/output arcs and optional resource rates.

    ``duration`` and ``sigma`` are finite, nonnegative seconds; rates use model
    resource units per second. Invalid timing or distribution raises ValueError.
    Duration sampling uses Python's module-level random generator. See the model
    format for guards, actions and the implementation's admission contract.
    """

    name: str  # Name of the transition

    input_arcs: dict[
        str, float
    ]  # List of input arcs indicating the input place name and the arc weight (place -> transition)
    output_arcs: dict[
        str, float
    ]  # List of output arcs indicating the output place name and the arc weight (transition -> place)

    duration: float = 0.0  # Duration of the transition in seconds

    fire_failure_output_arcs: dict[str, float] = field(
        default_factory=dict
    )  # Output arcs to be added to the marking if the transition fails to start successfully due to the fire_probability check (e.g., {"Failure": 1} means that if the transition fails to start successfully, it will add 1 token to the "Failure" place)

    completion_failure_output_arcs: dict[str, float] = field(
        default_factory=dict
    )  # Output arcs to be added to the marking if the transition fails to complete successfully due to the completion_probability check (e.g., {"Failure": 1} means that if the transition fails to complete successfully, it will add 1 token to the "Failure" place)

    sigma: float = (
        0.0  # Sigma value for the transition, used for timing calculations (default is 0.0)
    )
    distribution: str = UNIFORM  # or NORMAL                                 # Selected distribution for the transition duration, either "uniform" or "normal" (default is "uniform"). This allows for stochastic behavior in the Petri net, where the duration of transitions can vary based on a specified distribution.
    inhibitor_arcs: dict[str, int] = field(
        default_factory=dict
    )  # Inhibitor arcs indicating the place name and the maximum number of tokens allowed (place -> transition); note that we do not have to specify inhibitor arcs for transition (by default, it is an empty dictionary).
    resource_rates: dict[str, float] = field(
        default_factory=dict
    )  # Resources used by the transition per second
    resource_rate_updates: dict[str, str] = field(default_factory=dict)
    resource_limits: dict[str, tuple[float, float]] = field(
        default_factory=dict
    )  # Resource limits for the transition, indicating the maximum amount of resources that can be consumed (e.g., {'energy': 10.0, 'memory': 5.0})
    rollback_on_inhibition: bool = False  # Flag to indicate if the transition should roll back its input arcs on inhibition (default is False) - when a transition is inhibited we return tokens to the input places, so that the transition can be activated again in the future (if True is selected).

    guard: str | None = None  # Guard expression as a string (default is None, meaning no guard)

    priority: int = 1  # priority of the transition (default is 1); higher number means higher priority -- when two transitions are enabled, the one with higher priority will be selected first

    fire_probability: float = 1.0  # probability that the selected transition (to be fired) starts (default is 1.0, meaning it will always fire); it can be used to model unreliable transitions, e.g., a transition that has a 70% chance of firing when selected will have fire_probability = 0.7

    completion_probability: float = (
        1.0  # Probability that an active transition completes successfully.
    )

    action_updates: dict[str, str] | None = (
        None  # Actions to be performed when the transition fires, represented as a dictionary where keys are variable names and values are expressions to be evaluated (default is None, meaning no actions). E.g. {"x": "x + v*cos(theta)*dt", ...}
    )
    action_ctx: dict[str, Any] = field(
        default_factory=dict
    )  # Context for actions, representing additional variables that can be used in action expressions (default is an empty dictionary). E.g., {"v": 10.0, "theta": 0.5, "dt": 1.0, ...}

    t_id: int = field(
        default_factory=lambda: next(_TRANSITION_ID_GEN), init=False, repr=False, compare=False
    )

    allow_multiple_instances: bool | None = (
        None  # Flag to indicate if multiple instances of this transition can be activated simultaneously. If None, it will be determined by the global setting in the simulator (allow_multiple_instances_of_same_transition). If True, multiple instances of this transition can be activated simultaneously, allowing for more complex behavior in the Petri net simulation. Similarly, if one instance of this transition is active, it cannot be activated again until it completes.
    )

    # Kept last to preserve the positional constructor order of all legacy fields.
    completion_failure_probability: float | None = (
        None  # Optional probability that an active transition fails at completion.
        # When supplied, completion_probability is derived as its complement.
    )

    # Optional externally completed execution. duration is its hard upper bound,
    # used for admission/reservation; observed elapsed time is supplied by the host.
    completion_mode: str = "timed"

    # The __post_init__ method is called after the dataclass is initialized. It ensures that the guard is compiled and validated.
    def __post_init__(self):
        """Validate/‘precompile’ the guard once (syntax check + cache warm-up)."""
        self._validate_timing()
        # if self.guard:
        # compile_guard(self.guard)  # raises GuardError on bad syntax

        if self.resource_rate_updates:
            if self.completion_mode != "timed" or self.duration <= 0:
                raise ValueError("Variable resource rates require positive timed execution")
            for res in self.resource_rate_updates:
                if res not in self.resource_rates or not math.isfinite(self.resource_rates[res]):
                    raise ValueError("Variable resource rates require finite reservation bounds")
                if res in (self.action_updates or {}):
                    raise ValueError("Resource places cannot also be written by action_updates")
        if self.completion_mode not in {"timed", "external"}:
            raise ValueError("completion_mode must be timed or external")
        if self.completion_mode == "external":
            if not math.isfinite(self.duration) or self.duration <= 0 or self.sigma != 0:
                raise ValueError(
                    "External execution requires a finite positive duration bound and sigma=0"
                )
            if self.completion_probability != 1 or self.completion_failure_probability is not None:
                raise ValueError("External outcomes cannot also be sampled probabilistically")
            if self.action_updates:
                raise ValueError(
                    "External execution uses resource_rates; put discrete updates in a successor transition"
                )

        if self.guard is not None:
            try:
                ast.parse(self.guard, mode="eval")
            except SyntaxError as e:
                raise GuardError(f"Guard syntax error: {e.msg}") from e

        if not (0.0 <= self.fire_probability <= 1.0):
            raise ValueError("fire_probability must be in [0.0, 1.0]")

        if self.completion_failure_probability is not None:
            if not (0.0 <= self.completion_failure_probability <= 1.0):
                raise ValueError("completion_failure_probability must be in [0.0, 1.0]")
            if self.completion_probability != 1.0:
                raise ValueError(
                    "Specify either completion_probability or completion_failure_probability, "
                    "not both"
                )
            self.completion_probability = 1.0 - self.completion_failure_probability

        if not (0.0 <= self.completion_probability <= 1.0):
            raise ValueError("completion_probability must be in [0.0, 1.0]")

    def _validate_timing(self) -> None:
        for name in ("duration", "sigma"):
            value = getattr(self, name)
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"Transition '{self.name}': {name} must be finite and >= 0")
        if self.distribution not in {UNIFORM, NORMAL}:
            raise ValueError(f"Unsupported distribution: {self.distribution}")

    # Generates a duration of the transition based on the basic duration and the sigma value. It takes into account the selected distribution (uniform or normal).
    def sample_duration(self) -> float:
        # Monte Carlo can replace timing parameters after construction.
        self._validate_timing()
        if self.sigma == 0.0:
            return self.duration
        if self.distribution == UNIFORM:
            return random.uniform(max(0.0, self.duration - self.sigma), self.duration + self.sigma)
        elif self.distribution == NORMAL:
            d = random.gauss(self.duration, self.sigma)
            while d < 0.0:
                d = random.gauss(self.duration, self.sigma)
            return d
        else:
            raise ValueError(f"Unsupported distribution: {self.distribution}")


# ActiveTransition class represents an active transition in the Petri net. It contains information about the transition's state, including its name, start time, duration, remaining time, resource rates, and output arcs. It is an instance of a transition that is currently being executed in the Petri net simulator.
@dataclass
class ActiveTransition:
    """Engine-owned execution record; times and remaining duration are seconds.

    Inspect instances in ``sim.active_transitions``; do not construct or mutate
    them to dispatch work. External completions use the simulator methods.
    """

    id: int  # Unique identifier for the active transition (optional, can be used for tracking purposes)
    name: str  # Name of the active transition
    start_time: float  # Time when the transition started
    duration: float  # Duration of the transition in seconds
    remaining_time: float  # Remaining time for the transition to complete

    output_arcs: dict[
        str, int
    ]  # Output arcs indicating the output place name and the arc weight (transition -> place)

    completion_probability: float = 1.0  # probability that the active transition will successfully complete when it finishes (default is 1.0, meaning it will always complete successfully); it can be used to model unreliable transitions, e.g., a transition that has a 70% chance of completing successfully when it finishes will have completion_probability = 0.7

    completion_failure_output_arcs: dict[str, float] = field(
        default_factory=dict
    )  # Output arcs to be added to the marking if the transition fails to complete successfully due to the fire_probability check (e.g., {"Failure": 1} means that if the transition fails to complete successfully, it will add 1 token to the "Failure" place)

    sigma: float = (
        0.0  # Sigma value for the active transition, used for timing calculations (default is 0.0)
    )
    resource_rates: dict[str, float] = field(
        default_factory=dict
    )  # Resources used by the transition per second
    resource_rate_updates: dict[str, str] = field(default_factory=dict)
    resource_limits: dict[str, tuple[float, float]] = field(
        default_factory=dict
    )  # Resource limits for the transition, indicating the maximum amount of resources that can be consumed (e.g., {'energy': (-10.0, 10), 'memory': (0, 5.0)})

    inhibitor_arcs: dict[str, int] = field(
        default_factory=dict
    )  # Inhibitor arcs indicating the place name and the maximum number of tokens allowed (place -> transition); note that we do not have to specify inhibitor arcs for active transition (by default, it is an empty dictionary).
    rollback_on_inhibition: bool = False  # Flag to indicate if the transition should roll back its input arcs on inhibition (default is False) - when a transition is inhibited we return tokens to the input places, so that the transition can be activated again in the future.

    end_time: float | None = (
        None  # Will be set when transition completes (finishes, or is interrupted due to lack of resources).
    )
    status: str | None = None  # Status of the transition, e.g. running, completed, interrupted

    priority: int = (
        1  # priority of the transition (default is 1); higher number means higher priority
    )

    action_updates: dict[str, str] | None = (
        None  # Actions to be performed when the transition fires, represented as a dictionary where keys are variable names and values are expressions to be evaluated (default is None, meaning no actions). E.g. {"x": "x + v*cos(theta)*dt", ...}
    )
    action_ctx: dict[str, Any] = field(
        default_factory=dict
    )  # Context for actions, representing additional variables that can be used in action expressions (default is an empty dictionary). E.g., {"v": 10.0, "theta": 0.5, "dt": 1.0, ...}

    completion_mode: str = "timed"
    observed_elapsed: float = 0.0


# Timed Petri net simulator class that simulates the behavior of a Petri net with timed transitions and resources.
# It manages the current marking of the Petri net, the transitions, and the active transitions
# while allowing for the simulation of time and resource consumption.
@dataclass
class RAPNSimulator(ExternalExecutionMixin):
    """Mutable model execution with a finite positive ``delta_t`` in seconds.

    ``marking`` maps places to numeric values; ``transitions`` maps names to
    Transition definitions. Construct a new instance to reset execution. The
    engine RNG seed controls selection/outcomes, not duration/action randomness.
    Termination describes execution state, not scientific mission success.
    """

    marking: dict[
        str, int
    ]  # Current marking of the Petri net (place -> number of tokens); This dictionary holds normal places and also resource places -- indicating the available resources in the modeled system (represented using Petri net).
    transitions: dict[
        str, Transition
    ]  # Transitions in the Petri net (transition name -> Transition object)
    time: float = 0.0  # Current simulation time
    delta_t: float = 1.0  # Time step for the simulation
    active_transitions: list[ActiveTransition] = field(
        default_factory=list
    )  # List of currently active transitions. Use field to initialize it as an empty list, and default_factory to ensure it is created fresh for each instance of the simulator. Otherwise, if two instances of the simulator are created, they will share the same list, which is not what we want. We do not have to initialize it when creating the simulator, since it will be empty at the start of the simulation.
    enabled_transitions: list[str] = field(
        default_factory=list
    )  # List of enabled transitions at the current step. It is used to store the names of transitions that can be activated based on the current marking and inhibitor arcs. It is updated in each step of the simulation.
    resource_places: list[str] = field(
        default_factory=lambda: []
    )  # List of resource places in the Petri net. This is a default list of resource places that can be used in the Petri net. It can be extended or modified by the user if needed. It only has a list of resource names (names of places that hold resources) - we will update values of these places in each transition step. The default resource places are "time", "energy", "memory", and "temperature".
    # resource_places: List[str] = field(default_factory=lambda: ["time", "energy", "memory", "temperature"])

    initial_resources: dict[str, float] = field(
        default_factory=dict
    )  # Initial resources at the start of the simulation, which is a dictionary containing the initial values of resource places. Used for logging purposes to compare the initial state of the Petri net with the final state after the simulation.
    final_resources: dict[str, float] = field(
        default_factory=dict
    )  # Final resources at the end of the simulation, which is a dictionary containing the final values of resource places. Used for logging purposes to compare the initial state of the Petri net with the final state after the simulation.

    # step_log: List[Dict] = field(default_factory=list)  # Log of each simulation step: marking, transitions fired, active transitions
    # blocked_transitions_log: List[Dict] = field(default_factory=list) # Log of blocked transitions, which is a list of dictionaries containing information about blocked transitions. It can be used to analyze the behavior of the Petri net and identify potential issues with resource consumption or transition activation.
    # transition_execution_log: List[Dict] = field(default_factory=list) # Log of transition execution, which is a list of dictionaries containing information about the execution of transitions. It can be used to analyze the behavior of the Petri net and identify potential issues with transition execution or resource consumption.
    _trace: SimulationTrace = field(default_factory=SimulationTrace)
    step_index: int = 0

    record_trace: bool = True  # flag indicating if the simulator should record the execution trace of the simulation, including step logs, transition execution logs, and blocked transitions logs.

    # Profiling data
    profiling_enabled: bool = False
    profiling_data: dict[str, float] = field(default_factory=dict)
    profiling_counts: dict[str, int] = field(default_factory=dict)

    record_blocked_transitions: bool = (
        False  # flag indicating if the simulator should record blocked transitions
    )
    record_failed_transitions: bool = (
        True  # flag indicating if the simulator should record failed transitions
    )

    termination_time: float | None = (
        None  # Time when the simulation was terminated, if applicable. It is set to None by default, and will be set when the simulation is terminated.
    )
    terminated: bool = False  # Flag to indicate if the simulation is terminated, default is False
    next_transition_id: int = 0  # Unique identifier for the next transition to be created, starting from 0. It is used to assign unique IDs to active transitions during the simulation.

    total_transitions_fired: int = 0  # Total number of transitions fired during the simulation, starting from 0. It is used to keep track of the total number of transitions executed in the Petri net.

    selection_policy: Literal["priority", "random", "priority_prob"] = (
        "priority"  #  Policy for selecting which transition to activate when multiple transitions are enabled. It can be either "priority" (default) or "random". If "priority" is selected, transitions with higher priority values will be activated first. If "priority_prob" is selected, one of the enabled transitions will be chosen randomly for activation but the probability of selection will still be calculated based on its priority, e.g. if two transitions are enabled, and only 1 can be fired, then lets assume that t1 has priority 1 and the second has priority 9. Then the probability that t1 will be selected is 1/(1+9) = 0.1, and the probability that t2 will be selected is 9/(1+9) = 0.9. If "random" is selected, then one of the enabled transitions will be chosen randomly for activation with equal probability.
    )

    rng_seed: int | None = (
        None  # Random number generator seed for reproducibility, default is None. If a seed is provided, it will be used to initialize the random number generator for consistent results across multiple runs of the simulation. Examples of seeds: 42, 12345, 2024 - they indicate the starting point for the sequence of random numbers generated during the simulation.
    )

    # PN places to be shown in live chart when simulating step by step -- by default is empty:
    live_chart_places: list[str] = field(default_factory=list)

    allow_multiple_instances_of_same_transition: bool = False  # Flag to indicate if multiple instances of the same transition can be activated simultaneously. Default is False, meaning that only one instance of each transition can be active at a time. If set to True, multiple instances of the same transition can be activated simultaneously, allowing for more complex behavior in the Petri net simulation. Similarly, if one transition is active, it cannot be activated again until it completes.

    _started_transitions_this_step: list[tuple[int, str]] = field(
        default_factory=list,
        init=False,
        repr=False,
    )

    # The __post_init__ method is called after the dataclass is initialized. It ensures that the marking is complete by calling ensure_complete_marking.
    def __post_init__(self):
        self._validate_time_step()
        self.ensure_complete_marking()  # It extends PN with additional places and markings
        self.initial_marking = (
            self.marking.copy()
        )  # Store the initial marking of the Petri net for reference
        self.snapshot_marking = self.marking.copy()  # Create a snapshot of the marking to be used for checking inhibitor arcs and future outputs

        # Initialize resource places from the marking, ensuring they are present in the initial resources
        self.initial_resources = {res: self.marking.get(res, 0.0) for res in self.resource_places}
        self._rng = random.Random(
            getattr(self, "rng_seed", None)
        )  # Initialize a random number generator with the provided seed for reproducibility

    #  Used for profiling the execution time of different parts of the simulation.
    def _profile_add(self, name: str, dt: float) -> None:
        if not self.profiling_enabled:
            return

        self.profiling_data[name] = self.profiling_data.get(name, 0.0) + dt
        self.profiling_counts[name] = self.profiling_counts.get(name, 0) + 1

    # Returns remaining times for all instances of activated transitions
    def get_active_remaining_times(self):
        result = {}

        for active in self.active_transitions:
            if active.name not in result:
                result[active.name] = []

            result[active.name].append(round(active.remaining_time, 3))

        for name in result:
            result[name].sort()

        # print(f"Active remaining times: {result}")

        return result

    def transition_allows_multiple_instances(self, transition) -> bool:
        if transition.allow_multiple_instances is not None:
            return transition.allow_multiple_instances
        return self.allow_multiple_instances_of_same_transition

    # STEP METHOD:
    def _validate_time_step(self) -> None:
        if (
            not isinstance(self.delta_t, (int, float))
            or not math.isfinite(self.delta_t)
            or self.delta_t <= 0
        ):
            raise ValueError("delta_t must be finite and > 0")

    def step(self):
        """Mutate the simulator by one tick; return None.

        Callers driving the loop must stop when ``terminated`` is true. Invalid
        ``delta_t`` raises ValueError before this tick changes state. Prefer the
        shared runner when a final trace sample and observer hooks are needed.
        """
        # Validate before changing state, including values injected by a study.
        self._validate_time_step()
        self._step_fast()
        # if self.profiling_enabled:
        #     self._step_profiled()
        # else:
        #     self._step_fast()

    # For profiling purposes:
    def _step_profiled(self):
        self._started_transitions_this_step.clear()

        t0 = time.perf_counter()
        self.reserve_resources()
        self._profile_add("reserve_resources", time.perf_counter() - t0)

        t0 = time.perf_counter()
        self.select_transitions_to_be_activated()
        self._profile_add("select_transitions_to_be_activated", time.perf_counter() - t0)

        if DEBUG:
            print(
                f"[DEBUG] Snapshot marking: {self.snapshot_marking}, current marking: {self.marking}, time: {self.time:.2f}, active transitions: {[t.name for t in self.active_transitions]}"
            )

        t0 = time.perf_counter()
        self.update_active_transitions()
        self._profile_add("update_active_transitions", time.perf_counter() - t0)

        t0 = time.perf_counter()
        self.snapshot_marking = self.marking.copy()
        self._profile_add("snapshot_marking_copy", time.perf_counter() - t0)

        self.step_index += 1
        self.time += self.delta_t

        t0 = time.perf_counter()
        if self.record_trace or len(self.active_transitions) == 0:
            self.check_enabled_for_next_step()
        else:
            self.enabled_transitions = []
        self._profile_add("check_enabled_for_next_step", time.perf_counter() - t0)

        t0 = time.perf_counter()
        self.check_if_simulation_terminated()
        self._profile_add("check_if_simulation_terminated", time.perf_counter() - t0)

        t0 = time.perf_counter()
        self.log_current_step_state()
        self._profile_add("log_current_step_state", time.perf_counter() - t0)

    # step method simulates one time step in the Petri net. It updates the state of the simulator by:
    # 1. Updating active transitions by consuming resources and checking if they can complete.
    # 2. Activating new transitions if they are enabled based on the current marking and inhibitor arcs.
    # 3. Checking if the simulation is terminated (i.e., no active transitions left).
    # 4. Incrementing the global time by delta_t.
    def _step_fast(self):

        self._started_transitions_this_step.clear()

        # 0. Reserve resources for the next step
        self.reserve_resources()

        # 1. Activate new transitions if they are enabled:
        self.select_transitions_to_be_activated()
        if DEBUG:
            print(
                f"[DEBUG] Snapshot marking: {self.snapshot_marking}, current marking: {self.marking}, time: {self.time:.2f}, active transitions: {[t.name for t in self.active_transitions]}"
            )

        # 2. Update active transitions:
        self.update_active_transitions()

        # 3. Take a frozen snapshot of the marking before activating anything -- only for checking inhibited arcs
        self.snapshot_marking = self.marking.copy()

        # 4. Increment the step index for logging purposes
        self.step_index += 1

        # 5. Increment the global time:
        self.time += self.delta_t  # Increase the global time by delta_t

        # 6. Check which transitions will be enabled in the next step

        # #######################################
        # OLD:
        # #######################################
        # self.check_enabled_for_next_step()
        # #######################################
        # NEW - experimental performance optimization:
        # Only check enabled transitions when no transition is active.
        # This avoids duplicate guard checks during long-running transitions.
        # WARNING: enabled_transitions may be stale while active_transitions is non-empty.
        # #######################################
        if self.record_trace or len(self.active_transitions) == 0:
            self.check_enabled_for_next_step()
        else:
            self.enabled_transitions = []
        # #######################################

        # 7. Check if the simulation is terminated:
        self.check_if_simulation_terminated()

        # 8. Log the current step state:
        self.log_current_step_state()

        # DEBUG:
        # if self.step_index % 1000 == 0:
        #     self._trace.print_trace_stats(prefix=f"[step={self.step_index}] ")

    def check_if_simulation_terminated(self):
        ###############################################################

        # 3. Check if the simulation is terminated:

        ###############################################################
        if not self.terminated:
            if len(self.active_transitions) == 0 and len(self.enabled_transitions) == 0:
                self.terminated = (
                    True  # Set the termination flag to True if there are no active transitions left
                )
                self.termination_time = self.time

                # Store the final resources at the end of the simulation
                self.final_resources = {
                    res: self.marking.get(res, 0.0) for res in self.resource_places
                }
                # print(f"Simulation terminated at time {self.time:.2f}s. No active transitions left.")
                if self.record_trace:
                    self._trace.log_simulation_terminated(
                        time=self.time,
                        reason=f"No active: {len(self.active_transitions)} / enabled {len(self.enabled_transitions)} transitions left",
                        marking=self.marking,
                    )
            # elif marking.get("Requirement fulfilled", 0.0) >= 1.0:
            #     self.simulation_terminated = True
            #     self.termination_time = self.time
            #     # Store the final resources at the end of the simulation
            #     self.final_resources = {
            #         res: self.marking.get(res, 0.0) for res in self.resource_places
            #     }
            #     # print(f"Simulation terminated at time {self.time:.2f}s. Requirement fulfilled.")
            #     self.transition_execution_log.append({
            #         "id": self.next_transition_id,  # No specific transition ID for termination
            #         "name": "Simulation Termination",
            #         "start_time": self.time,
            #         "end_time": self.time+self.delta_t,  # End time is the next time step
            #         "status": "terminated",
            #         "reason": f"Requirement fulfilled at time {self.time:.2f}s"
            #     })

    def log_current_step_state(self, *, force: bool = False) -> None:
        """Record the current simulator state when trace sampling requests it.

        ``force`` is used at execution boundaries (for example when a caller
        stops at a step limit) so that the trace always contains the actual
        final state even when ``step_log_interval`` is greater than one.
        """
        if not self.record_trace:
            return

        if not force and not self.terminated and not self._trace.should_log_step(self.step_index):
            return

        # Avoid writing the same step twice when it was already sampled.
        if (
            force
            and self._trace.step_log
            and self._trace.step_log[-1].get("step") == self.step_index
        ):
            return

        fired_ids = [transition_id for transition_id, _ in self._started_transitions_this_step]
        fired_names = [name for _, name in self._started_transitions_this_step]

        self._trace.log_step(
            step_index=self.step_index,
            time=self.time,
            marking=self.marking,
            enabled_transitions=self.enabled_transitions,
            active_transitions=[t.name for t in self.active_transitions],
            fired_transition_ids=fired_ids,
            fired_transition_names=fired_names,
            active_transition_times=self.get_active_remaining_times(),
            force=force or self.terminated,
        )

    def _apply_action_updates(self, active_t, step_dt: float):
        """
        Apply declarative action_updates for one simulation step.
        Uses marking + action_ctx + dt as input environment.
        """
        # Get the transition definition (in case you didn't copy into ActiveTransition)
        t_def = self.transitions[active_t.name]

        # print(f"active_transition name: {active_t.name}")
        # print(f"active_transition: {self.transitions[active_t.name]}")

        updates = getattr(active_t, "action_updates", None) or getattr(
            t_def, "action_updates", None
        )
        if not updates:
            return

        ctx = getattr(active_t, "action_ctx", None) or getattr(t_def, "action_ctx", {}) or {}

        # Build environment: current marking + constants + dt
        env = dict(self.marking)
        env.update(ctx)
        env["dt"] = float(step_dt)

        # Only allow variables that exist in marking or ctx + "dt"
        allowed_vars = set(self.marking.keys()) | set(ctx.keys()) | {"dt"}

        ##########################
        # OLD VERSION
        ##########################
        # # Evaluate each expression and update marking
        # for var, expr in updates.items():
        #     code = compile_expr(expr, allowed_vars)  # check AST + compile safely
        #     val = float(eval_expr(code, env))  # evaluate
        #     self.marking[var] = val  # write new value into marking
        #     env[var] = val  # make it visible for subsequent updates
        ##########################

        #################################
        # NEW VERSION with cache for compiled expressions:
        #################################
        if not hasattr(active_t, "_compiled_action_updates"):
            active_t._compiled_action_updates = {
                var: compile_expr(expr, allowed_vars) for var, expr in updates.items()
            }

        for var, code in active_t._compiled_action_updates.items():
            val = float(eval_expr(code, env))
            self.marking[var] = val
            env[var] = val
        #################################

    def update_active_transitions(self):
        # 2. Update active transitions:
        self._poll_external_controls()
        transitions_to_remove = []  # List to keep track of transitions that need to be removed, since they have either completed or cannot continue due to resource constraints.

        ####################################
        # self.print_state()
        ####################################

        # print(f"Active transitions 11111111111111111111 {len(self.active_transitions)} active transitions {[self.active_transitions[i].name for i in range(len(self.active_transitions))]}")
        try:
            for active_t in (
                self.active_transitions
            ):  # for each active transition (active_t is active transition)
                # print(f"Active transitions 11111111111111111111")
                if active_t.completion_mode == "external":
                    continue
                step_dt = min(self.delta_t, active_t.remaining_time)
                ############################################################################################
                # STOP TRANSITION 1C: There is yet another case, i.e., if the activated transition has an inhibitor arc and the place connected with the inhibitor arc has too many tokens, then the transition cannot be activated, it should be deactivated.
                ############################################################################################
                # Flag to indicate if the transition is blocked by an inhibitor arc
                is_transition_terminated_by_inhibitor = any(
                    self.snapshot_marking.get(place, 0) >= max_val
                    for place, max_val in active_t.inhibitor_arcs.items()
                )  # Check if any inhibitor arc condition is met (i.e. the number of tokens is greater than or equal to the maximum value specified in the inhibitor arc)

                # print all active transitions and their inhibitor arcs with limits:
                if DEBUG:
                    print(
                        f"[DEBUG] is_terminated={is_transition_terminated_by_inhibitor} Active transition: {active_t.name}, inhibitor arcs: {active_t.inhibitor_arcs}, marking: {self.marking}, time: {self.time:.2f}, snapshot marking: {self.snapshot_marking}"
                    )

                if (
                    is_transition_terminated_by_inhibitor
                ):  # If the transition is blocked by an inhibitor arc
                    if DEBUG:
                        print(
                            f"Transition {active_t.name} is blocked due to inhibitor arcs: {active_t.inhibitor_arcs}"
                        )

                    # Restore input tokens if rollback is enabled
                    if active_t.rollback_on_inhibition:
                        original_input_arcs = self.transitions[active_t.name].input_arcs
                        for place, weight in original_input_arcs.items():
                            self.marking[place] = self.marking.get(place, 0) + weight

                    if self.record_trace and self.record_blocked_transitions:
                        self._trace.log_blocked_transition(
                            time=self.time,
                            transition=active_t.name,
                            reason="Blocked by inhibitor arcs",
                            marking=self.marking,
                            details={
                                "id": active_t.id,
                                "inhibitor_arcs": dict(active_t.inhibitor_arcs),
                            },
                        )
                    # time when the transition was interrupted
                    finish_time = self.time
                    active_t.end_time = finish_time
                    active_t.status = (
                        "inhibited"  # Set the status of the transition to "interrupted"
                    )
                    transitions_to_remove.append(active_t)  # Mark the transition for removal
                    if self.record_trace:
                        self._trace.log_transition_finished(
                            transition_id=active_t.id,
                            end_time=finish_time,
                            status=active_t.status,
                            reason="Blocked by inhibitor arcs"
                            + (
                                " -- input tokens restored"
                                if active_t.rollback_on_inhibition
                                else ""
                            ),
                            marking=self.marking,
                        )
                    continue  # Skip the rest of the loop, since the transition cannot continue due to inhibitor arcs

                # Preflight the whole resource vector before committing any update.
                # An interruption must not run action_updates or emit completion outputs.
                proposed_resources = {}
                rejected = None
                actual_rates = dict(active_t.resource_rates)
                if active_t.resource_rate_updates:
                    env = dict(self.marking)
                    env.update(active_t.action_ctx or {})
                    env["dt"] = step_dt
                    if not hasattr(active_t, "_compiled_resource_rates"):
                        active_t._compiled_resource_rates = {
                            res: compile_expr(expr, set(env))
                            for res, expr in active_t.resource_rate_updates.items()
                        }
                    for res, code in active_t._compiled_resource_rates.items():
                        bound = active_t.resource_rates[res]
                        try:
                            actual = float(eval_expr(code, env))
                        except (ArithmeticError, ValueError, TypeError):
                            rejected = res
                            break
                        tol = _resource_tolerance(bound, actual)
                        if (
                            not math.isfinite(actual)
                            or actual * bound < 0
                            or abs(actual) > abs(bound) + tol
                        ):
                            rejected = res
                            break
                        actual_rates[res] = actual
                for resource, rate in actual_rates.items():
                    if rejected is not None:
                        break
                    low, high = active_t.resource_limits.get(
                        resource, (float("-inf"), float("inf"))
                    )
                    current = self.marking.get(resource, 0.0)
                    proposed = current + rate * step_dt
                    tolerance = _resource_tolerance(current, proposed, low, high)
                    if (rate < 0 and proposed < low - tolerance) or (
                        rate > 0 and proposed > high + tolerance
                    ):
                        rejected = resource
                        break
                    proposed_resources[resource] = proposed
                if rejected is not None:
                    self.marking[RESOURCE_ERROR] += active_t.output_arcs.get(RESOURCE_ERROR, 1)
                    active_t.end_time = self.time
                    active_t.status = "interrupted"
                    transitions_to_remove.append(active_t)
                    if self.record_trace:
                        self._trace.log_transition_finished(
                            transition_id=active_t.id,
                            end_time=self.time,
                            status="interrupted",
                            reason=f"Resource bound violated: {rejected}",
                            marking=self.marking,
                        )
                    continue
                self.marking.update(proposed_resources)

                # If we reach here, it means the transition can continue, so we apply action updates (if any)
                step_dt = min(self.delta_t, active_t.remaining_time)
                # check if action is defined for the active transition, if yes apply it:
                if active_t.action_updates:
                    self._apply_action_updates(active_t, step_dt)

                # Now decrease the remaining time of the active transition
                active_t.remaining_time -= step_dt
                # Avoid a spurious extra action/resource update after durations
                # such as 0.5 s are consumed in 0.1 s increments.
                if abs(active_t.remaining_time) <= 1e-12:
                    active_t.remaining_time = 0.0

                ########################################################################################################################
                # STOP TRANSITION 2: Check if transition finished correctly -- time elapsed -- update marking of output places
                # If we did not break from the loop, it means all resources were sufficient
                # active_t.remaining_time -= self.delta_t  # Decrease the remaining time of the active transition

                if active_t.remaining_time <= 0:  # If the transition action has completed
                    finish_time = self.time + step_dt
                    random_value = self._rng.random()
                    probability = getattr(active_t, "completion_probability", 1.0)
                    fire_success = random_value < probability

                    if fire_success:
                        for place, weight in active_t.output_arcs.items():
                            if place != RESOURCE_ERROR:
                                self.marking[place] = self.marking.get(place, 0) + weight

                        active_t.status = "completed"
                        reason = None

                    else:
                        self._apply_completion_failure_outputs(active_t)

                        print(
                            f"[COMPLETION FAILED] "
                            f"time={finish_time:.2f}, "
                            f"transition={active_t.name}, "
                            f"r={random_value:.3f}, "
                            f"completion_prob={probability:.3f}"
                        )

                        active_t.status = "failed"
                        reason = (
                            f"Completion failed probabilistically "
                            f"(r={random_value:.3f}, prob={probability:.3f})"
                        )
                        if self.record_trace and self.record_failed_transitions:
                            self._trace.log_transition_failed(
                                time=finish_time,
                                transition=active_t.name,
                                reason=reason,
                                marking=self.marking,
                                details={
                                    "event_type": "completion_failed",
                                    "transition_id": active_t.id,
                                    "random_value": random_value,
                                    "completion_probability": probability,
                                    "output_arcs": dict(active_t.output_arcs),
                                    "completion_failure_output_arcs": dict(
                                        getattr(active_t, "completion_failure_output_arcs", {})
                                    ),
                                },
                            )

                    finish_time = self.time + step_dt
                    active_t.end_time = finish_time
                    transitions_to_remove.append(active_t)

                    if self.record_trace:
                        self._trace.log_transition_finished(
                            transition_id=active_t.id,
                            end_time=finish_time,
                            status=active_t.status,
                            reason=reason,
                            marking=self.marking,
                            details={
                                "random_value": random_value,
                                "fire_probability": probability,
                                "fire_success": fire_success,
                            },
                        )

            # Remove completed or interrupted transitions:
            for transition in transitions_to_remove:
                # check if the transition is in the active transitions list
                if transition in self.active_transitions:
                    self.active_transitions.remove(transition)
                else:
                    print(
                        f"[WARNING] Transition {transition.name} not found in active transitions list, cannot remove it. List of active transitions: {[t.name for t in self.active_transitions]}"
                    )
        except Exception as e:
            print("[timed_petri_net.py] - Error:", e)
            print(f"Error - check marking: {self.marking}")

    # Check if transition can be activated - based on current marking. If so, add it to the list of active transitions. It will be activated.

    ####################################################################################
    # Check if the guard condition of the transition is satisfied based on the current marking.
    def check_guards(self, transition: Transition, marking: dict[str, int]) -> bool:
        """Check if the guard condition of the transition is satisfied based on the current marking.
        inputs:
            transition: Transition object to check the guard condition for.
            marking: Current marking of the Petri net (place -> number of tokens).
        returns:
            True if the guard condition is satisfied or if there is no guard, False otherwise.
        """

        if self.profiling_enabled:
            key = f"guard_calls.{transition.name}"
            self.profiling_counts[key] = self.profiling_counts.get(key, 0) + 1

        if transition.guard is None:
            return True

        t0 = time.perf_counter() if self.profiling_enabled else None

        env = {**marking, **(transition.action_ctx or {})}
        guard_value = eval_guard(transition.guard, env)

        if self.profiling_enabled and t0 is not None:
            self._profile_add("guard_eval_total", time.perf_counter() - t0)

        return guard_value

    ####################################################################################
    ####################################################################################

    #############################################################################

    def _can_fire_once_now(
        self,
        t: Transition,
        planned_reservations: dict[str, float],
        duration: float,
    ) -> bool:
        """Check whether one instance can start under the current state and reservations."""
        # 1) Inhibitors, including expected outputs from active transitions.
        if any(self.snapshot_marking.get(pl, 0) >= maxv for pl, maxv in t.inhibitor_arcs.items()):
            return False
        if self.is_inhibited_by_future_output(t):
            return False

        # 2) Input tokens.
        for pl, w in t.input_arcs.items():
            if self.marking.get(pl, 0.0) < w:
                return False

        # 3) Resources: check limits after adding this instance.
        for res, rate in t.resource_rates.items():
            need = abs(rate) * duration
            lo, hi = t.resource_limits.get(res, (float("-inf"), float("inf")))
            have = self.marking.get(res, 0.0)
            reserved = planned_reservations.get(res, 0.0)

            # A new reservation must also preserve the directional bounds of
            # executions already running, including starts earlier in this tick.
            # Otherwise a consumer with a lower floor (or a producer with a
            # higher ceiling) can invalidate an existing reservation.
            for active in self.active_transitions:
                if active.remaining_time <= 0.0:
                    continue
                active_rate = active.resource_rates.get(res, 0.0)
                active_lo, active_hi = active.resource_limits.get(
                    res, (float("-inf"), float("inf"))
                )
                if rate < 0.0 and active_rate < 0.0:
                    lo = max(lo, active_lo)
                elif rate > 0.0 and active_rate > 0.0:
                    hi = min(hi, active_hi)

            if rate < 0.0:  # konsumpcja
                # The new reservation must not drive the resource below its lower bound.
                if (have - (reserved + need)) < lo - _resource_tolerance(have, reserved, need, lo):
                    return False
            elif rate > 0.0:  # produkcja
                # Completion must not drive the resource above its upper bound.
                if (have + (reserved + need)) > hi + _resource_tolerance(have, reserved, need, hi):
                    return False
            # rate == 0 has no resource effect.

        return True

    def _apply_fire_failure_output(self, t_or_active: Transition) -> None:
        """Produce failure outputs for a fire failed transition execution."""
        for place, weight in getattr(t_or_active, "fire_failure_output_arcs", {}).items():
            if place != RESOURCE_ERROR:
                self.marking[place] = self.marking.get(place, 0.0) + weight

    def _apply_completion_failure_outputs(
        self,
        active_t: ActiveTransition,
    ) -> None:
        """Produce failure outputs for a completion failed transition execution."""
        t_def = self.transitions[active_t.name]
        for place, weight in getattr(t_def, "completion_failure_output_arcs", {}).items():
            if place != RESOURCE_ERROR:
                self.marking[place] = self.marking.get(place, 0.0) + weight

    def _apply_fire_once(
        self,
        t: Transition,
        planned_reservations: dict[str, float],
        duration: float,
    ):
        """Remove input tokens, reserve resources, and activate one instance of the transition."""

        for res, rate in t.resource_rates.items():
            need = abs(rate) * duration
            planned_reservations[res] = planned_reservations.get(res, 0.0) + need
            self._reserved_resources[res] += need

        for pl, w in t.input_arcs.items():
            self.marking[pl] = self.marking.get(pl, 0.0) - w

        # duration = t.sample_duration()
        active_id = self.next_transition_id

        active_transition = ActiveTransition(
            id=active_id,
            name=t.name,
            start_time=self.time,
            duration=duration,
            remaining_time=duration,
            output_arcs=t.output_arcs,
            sigma=t.sigma,
            resource_rates=t.resource_rates,
            resource_rate_updates=t.resource_rate_updates.copy(),
            resource_limits=t.resource_limits,
            inhibitor_arcs=t.inhibitor_arcs,
            rollback_on_inhibition=t.rollback_on_inhibition,
            status="running",
            priority=getattr(t, "priority", 1),
            action_updates=(t.action_updates.copy() if t.action_updates else None),
            action_ctx=t.action_ctx.copy(),
            completion_mode=t.completion_mode,
            completion_probability=getattr(t, "completion_probability", 1.0),
            completion_failure_output_arcs=getattr(t, "completion_failure_output_arcs", {}).copy(),
        )

        self.active_transitions.append(active_transition)

        self._started_transitions_this_step.append((active_id, t.name))

        if self.record_trace:
            self._trace.log_transition_started(
                transition_id=active_id,
                name=t.name,
                start_time=self.time,
                duration=duration,
                marking=self.marking,
                details={
                    "event_type": "action"
                    if getattr(t, "action", None) is not None
                    else "transition",
                    "action_name": str(getattr(t, "action", None))
                    if getattr(t, "action", None) is not None
                    else None,
                    "priority": getattr(t, "priority", 1),
                    "input_arcs": dict(t.input_arcs),
                    "output_arcs": dict(t.output_arcs),
                    "resource_rates": dict(t.resource_rates),
                },
            )

        self.total_transitions_fired += 1
        self.next_transition_id += 1

    ############################################################################
    def _contention_keys(self, t: "Transition") -> set[str]:
        """
        Keys indicating contention: input places and bounded resources.
        """
        keys = set()
        for pl in t.input_arcs.keys():
            keys.add(f"P:{pl}")
        for res, rate in t.resource_rates.items():
            if rate == 0:
                continue
            lo, hi = t.resource_limits.get(res, (float("-inf"), float("inf")))
            if (rate < 0 and math.isfinite(lo)) or (rate > 0 and math.isfinite(hi)):
                keys.add(f"R:{res}")
        return keys

    def _conflict_groups_by_id(
        self, feasible_ids: list[int | str], id2t: dict[int | str, Transition]
    ) -> list[list[int | str]]:
        """Connected components by shared contention keys (IDs in, IDs out)."""
        id2keys = {tid: self._contention_keys(id2t[tid]) for tid in feasible_ids}
        key2ids: dict[str, list[int | str]] = {}
        for tid, keys in id2keys.items():
            for k in keys:
                key2ids.setdefault(k, []).append(tid)

        groups, seen = [], set()
        for seed in feasible_ids:
            if seed in seen:
                continue
            comp, stack = [], [seed]
            seen.add(seed)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for k in id2keys[cur]:
                    for nb in key2ids.get(k, ()):
                        if nb not in seen:
                            seen.add(nb)
                            stack.append(nb)
            groups.append(comp)
        return groups

    def _pick_by_priority_prob(self, group_ids, id2t):
        """
        Pick exactly one id from group_ids with probability proportional to Transition.priority.
        Falls back to uniform if all effective weights are zero or non-finite.
        """
        # 1) Build cleaned weights (clamp negatives, drop non-finite)
        weights = []
        total = 0.0
        for tid in group_ids:
            w = float(getattr(id2t[tid], "priority", 1))
            if not math.isfinite(w) or w <= 0.0:
                w = 0.0
            weights.append(w)
            total += w

        # 2) Fallback to uniform if all weights are zero
        if total <= 0.0:
            return self._rng.choice(group_ids)

        # 3) Draw from cumulative distribution using a single uniform
        r = self._rng.random() * total
        acc = 0.0
        for tid, w in zip(group_ids, weights, strict=False):
            acc += w
            if r < acc:
                return tid

        # 4) Numerical safety (in case r == total due to FP): return last
        return group_ids[-1]

    def select_transitions_to_be_activated(self):
        """Select and activate new transitions according to the policy self.selection_policy."""
        candidates = []  # (Transition, max_possible_count)

        ##################
        # NEW:
        active_names = {at.name for at in self.active_transitions}
        ##################

        # Step A: determine an upper bound on activations for each transition.
        for t in self.transitions.values():
            # continue if transition is already active and allow_multiple_instances_of_same_transition is set to False, i.e., it means that we cannot run multiple instances of the same transition simultaneously:

            ##################
            # PREVIOUS:
            ##################
            # if (not self.transition_allows_multiple_instances(t)) and any(
            #     at.name == t.name for at in self.active_transitions
            # ):
            #     continue
            ##################
            # NEW:
            ##################
            if (not self.transition_allows_multiple_instances(t)) and t.name in active_names:
                continue
            ##################

            # 1) guard
            if not self.check_guards(t, self.marking):
                if self.record_trace and self.record_blocked_transitions:
                    self._trace.log_blocked_transition(
                        time=self.time,
                        transition=t.name,
                        reason=f"Guard condition not satisfied: {t.guard}",
                        marking=self.marking,
                    )
                continue

            # 2) inhibitor + future outputs (check inhibitor arcs + check if any future output will inhibit this transition)
            if any(
                self.snapshot_marking.get(p, 0) >= maxv for p, maxv in t.inhibitor_arcs.items()
            ) or self.is_inhibited_by_future_output(t):
                if self.record_trace and self.record_blocked_transitions:
                    self._trace.log_blocked_transition(
                        time=self.time,
                        transition=t.name,
                        reason="Blocked by inhibitor arcs",
                        marking=self.marking,
                        details={"inhibitor_arcs": dict(t.inhibitor_arcs)},
                    )
                continue

            # 3) how many times can we fire based on input tokens? (if no input arcs -> no upper bound)
            max_from_inputs = (
                min(int(self.marking.get(pl, 0.0) // w) for pl, w in t.input_arcs.items())
                if t.input_arcs
                else 1
            )

            # 4) upper bound from resources (estimated - without competition)
            max_from_resources = float("inf")
            if t.resource_rates:
                counts = []
                for res, rate in t.resource_rates.items():
                    lo, hi = t.resource_limits.get(res, (float("-inf"), float("inf")))
                    have = float(self.marking.get(res, 0.0))
                    duration = float(max(t.duration, 0.0))
                    required = (
                        abs(rate) * duration
                    )  # how much of the resource we would need for one instance of this transition (if rate is 0, then required is 0, so it does not limit us)

                    # 1) If required is not finite or <= 0 → it does not limit the number of activations, so we can consider it as infinite (no constraint from this resource)
                    if (not math.isfinite(required)) or required <= 0.0:
                        counts.append(float("inf"))
                        continue

                    # 2) Calculate "available capacity" (considering limits). If limit is infinite → no constraint.
                    if rate < 0.0:  # CONSUMPTION: we cannot fall below lo
                        available = (have - lo) if math.isfinite(lo) else float("inf")
                    elif rate > 0.0:  # PRODUCTION: we cannot exceed hi
                        available = (hi - have) if math.isfinite(hi) else float("inf")
                    else:
                        counts.append(float("inf"))
                        continue

                    # 3) If available is not finite → no constraint from this resource
                    if not math.isfinite(available):
                        counts.append(float("inf"))
                        continue

                    # 4) How many times can we fit? (floor / clamp to >= 0)
                    k_for_res = math.floor(
                        (available + _resource_tolerance(have, lo, hi, required)) / required
                    )
                    if k_for_res < 0:
                        k_for_res = 0
                    counts.append(k_for_res)

                max_from_resources = min(counts) if counts else float("inf")

            if math.isinf(max_from_resources):
                kmax = max_from_inputs
            else:
                kmax = max(0, min(max_from_inputs, int(max_from_resources)))

            # check if allow_multiple_instances_of_same_transition is False, if so kmax can be set to 1
            if not self.transition_allows_multiple_instances(t):
                kmax = min(kmax, 1)

            if kmax > 0:
                candidates.append((t, kmax))

        if not candidates:
            return

        # Step C: accumulate temporary reservations after each successful activation.
        planned = self._reserved_resources.copy()

        # Step D: select and activate feasible transition instances.

        # Build id <-> transition map once for the candidates. id2t is a dictionary that maps transition IDs to their corresponding Transition objects, allowing for efficient lookups when checking feasibility and applying actions during the selection process.
        id2t = {t.t_id: t for (t, _kmax) in candidates}

        # Track how many instances of each transition we can still attempt this tick (keyed by t_id)
        remaining = {t.t_id: kmax for (t, kmax) in candidates}

        while True:
            # 1) Recompute which transitions remain feasible given current 'planned'
            sampled_durations = {}
            feasible = []

            for tid, left in remaining.items():
                if left <= 0:
                    continue

                duration = id2t[tid].sample_duration()
                sampled_durations[tid] = duration

                if self._can_fire_once_now(id2t[tid], planned, duration):
                    feasible.append(tid)

            if not feasible:
                break

            # 2) Build conflict groups among the currently feasible transitions
            groups = self._conflict_groups_by_id(feasible, id2t)
            # (optional) fairness across independent groups
            self._rng.shuffle(groups)

            made_progress = False

            # 3) In each conflict group, pick exactly one transition by policy
            for group in groups:
                # Filter again in case feasibility changed within this loop
                group = [
                    tid
                    for tid in group
                    if remaining[tid] > 0
                    and tid in sampled_durations
                    and self._can_fire_once_now(id2t[tid], planned, sampled_durations[tid])
                ]
                if not group:
                    continue

                # ---- HERE: branch by selection policy ----
                if self.selection_policy == "priority":
                    # Pure priority (deterministic), with random tie-breaker
                    chosen_id = max(
                        group,
                        key=lambda tid: (getattr(id2t[tid], "priority", 1), self._rng.random()),
                    )
                elif self.selection_policy in ("priority_prob"):
                    # Probability ∝ priority
                    chosen_id = self._pick_by_priority_prob(group, id2t)  # helper shown below
                elif self.selection_policy == "random":
                    # Uniform random
                    chosen_id = self._rng.choice(group)
                else:
                    # Fallback: deterministic by name (or t_id)
                    chosen_id = sorted(group, key=lambda tid: id2t[tid].name)[0]
                # ---- END policy branch ----

                # 3) check if the chosen transition fires successfully (if it has fire_probability < 1, we may need to apply failure semantics and skip activation)
                t = id2t[chosen_id]
                random_value = self._rng.random()
                probability = getattr(t, "fire_probability", 1.0)
                fire_success = random_value < probability

                if not fire_success:
                    remaining[chosen_id] -= (
                        1  # we still count this attempt against the max possible count for this tick
                    )
                    self._apply_fire_failure_output(t)

                    # print(
                    #     f"[FIRE FAILED] "
                    #     f"time={self.time:.2f}, "
                    #     f"transition={t.name}, "
                    #     f"r={random_value:.3f}, "
                    #     f"fire_prob={probability:.3f}"
                    # )

                    if self.record_trace and self.record_failed_transitions:
                        self._trace.log_transition_failed(
                            time=self.time,
                            transition=t.name,
                            reason=(
                                f"Selected transition failed to start "
                                f"(r={random_value:.3f}, fire_prob={probability:.3f})"
                            ),
                            marking=self.marking,
                            details={
                                "event_type": "firing_failed",
                                "selected": True,
                                "random_value": random_value,
                                "fire_probability": probability,
                                "input_arcs": dict(t.input_arcs),
                                "fire_failure_output_arcs": dict(t.fire_failure_output_arcs),
                            },
                        )
                    continue

                # 4) Reserve tokens/resources and enqueue activation
                t = id2t[chosen_id]
                self._apply_fire_once(
                    t=t, planned_reservations=planned, duration=sampled_durations[chosen_id]
                )
                remaining[chosen_id] -= 1
                made_progress = True

            # If none of the groups could start anything, stop (to avoid infinite loop)
            if not made_progress:
                break

    def reserve_resources(self):
        # to reserve resources for the next step, we will create a dictionary with reserved resources
        self._reserved_resources = {res: 0.0 for res in self.resource_places}

        for active_t in self.active_transitions:
            for res, rate in active_t.resource_rates.items():
                self._reserved_resources[res] += abs(rate) * active_t.remaining_time

    # It checks if a transition will be inhibited by the future output of active transitions and current state of the marking. If so the transition is logically inhibited and cannot be activated.
    def is_inhibited_by_future_output(self, transition: Transition) -> bool:
        for place, max_val in transition.inhibitor_arcs.items():
            current_tokens = self.snapshot_marking.get(place, 0)
            # Count how many tokens will be added by active transitions
            future_tokens = sum(
                active.output_arcs.get(place, 0) for active in self.active_transitions
            )
            # If combined value will reach or exceed max_val → logically inhibited
            if current_tokens + future_tokens >= max_val:
                return True
        return False

    # Check if a transition can fire based on the current marking and inhibitor arcs.
    def check_enabled_for_next_step(self):
        self.enabled_transitions = []

        active_names = {t.name for t in self.active_transitions}

        for name, transition in self.transitions.items():
            # Skip already running transitions when multiple instances are disabled.
            if (not self.transition_allows_multiple_instances(transition)) and name in active_names:
                continue

            # Check guard conditions
            if not self.check_guards(transition, self.marking):
                continue

            # Check inhibitor arcs
            if any(
                self.snapshot_marking.get(place, 0) >= max_val
                for place, max_val in transition.inhibitor_arcs.items()
            ) or self.is_inhibited_by_future_output(transition):
                continue

            # Check input tokens
            if any(
                self.marking.get(place, 0) < weight
                for place, weight in transition.input_arcs.items()
            ):
                continue

            # Check resource availability
            has_enough_resources = True
            for res, rate in transition.resource_rates.items():
                required = abs(rate) * transition.duration
                available = self.marking.get(res, 0.0)
                # limit = transition.resource_limits.get(res, float('inf'))
                lo, hi = transition.resource_limits.get(res, (float("-inf"), float("inf")))

                if rate < 0.0 and available - required < lo - _resource_tolerance(
                    available, required, lo
                ):  # resource is consumed
                    has_enough_resources = False
                    break
                elif rate > 0.0 and available + required > hi + _resource_tolerance(
                    available, required, hi
                ):  # resource is produced
                    has_enough_resources = False
                    break

            if has_enough_resources:
                self.enabled_transitions.append(name)
        # print(f"DEBUG: Enabled transitions at time {self.time:.2f}: {self.enabled_transitions}")
        # exit(0)  # Debugging line to stop execution after checking enabled transitions, 0 means no error occurred

    def print_state(self):
        print(f"Time: {self.time:.2f}")
        print(f"Marking: {self.marking}")
        print(
            f"Active Transitions: {[(t.name, f'{t.remaining_time:.3f}s') for t in self.active_transitions]}"
        )
        print("Resource Places:", self.resource_places)

        if self._trace.blocked_transitions_log:
            print("Blocked transitions log (latest):")
            for entry in self._trace.get_recent_blocked(3):
                print(f"  [{entry['time']:.1f}s] {entry['transition']} - {entry['reason']}")
        print("------------------------------")

    def print_resource_summary(self):
        print("Initial Resources:")
        for res in self.resource_places:
            print(f"  {res}: {self.initial_resources.get(res, 0.0)}")
        print("Final Resources:")
        for res in self.resource_places:
            print(f"  {res}: {self.final_resources.get(res, 0.0)}")

    # If marking is not set for some places, we ensure that all places are present in the marking with a default value of 0.
    def ensure_complete_marking(self):

        all_places = set(self.marking.keys())

        # Ensure the special error place exists in the marking
        if RESOURCE_ERROR not in self.marking:
            self.marking[RESOURCE_ERROR] = 0
            all_places.add(RESOURCE_ERROR)

        for t in self.transitions.values():
            # Ensure each transition has a connection to the error place (if not already present)
            if RESOURCE_ERROR not in t.output_arcs:
                t.output_arcs[RESOURCE_ERROR] = 1  # or 1 if you want to count interruptions

            # Collect all places mentioned in the transition
            all_places.update(t.input_arcs.keys())
            all_places.update(t.output_arcs.keys())
            all_places.update(t.fire_failure_output_arcs.keys())
            all_places.update(t.completion_failure_output_arcs.keys())
            all_places.update(t.inhibitor_arcs.keys())
            all_places.update(t.resource_rates.keys())

        # Initialize missing places in the marking with zero tokens
        for place in all_places:
            if place not in self.marking:
                self.marking[place] = 0

        # Ensure resource_places include all resources used in transitions
        all_resource_places = set(self.resource_places)
        for t in self.transitions.values():
            all_resource_places.update(t.resource_rates.keys())
        self.resource_places = sorted(all_resource_places)

    # Returns a dictionary with the counts of active transitions by their names.
    def get_active_transition_counts(self):
        """
        Returns a dictionary with the counts of active transitions by their names.
        """
        counts = {}
        for t in self.active_transitions:
            counts[t.name] = counts.get(t.name, 0) + 1
        return counts

    def get_active_transition_times(self):
        """
        Returns a dict of transition name -> list of remaining times for each active instance.
        """
        from collections import defaultdict

        result = defaultdict(list)
        for t in self.active_transitions:
            result[t.name].append(t.remaining_time)
        return result

    # Check if simulation should be terminated.
    def is_terminated(self) -> bool:
        return self.terminated
        # no_active = len(self.active_transitions) == 0
        # no_enabled = all(not self.can_fire(t) for t in self.transitions.values())
        # return no_active and no_enabled

    def interrupt_remaining_transitions(self):
        for active_t in self.active_transitions:
            active_t.end_time = self.time
            active_t.status = "interrupted"
            if self.record_trace:
                self._trace.log_transition_finished(
                    transition_id=active_t.id,
                    end_time=self.time,
                    status="interrupted",
                    reason="Simulation time ended",
                    marking=self.marking,
                )
        self.active_transitions.clear()

    def configure_trace(
        self,
        *,
        step_log_interval: int | None = None,
        record_execution_markings: bool | None = None,
        record_blocked_transitions: bool | None = None,
        record_failed_transitions: bool | None = None,
    ) -> None:
        """Change recording options in place; None preserves an existing option.

        ``step_log_interval`` counts iterations, not seconds, and must be >= 1.
        Full replay needs interval 1 and execution markings. Returns None.
        """
        if step_log_interval is not None:
            if step_log_interval < 1:
                raise ValueError("step_log_interval must be >= 1")
            self._trace.step_log_interval = step_log_interval
        if record_execution_markings is not None:
            self._trace.record_execution_markings = record_execution_markings
        if record_blocked_transitions is not None:
            self.record_blocked_transitions = record_blocked_transitions
        if record_failed_transitions is not None:
            self.record_failed_transitions = record_failed_transitions

    def save_trace_data(self, output_dir: str | Path, *, save_json: bool = False) -> None:
        """Write trace CSVs and optional trace.json; existing files may be replaced."""
        self._trace.save_all(output_dir, save_json=save_json)

    # Save the simulation trace to a JSON file.
    def save_trace_json(self, filepath: str | Path) -> None:
        self._trace.save_to_json(filepath)

    def save_trace_csv(self, directory: str | Path) -> None:
        self._trace.save_step_log_csv(Path(directory) / "step_log.csv")
        self._trace.save_transition_execution_log_csv(Path(directory) / "execution_log.csv")

    # Get the simulation trace as a dictionary.
    def get_trace_dict(self) -> dict[str, Any]:
        """Return trace data for inspection; treat nested records as read-only."""
        return self._trace.to_dict()


# Backward-compatible alias kept for older scripts.
PetriNetSimulator = RAPNSimulator


def run_simulation(simulator: RAPNSimulator, max_steps: int = 1000):
    """Run and return the simulator, preserving the legacy ``max_steps`` API.

    Use the shared runner so sampled traces include the final state even when
    execution stops at the step limit rather than model termination.
    """
    from rapn.simulation.runner import run_simulation as run

    run(simulator, steps=max_steps)
    return simulator
