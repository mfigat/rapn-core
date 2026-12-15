"""Check documented sampling distributions and reproducible parameter draws."""

from __future__ import annotations

import pytest

from rapn.mc.sampling import generate_parameter_sets


def test_random_sampling_is_seeded_and_respects_each_declared_domain():
    parameters = [
        {"name": "speed", "distribution": "uniform", "min": 1, "max": 5},
        {"name": "robots", "distribution": "int_uniform", "min": 1, "max": 4},
        {
            "name": "capacity",
            "distribution": "normal",
            "mean": 50,
            "sigma": 20,
            "min": 40,
            "max": 60,
        },
        {"name": "reliability", "distribution": "choice", "choices": [0.9, 0.99]},
        {"name": "policy", "values": [0, 1]},
        {"name": "deadline", "value": 100},
    ]
    draws = generate_parameter_sets(parameters, mode="random", samples=100, seed=42)
    assert draws == generate_parameter_sets(parameters, mode="random", samples=100, seed=42)
    assert draws != generate_parameter_sets(parameters, mode="random", samples=100, seed=43)
    assert len(draws) == 100
    for draw in draws:
        assert 1 <= draw["speed"] <= 5
        assert isinstance(draw["robots"], int) and 1 <= draw["robots"] <= 4
        assert 40 <= draw["capacity"] <= 60
        assert draw["reliability"] in [0.9, 0.99]
        assert draw["policy"] in [0, 1]
        assert draw["deadline"] == 100
    assert {40, 60} <= {draw["capacity"] for draw in draws}


def test_legacy_mapping_and_list_form_give_the_same_grid():
    mapping = {"speed": [1, 2], "policy": {"values": [0, 1]}}
    sequence = [{"name": "speed", "values": [1, 2]}, {"name": "policy", "values": [0, 1]}]
    assert (
        generate_parameter_sets(mapping)
        == generate_parameter_sets(sequence)
        == [
            {"speed": 1, "policy": 0},
            {"speed": 1, "policy": 1},
            {"speed": 2, "policy": 0},
            {"speed": 2, "policy": 1},
        ]
    )


@pytest.mark.parametrize(
    "parameters,options,message",
    [
        ([{"name": "speed", "value": 1}], {}, "requires 'values'"),
        ([{"name": "speed", "values": [1]}], {"mode": "random"}, "requires 'samples'"),
        (
            [{"name": "speed", "distribution": "unknown"}],
            {"mode": "random", "samples": 1},
            "Unsupported parameter",
        ),
        ([{"name": "speed", "values": [1]}], {"mode": "unknown"}, "Unsupported sampling mode"),
    ],
)
def test_invalid_sampling_configuration_is_rejected(parameters, options, message):
    with pytest.raises(ValueError, match=message):
        generate_parameter_sets(parameters, **options)
