"""Independent numerical cases for resource admission and accounting.

Characterization tests state the current conservative Core contract. Strict
xfails state separately the signed, two-sided manuscript contract: they must
be revisited explicitly when the scientific contract is decided.
"""

import pytest

from rapn.core.timed_petri_net import RAPNSimulator, Transition


def action(name, rate, duration=2, limits=(0, 10), **kwargs):
    return Transition(
        name,
        {name + "_ready": 1},
        {name + "_done": 1},
        duration=duration,
        resource_rates={"energy": rate},
        resource_limits={"energy": limits},
        **kwargs,
    )


def simulation(energy, *actions, **marking):
    return RAPNSimulator(
        marking={"energy": energy, **{a.name + "_ready": 1 for a in actions}, **marking},
        transitions={a.name: a for a in actions},
        delta_t=0.25,
        selection_policy="priority",
        rng_seed=42,
    )


def run(sim, steps=32):
    for _ in range(steps):
        sim.step()
    return sim


def signed_endpoints_feasible(energy, active, rate, duration, limits):
    """Independent transcription of manuscript res_s and res_c, not Core."""
    predicted = energy + sum(q * remaining for q, remaining in active)
    low, high = limits
    return low <= predicted <= high and low <= predicted + rate * duration <= high


@pytest.mark.parametrize("rate,energy,expected", [(-2, 8, 0), (2, 2, 10)])
def test_two_same_direction_actions_reach_exact_limit(rate, energy, expected):
    sim = simulation(energy, action("a", rate), action("b", rate))
    sim.step()
    assert len(sim.active_transitions) == 2  # both reservations granted in one tick
    run(sim)
    assert sim.marking["a_done"] == sim.marking["b_done"] == 1
    assert sim.marking["energy"] == pytest.approx(expected)
    assert sim.marking["_resource_error"] == 0
    assert sim.resource_reservations()["energy"] == 0


@pytest.mark.parametrize("rate,energy", [(-2, 7), (2, 3)])
def test_two_competitors_cannot_overcommit_in_same_tick(rate, energy):
    sim = simulation(energy, action("a", rate), action("b", rate))
    sim.step()
    assert len(sim.active_transitions) == 1
    assert sum(sim.marking[n + "_ready"] for n in ("a", "b")) == 1


@pytest.mark.parametrize(
    "rate,energy,strict_limits",
    [
        (-1, 5, (1, 10)),
        (1, 5, (0, 9)),
    ],
)
def test_existing_directional_bound_survives_more_permissive_competitor(
    rate, energy, strict_limits
):
    protected = action("protected", rate, duration=4, limits=strict_limits, priority=10)
    other = action("other", rate, duration=1)
    sim = simulation(energy, protected, other)
    sim.step()
    assert [a.name for a in sim.active_transitions] == ["protected"]
    run(sim)
    assert sim.marking["protected_done"] == sim.marking["other_done"] == 1
    assert sim.marking["energy"] == pytest.approx(energy + rate * 5)
    assert sim.marking["_resource_error"] == 0


@pytest.mark.parametrize(
    "rate,energy,admitted",
    [
        (-2, 4, True),
        (2, 6, True),
        (-2, 4 - 1e-6, False),
        (2, 6 + 1e-6, False),
    ],
)
def test_exact_boundary_and_small_meaningful_overdraft(rate, energy, admitted):
    sim = simulation(energy, action("a", rate))
    run(sim)
    assert sim.marking["a_done"] == int(admitted)
    assert sim.marking["energy"] == pytest.approx(energy + (rate * 2 if admitted else 0))
    assert sim.marking["_resource_error"] == 0


def test_mixed_sign_current_policy_serializes_safe_equal_flows():
    # Concurrent -2 and +2 for 2 s would keep E=5. Core sums magnitudes,
    # so the second request sees an 8-unit commitment and is refused.
    sim = simulation(5, action("consume", -2, priority=10), action("produce", 2))
    sim.step()
    assert [a.name for a in sim.active_transitions] == ["consume"]
    run(sim)
    assert sim.marking["energy"] == pytest.approx(5)
    assert sim.marking["consume_done"] == sim.marking["produce_done"] == 1


@pytest.mark.xfail(
    strict=True,
    reason="Scientific decision pending: Core absolute vs manuscript signed reservations",
)
def test_manuscript_mixed_sign_feasible_pair_can_start_together():
    assert signed_endpoints_feasible(5, [(-2, 2)], 2, 2, (0, 10))
    sim = simulation(5, action("consume", -2, priority=10), action("produce", 2))
    sim.step()
    assert len(sim.active_transitions) == 2


def test_signed_final_balance_does_not_prove_path_feasibility():
    # Producer already active: +1 for 4 s; candidate: -4 for 1 s.
    # Endpoints tested in the paper are 6 and 2, but E(1)=-1.
    assert signed_endpoints_feasible(2, [(1, 4)], -4, 1, (0, 10))
    levels = [2 + min(t, 4) - 4 * min(t, 1) for t in (0, 1, 4)]
    assert levels == [2, -1, 2]


