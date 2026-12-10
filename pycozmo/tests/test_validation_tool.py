"""Offline checks for the hardware validation tool's motion gates."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest


@pytest.fixture
def validation_tool():
    path = Path(__file__).resolve().parents[2] / "tools" / "pycozmo_validate.py"
    spec = importlib.util.spec_from_file_location("validation_tool", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("default", [True, False])
def test_closed_stdin_refuses_confirmation(validation_tool, monkeypatch, default):
    monkeypatch.setattr("builtins.input", Mock(side_effect=EOFError))
    assert validation_tool.ask("Continue?", default) is False
    report = validation_tool.Report()
    assert validation_tool.wheels_allowed(report, "wheels") is False
    assert report.data["tests"][0]["status"] == "SKIP"


@pytest.mark.parametrize("answer,expected", [("yes", True), ("oui", True), ("no", False)])
def test_explicit_confirmation(validation_tool, monkeypatch, answer, expected):
    monkeypatch.setattr("builtins.input", Mock(return_value=answer))
    assert validation_tool.ask("Continue?", False) is expected


def test_no_motion_skips_every_wheel_test_and_unreviewed_tests(validation_tool, monkeypatch, tmp_path):
    report_path = tmp_path / "report.json"
    wheel_tests = {"body", "arcs", "clip", "brain", "brainreact", "braincubes",
                   "wheels", "cliff", "cliffthreshold", "turn", "edges", "future_test"}
    monkeypatch.setattr(validation_tool, "ALL_TESTS", (*validation_tool.ALL_TESTS, "future_test"))
    tests = {name: Mock() for name in validation_tool.ALL_TESTS}
    for name, test in tests.items():
        monkeypatch.setattr(validation_tool, "test_" + name, test, raising=False)
    args = SimpleNamespace(tests=list(tests), resources=None, vgmstream=None,
                           no_motion=True, report=str(report_path))
    monkeypatch.setattr(validation_tool, "parse_args", lambda: args)
    monkeypatch.setattr(validation_tool.time, "sleep", Mock())
    monkeypatch.setattr(validation_tool.State, "last", Mock(return_value=(0,) * 8))
    connection = MagicMock()
    monkeypatch.setattr(validation_tool.pycozmo, "connect", connection)

    validation_tool.main()

    for name in wheel_tests:
        tests[name].assert_not_called()
    tests["event"].assert_called_once()
    tests["head"].assert_called_once()
    tests["lift"].assert_called_once()
    tests["protocol"].assert_called_once()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    skipped = {test["name"] for test in report["tests"]
               if test["status"] == "SKIP" and test["detail"] == "--no-motion"}
    assert wheel_tests <= skipped
