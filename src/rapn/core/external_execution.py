"""Native bounded executions completed by a correlated external result.

The host supplies monotonic elapsed time since dispatch, including acceptance
and waiting. Simulator ticks never advance these executions a second time.
Resources are reserved at admission for the full duration bound, consumed at
the configured rates, and released on every terminal outcome. This is an
explicit execution extension; legacy timed-transition semantics are unchanged.
"""

import math


class ExternalExecutionMixin:
    def external_execution(self, execution_id):
        """Return the active external execution with this ID, or None if absent."""
        return next(
            (
                t
                for t in self.active_transitions
                if t.id == execution_id and t.completion_mode == "external"
            ),
            None,
        )

    def resource_reservations(self):
        """Refresh and return a copy of remaining resource commitments in model units."""
        self.reserve_resources()
        return dict(self._reserved_resources)

    def _refresh_external_state(self):
        self.reserve_resources()
        self.snapshot_marking = self.marking.copy()
        self.check_enabled_for_next_step()
        self.terminated = False
        self.termination_time = None
        self.check_if_simulation_terminated()

    def _end_external(self, active, status, reason, *, success=False, failure_outputs=True):
        outputs = (
            active.output_arcs
            if success
            else (active.completion_failure_output_arcs if failure_outputs else {})
        )
        for place, weight in outputs.items():
            if place != "_resource_error":
                self.marking[place] = self.marking.get(place, 0) + weight
        active.status = status
        # Do not add host-clock elapsed time to a logical simulator timestamp.
        # The clocks can advance at different rates (or be paused independently).
        active.end_time = self.time
        self.active_transitions.remove(active)
        if self.record_trace:
            self._trace.log_transition_finished(
                transition_id=active.id,
                end_time=active.end_time,
                status=status,
                reason=reason,
                marking=self.marking,
                details={
                    "completion_mode": "external",
                    "trace_clock": "simulator",
                    "duration_bound": active.duration,
                    "observed_elapsed": active.observed_elapsed,
                },
            )
        self._refresh_external_state()

    def _external_inhibited(self, active):
        if not any(
            self.marking.get(p, 0) >= threshold for p, threshold in active.inhibitor_arcs.items()
        ):
            return False
        if active.rollback_on_inhibition:
            for place, weight in self.transitions[active.name].input_arcs.items():
                self.marking[place] = self.marking.get(place, 0) + weight
        self._end_external(
            active,
            "inhibited",
            "Blocked by inhibitor arcs",
            failure_outputs=not active.rollback_on_inhibition,
        )
        return True

    def _poll_external_controls(self):
        for active in list(self.active_transitions):
            if active.completion_mode == "external":
                self._external_inhibited(active)

    def advance_external(self, execution_id, elapsed):
        """Account observed time; False means this execution is already terminal.

        ``elapsed`` is seconds since dispatch on the host's monotonic clock.
        Return True while active; unknown/terminal IDs return False.
        The deadline is exclusive for success: a result at or after the bound
        times out. Repeated equal observations are idempotent; backwards or
        nonfinite observations are errors. Validate all resources before mutation.
        """
        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("External elapsed time must be finite and nonnegative")
        active = self.external_execution(execution_id)
        if active is None:
            return False
        if elapsed < active.observed_elapsed:
            raise ValueError("External elapsed time cannot go backwards")
        if self._external_inhibited(active):
            return False
        bounded = min(elapsed, active.duration)
        dt = bounded - active.observed_elapsed
        changes = {
            p: self.marking.get(p, 0) + rate * dt for p, rate in active.resource_rates.items()
        }
        for place, value in changes.items():
            low, high = active.resource_limits.get(place, (-math.inf, math.inf))
            if not math.isfinite(value) or not low <= value <= high:
                self.marking["_resource_error"] = self.marking.get("_resource_error", 0) + 1
                self._end_external(active, "interrupted", f"Resource limit: {place}")
                return False
        self.marking.update(changes)
        active.observed_elapsed = bounded
        active.remaining_time = max(0.0, active.duration - bounded)
        if elapsed >= active.duration:
            self._end_external(active, "timed_out", "External duration bound exceeded")
            return False
        self._refresh_external_state()
        return True

    def complete_external(self, execution_id, *, succeeded, reason="external result"):
        """Complete once after advance_external has accounted result time.

        Return True when completed, False for unknown, terminal or inhibited IDs.
        ``succeeded`` selects normal versus failure outputs.
        """
        active = self.external_execution(execution_id)
        if active is None:
            return False
        if self._external_inhibited(active):
            return False
        self._end_external(
            active, "completed" if succeeded else "failed", reason, success=succeeded
        )
        return True

    def cancel_external(self, execution_id, *, reason="cancelled", failure_outputs=True):
        """Cancel and release reservations; return False for unknown/terminal IDs.

        Failure outputs are produced unless explicitly disabled. No elapsed time
        is inferred; account host time with advance_external before cancellation.
        """
        active = self.external_execution(execution_id)
        if active is None:
            return False
        self._end_external(active, "cancelled", reason, failure_outputs=failure_outputs)
        return True