def test_unequal_durations_release_reservations_as_each_finishes():
    sim = simulation(10, action("short", -1, 1), action("long", -1, 3))
    for _ in range(4):
        sim.step()
    assert sim.marking["short_done"] == 1 and sim.marking["long_done"] == 0
    assert sim.resource_reservations()["energy"] == pytest.approx(2)
    run(sim)
    assert sim.marking["energy"] == pytest.approx(6)
    assert sim.resource_reservations()["energy"] == 0


@pytest.mark.parametrize("terminal", ["complete", "cancel", "failure", "deadline"])
def test_external_early_or_terminal_result_releases_only_unused_commitment(terminal):
    sim = simulation(10, action("a", -2, duration=4, completion_mode="external"))
    sim.step()
    execution = sim.active_transitions[0].id
    assert sim.marking["energy"] == 10  # admission is not a debit
    assert sim.resource_reservations()["energy"] == 8
    assert sim.advance_external(execution, 1)
    assert sim.marking["energy"] == 8
    assert sim.resource_reservations()["energy"] == 6
    if terminal == "cancel":
        assert sim.cancel_external(execution, failure_outputs=False)
    elif terminal == "deadline":
        assert not sim.advance_external(execution, 4)
    else:
        assert sim.complete_external(execution, succeeded=terminal == "complete")
    assert sim.resource_reservations()["energy"] == 0
    assert sim.marking["energy"] == (2 if terminal == "deadline" else 8)
    assert sim.marking["a_done"] == int(terminal == "complete")
    assert not sim.complete_external(execution, succeeded=True)


def test_inhibition_releases_reservation_without_refunding_spent_resource():
    sim = simulation(10, action("a", -2, duration=4, inhibitor_arcs={"stop": 1}), stop=0)
    sim.step()
    assert sim.marking["energy"] == 9.5
    sim.marking["stop"] = 1
    sim.snapshot_marking = sim.marking.copy()
    sim.step()
    assert not sim.active_transitions
    assert sim.marking["energy"] == 9.5
    assert sim.resource_reservations()["energy"] == 0


def test_variable_rate_debits_actual_demand_and_reserves_bound():
    sim = simulation(
        10, action("a", -4, duration=2, resource_rate_updates={"energy": "-demand"}), demand=1
    )
    sim.step()
    assert sim.marking["energy"] == 9.75
    assert sim.resource_reservations()["energy"] == 7
    sim.marking["demand"] = 2
    for _ in range(7):
        sim.step()
    assert sim.marking["energy"] == pytest.approx(6.25)
    assert sim.marking["a_done"] == 1
    assert sim.resource_reservations()["energy"] == 0


@pytest.mark.parametrize("demand", [5, -1])
def test_invalid_variable_rate_counts_error_and_has_no_partial_debit(demand):
    sim = simulation(
        10, action("a", -4, duration=2, resource_rate_updates={"energy": "-demand"}), demand=demand
    )
    sim.step()
    assert sim.marking["energy"] == 10
    assert sim.marking["_resource_error"] == 1
    assert sim.marking["a_done"] == 0
    assert sim.resource_reservations()["energy"] == 0


def test_existing_resource_error_is_accumulated_not_erased():
    sim = simulation(
        10, action("a", -4, duration=2, resource_rate_updates={"energy": "-5"}), _resource_error=2
    )
    sim.step()
    assert sim.marking["_resource_error"] == 3
    assert sim.marking["energy"] == 10


@pytest.mark.parametrize("rate,energy", [(-1, 12), (1, -2)])
@pytest.mark.xfail(
    strict=True, reason="Scientific decision pending: timed admission uses directional bound only"
)
def test_manuscript_both_bounds_apply_at_start(rate, energy):
    assert not signed_endpoints_feasible(energy, [], rate, 1, (0, 10))
    sim = simulation(energy, action("a", rate, duration=1))
    sim.step()
    assert sim.marking["a_ready"] == 1


def test_nonzero_error_marking_does_not_itself_disable_other_actions():
    sim = simulation(5, action("a", -1, duration=1), _resource_error=2)
    run(sim)
    assert sim.marking["_resource_error"] == 2
    assert sim.marking["a_done"] == 1
    assert sim.marking["energy"] == 4


@pytest.mark.parametrize("rate,energy", [(-1, 12), (1, -2)])
def test_external_update_checks_both_limits_after_directional_admission(rate, energy):
    sim = simulation(energy, action("a", rate, duration=1, completion_mode="external"))
    sim.step()
    assert len(sim.active_transitions) == 1
    execution = sim.active_transitions[0].id
    assert not sim.advance_external(execution, 0.25)
    assert sim.marking["energy"] == energy
    assert sim.marking["_resource_error"] == 1
    assert sim.resource_reservations()["energy"] == 0
