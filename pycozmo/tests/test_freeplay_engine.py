"""Tests for the pure freeplay engine, driven by the shared parity vectors."""

import json
import os
import subprocess
import sys

import pytest

from pycozmo.freeplay_engine import (
    EventInput,
    FreeplayConfig,
    FreeplayEngine,
    Observation,
    score_activities,
    simple_mood,
)

VECTORS = os.path.join(os.path.dirname(__file__), "freeplay_engine_vectors.json")


def _check(engine, decision, expect):
    if "transitions" in expect:
        assert [[t.event_id, t.state, t.reason] for t in decision.transitions] == \
            expect["transitions"]
    if "event_id" in expect:
        assert (decision.event.id if decision.event else None) == expect["event_id"]
    if "event_kind" in expect:
        assert decision.event is not None and decision.event.kind == expect["event_kind"]
    if "event_situation" in expect:
        assert decision.event is not None
        assert decision.event.situation == expect["event_situation"]
    if "event_family" in expect:
        assert decision.event is not None and decision.event.family == expect["event_family"]
    if "draws_consumed" in expect:
        assert decision.draws_consumed == expect["draws_consumed"]
    if "media_blocks" in expect:
        assert decision.media_blocks == expect["media_blocks"]
    if "mood" in expect:
        assert decision.mood == expect["mood"]
    if "scores" in expect:
        assert [name for name, _ in decision.scores] == \
            [name for name, _ in expect["scores"]]
        for (_, score), (_, expected) in zip(decision.scores, expect["scores"]):
            assert score == pytest.approx(expected, abs=1e-9)
    if "pending" in expect:
        assert [event.id for event in engine.pending] == expect["pending"]
    if "active" in expect:
        assert (engine.active.id if engine.active else None) == expect["active"]
    if "reserved" in expect:
        assert (engine.reserved.id if engine.reserved else None) == expect["reserved"]
    if "boredom" in expect:
        assert engine.boredom == expect["boredom"]


def test_shared_vectors():
    with open(VECTORS, encoding="utf-8") as handle:
        data = json.load(handle)
    assert data["version"] == 1
    for scenario in data["scenarios"]:
        config = FreeplayConfig(**scenario.get("config", {}))
        engine = FreeplayEngine(scenario["start"], config)
        for step in scenario["steps"]:
            op, now = step["op"], step["now"]
            if op == "receive":
                decision = engine.receive(
                    now, EventInput(**step["event"]), step.get("draws", ()))
            elif op == "reserve":
                decision = engine.reserve(
                    now, wheels_available=step.get("wheels_available", True),
                    busy=step.get("busy", False),
                    media_busy=step.get("media_busy", False),
                    not_ready_kinds=step.get("not_ready_kinds", ()))
            elif op == "admit":
                decision = engine.admit(
                    now, step["id"], step.get("ends_at"),
                    media_watchdog=step.get("media_watchdog", True))
            elif op == "advance":
                decision = engine.advance(now, step.get("media_busy", False))
            elif op == "requeue":
                decision = engine.requeue(now, step["id"], step["reason"])
            elif op == "cancel":
                decision = engine.cancel(now, step["reason"])
            elif op == "interacted":
                decision = engine.interacted(now)
            elif op == "change_family":
                decision = engine.change_family(now)
            elif op == "background":
                observation = step.get("observation", {})
                decision = engine.background(now, Observation(
                    face=observation.get("face", False),
                    cube=observation.get("cube", False),
                    media_busy=observation.get("media_busy", False),
                    unavailable_families=tuple(
                        observation.get("unavailable_families", ())),
                    needs_brackets=observation.get("needs_brackets", {}),
                    happy=observation.get("happy", 0.0),
                    confident=observation.get("confident", 0.0)),
                    step.get("draws", ()))
            elif op == "score":
                scores, consumed = score_activities(
                    config, now, step["eligible"], step.get("current_family"),
                    step.get("family_started_at"), step.get("last_stop", {}),
                    step.get("mood", "Default"), step.get("draws", ()))
                from pycozmo.freeplay_engine import Decision
                decision = Decision(scores=scores, draws_consumed=consumed)
            else:  # pragma: no cover - guards the vector file itself
                raise AssertionError(f"unknown op {op!r} in {scenario['name']}")
            _check(engine, decision, step.get("expect", {}))


