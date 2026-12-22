"""Exercise user-supplied Monte Carlo targets, including malformed paths."""

from types import SimpleNamespace

import pytest

from rapn.mc.injection import inject_parameters, set_path


@pytest.mark.parametrize("path", ["", ".energy", "marking.", "marking..energy", "marking. "])
def test_empty_path_components_fail_before_mutation(path):
    root = {"marking": {"energy": 10}}
    with pytest.raises(ValueError, match="nonempty"):
        set_path(root, path, 1)
    assert root == {"marking": {"energy": 10}}


@pytest.mark.parametrize("path", ["transitions.drive.duration", "transitions.0.duration"])
def test_named_and_indexed_transition_targets(path):
    drive = SimpleNamespace(name="drive", duration=2)
    root = SimpleNamespace(transitions=[drive])
    set_path(root, path, 3)
    assert drive.duration == 3


def test_named_dictionary_in_list_and_new_marking_key():
    root = {"transitions": [{"name": "drive", "duration": 2}], "marking": {}}
    set_path(root, "transitions.drive.duration", 3)
    set_path(root, "marking.energy", 10)
    assert root["transitions"][0]["duration"] == 3
    assert root["marking"] == {"energy": 10}


@pytest.mark.parametrize(
    "path,error",
    [
        ("absent.energy", KeyError),
        ("transitions.missing.duration", KeyError),
        ("transitions.4.duration", IndexError),
        ("transitions.0.typo", KeyError),
    ],
)
def test_missing_targets_do_not_change_model(path, error):
    drive = SimpleNamespace(name="drive", duration=2)
    root = SimpleNamespace(transitions=[drive])
    with pytest.raises(error):
        set_path(root, path, 3)
    assert vars(drive) == {"name": "drive", "duration": 2}


def test_untargeted_metadata_is_not_injected_but_empty_explicit_target_is_invalid():
    root = {"marking": {"energy": 10}}
    inject_parameters(root, {"label": "trial", "energy": 8}, {"energy": "marking.energy"})
    assert root == {"marking": {"energy": 8}}
    with pytest.raises(ValueError):
        inject_parameters(root, {"energy": 7}, {"energy": ""})
    assert root["marking"]["energy"] == 8
