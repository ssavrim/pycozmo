"""Tests for the pure freeplay engine, driven by the shared parity vectors."""

import json
import os
import subprocess
import sys

import pytest

from pycozmo.freeplay_engine import (
    ActivityGate,
    ActivitySpec,
    BehaviorCandidate,
    EventInput,
    FreeplayConfig,
    FreeplayEngine,
    Observation,
    ScoreGraph,
    choose_priority_behavior,
    choose_scored_behavior,
    evaluate_behavior_score,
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
        overrides = dict(scenario.get("config", {}))
        for key in ("repetition_graph", "running_penalty_graph",
                    "chooser_bonus_graph"):
            if key in overrides:
                overrides[key] = ScoreGraph(
                    tuple(tuple(point) for point in overrides[key]))
        config = FreeplayConfig(**overrides)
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
                    step.get("mood", "Default"), step.get("draws", ()),
                    step.get("last_stop_clean", {}),
                    step.get("accumulated_bonuses", {}))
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


def _candidate(data):
    data = dict(data)
    for key in ("repetition_graph", "running_graph"):
        if key in data:
            data[key] = ScoreGraph(tuple(tuple(p) for p in data[key]))
    return BehaviorCandidate(**data)


def test_shared_formula_vectors():
    with open(VECTORS, encoding="utf-8") as handle:
        data = json.load(handle)
    for case in data["formula_vectors"]:
        candidates = [_candidate(item) for item in case["candidates"]]
        bonus = ScoreGraph(tuple(tuple(p) for p in case["bonus_graph"]))
        decision = choose_scored_behavior(
            candidates, case["now"], bonus, case["draws"])
        expect = case["expect"]
        assert decision.winner_id == expect["winner_id"], case["name"]
        assert decision.draws_consumed == expect["draws_consumed"], case["name"]
        assert decision.multiple_running == expect["multiple_running"], case["name"]
        assert [i for i, _ in decision.adjusted_scores] == \
            [i for i, _ in expect["adjusted_scores"]], case["name"]
        for (_, score), (_, expected) in zip(
                decision.adjusted_scores, expect["adjusted_scores"]):
            assert score == pytest.approx(expected, abs=1e-9), case["name"]
        for candidate, (ident, expected) in zip(
                candidates, expect["raw_scores"]):
            assert candidate.id == ident
            assert evaluate_behavior_score(candidate, case["now"]) == \
                pytest.approx(expected, abs=1e-9), case["name"]
        assert choose_priority_behavior(candidates, case["now"]) == \
            expect["priority_winner_id"], case["name"]


def test_shared_activity_vectors():
    with open(VECTORS, encoding="utf-8") as handle:
        data = json.load(handle)
    for case in data["activity_vectors"]:
        spec = dict(case["spec"])
        if spec["must_finish_after_seconds"] is None:
            spec["must_finish_after_seconds"] = float("inf")
        gate = ActivityGate(case["create_now"], ActivitySpec(**spec),
                            case["create_draws"])
        assert gate.cooldown_until == case["expect_create"]["cooldown_until"]
        assert gate.draws_consumed == case["expect_create"]["draws_consumed"]
        for step in case["steps"]:
            expect = step["expect"]
            if step["op"] == "wants_to_start":
                wants, consumed = gate.wants_to_start(
                    step["now"], step["mood"], step["draws"])
                assert wants == expect["wants"], case["name"]
                assert consumed == expect["draws_consumed"], case["name"]
                assert gate.cooldown_until == expect["cooldown_until"], case["name"]
            elif step["op"] == "start":
                gate.start(step["now"])
                assert gate.started_at == expect["started_at"]
            elif step["op"] == "finish":
                gate.finish(step["now"])
                assert gate.started_at == expect["started_at"]
            elif step["op"] == "can_finish":
                assert gate.can_finish(step["now"]) == expect["value"]
            elif step["op"] == "must_finish":
                assert gate.must_finish(step["now"]) == expect["value"]
            else:  # pragma: no cover - guards the vector file itself
                raise AssertionError(f"unknown op {step['op']!r}")


def test_graph_and_chooser_validation():
    with pytest.raises(ValueError):
        ScoreGraph(())
    with pytest.raises(ValueError):
        ScoreGraph(((1.0, 0.5), (1.0, 0.6)))
    with pytest.raises(ValueError):
        choose_scored_behavior(
            [BehaviorCandidate(1, constant_score=1.0),
             BehaviorCandidate(1, constant_score=2.0)],
            0.0, ScoreGraph.constant(0.0), [0.0, 0.0])
    with pytest.raises(ValueError):  # missing noise draw
        choose_scored_behavior(
            [BehaviorCandidate(1, constant_score=1.0)],
            0.0, ScoreGraph.constant(0.0), [])
    with pytest.raises(ValueError):  # cooldown draw required at expiry
        ActivityGate(0.0, ActivitySpec(start_in_cooldown=True))
    gate = ActivityGate(0.0, ActivitySpec())
    with pytest.raises(ValueError):
        gate.wants_to_start(0.0, 0.0, [])


def test_accumulated_bonus_resets_when_the_family_ends():
    engine = FreeplayEngine(0.0)
    with pytest.raises(ValueError):
        engine.increase_score_while_acting(0.5)
    engine.background(4.0, Observation(), draws=[0, 0, 0, 0])
    reserved = engine.reserve(4.0)
    assert reserved.event is not None and reserved.event.family is not None
    engine.admit(4.0, reserved.event.id, 5.0)
    engine.increase_score_while_acting(0.3)
    engine.increase_score_while_acting(0.2)
    assert engine.running_bonus == pytest.approx(0.5)
    engine.finish(5.0)
    assert engine.running_bonus == pytest.approx(0.5)  # influences next choice
    engine.background(7.0, Observation(), draws=[0])
    reserved = engine.reserve(7.0)
    assert reserved.event is not None
    engine.admit(7.0, reserved.event.id, 8.0)
    assert engine.running_bonus == 0.0  # new action starts clean
    engine.increase_score_while_acting(0.4)
    engine.change_family(7.0)
    assert engine.running_bonus == 0.0


def test_current_family_without_start_is_running_and_nan_consumes_no_draw():
    from pycozmo.freeplay_engine import ActivityFamily
    config = FreeplayConfig(families=(
        ActivityFamily("idle", 1.0, 3.0, 8.0, ("alone",)),
        ActivityFamily("social", 1.2, 3.0, 9.0, ("alone",)),
        ActivityFamily("broken_score", float("nan"), 3.0, 9.0, ("alone",)),
    ))
    scores, consumed = score_activities(
        config, 10.0, ["idle", "social", "broken_score"], "idle", None,
        {"idle": 9.9}, "Default", [0.0])
    # Running with no start: unit penalty, bonus graph at 0 (0.2), +0.1,
    # no draw; the NaN family is ignored without a draw either.
    assert scores == (("idle", pytest.approx(1.3)), ("social", 1.2))
    assert consumed == 1