def test_simple_mood_thresholds_straddle_boundaries():
    assert simple_mood(0.34, 0.0) == "Happy"
    assert simple_mood(0.33, 0.0) == "Default"
    assert simple_mood(-0.34, 0.0) == "Sad"
    assert simple_mood(0.9, -0.30) == "Sad"  # Sad takes precedence
    assert simple_mood(0.0, -0.29) == "Default"


def test_probability_draw_is_required_and_validated():
    engine = FreeplayEngine(0.0)
    with pytest.raises(ValueError):
        engine.receive(0.0, EventInput("hiccup", 20, probability=0.15))
    with pytest.raises(ValueError):
        engine.receive(0.0, EventInput("hiccup", 20, probability=0.15), [1.0])
    assert engine.pending == ()


def test_time_must_be_monotonic_and_ids_must_be_reserved():
    engine = FreeplayEngine(10.0)
    with pytest.raises(ValueError):
        engine.advance(9.0)
    with pytest.raises(ValueError):
        engine.admit(10.0, 99, 11.0)


def test_cooldown_commits_only_at_admission():
    engine = FreeplayEngine(0.0)
    engine.receive(0.0, EventInput("face", 40, cooldown_seconds=45))
    reserved = engine.reserve(0.0)
    assert reserved.event is not None
    assert engine.cooldowns == {}
    engine.requeue(0.1, reserved.event.id, "playback_blocked")
    assert engine.cooldowns == {}
    engine.reserve(1.0)
    engine.admit(1.0, reserved.event.id, 2.0)
    assert engine.cooldowns == {"face:": 46.0}


def test_wheels_refusal_is_terminal_and_journaled():
    engine = FreeplayEngine(0.0)
    engine.receive(0.0, EventInput("explore", 10, wheels=True, family="exploration"))
    decision = engine.reserve(0.0, wheels_available=False)
    assert [(t.event_id, t.state, t.reason) for t in decision.transitions] == \
        [(1, "refused", "wheels_disabled")]
    assert engine.pending == ()
    assert "family:exploration" in engine.cooldowns


def test_open_ended_active_is_still_bounded():
    engine = FreeplayEngine(0.0, FreeplayConfig(max_active_seconds=30))
    engine.receive(0.0, EventInput("feed_request", 25))
    engine.reserve(0.0)
    engine.admit(0.0, 1, None)
    assert engine.advance(29.0, media_busy=True).transitions == ()
    decision = engine.advance(30.0, media_busy=True)
    assert [(t.event_id, t.state, t.reason) for t in decision.transitions] == \
        [(1, "interrupted", "active_timeout")]


def test_missing_background_draws_never_lose_transitions():
    engine = FreeplayEngine(0.0)
    engine.receive(0.0, EventInput("face", 40, ttl_seconds=4))
    with pytest.raises(ValueError):
        engine.background(5.0, Observation(face=True), draws=())
    drained = engine.drain_transitions()
    assert [(t.event_id, t.state, t.reason) for t in drained] == \
        [(1, "expired", "expired")]
    assert engine.drain_transitions() == ()


def test_importing_the_engine_does_not_load_brain():
    code = (
        "import sys; import pycozmo; import pycozmo.freeplay_engine; "
        "assert 'pycozmo.brain' not in sys.modules, 'Brain loaded transitively'; "
        "brain = pycozmo.brain; assert 'pycozmo.brain' in sys.modules")
    subprocess.run([sys.executable, "-c", code], check=True,
                   cwd=os.path.join(os.path.dirname(__file__), "..", ".."))
