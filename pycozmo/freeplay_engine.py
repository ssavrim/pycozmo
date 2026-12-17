"""
Pure freeplay event scheduler (docs/specs/freeplay-engine.md).

Deterministic decision engine: monotonic time and uniform random draws in
[0, 1) are explicit inputs, state is an explicit object owned by the caller,
and every event removal is returned as a transition for the caller to journal.
No I/O, no clock, no platform RNG, no robot command and no ``Brain`` import.
The caller owns observations, admission through its safety gate, playback and
product policy (which kinds exist, their ranks and feature enablement); this
module owns only the reusable scheduling mechanism. All shipped defaults are
synthetic tuning values, documented as such, and every one is overridable
through :class:`FreeplayConfig`.
"""

import math
from dataclasses import dataclass, field, replace
from typing import Mapping, Sequence

__all__ = [
    "CHOOSER_NOISE_SPAN",
    "CHOOSER_RUNNING_BONUS_CONST",
    "CHOOSER_RUNNING_SCORE_MIN",
    "REPETITION_SUPPRESSION_SECONDS",
    "ActivityFamily",
    "ActivityGate",
    "ActivitySpec",
    "BehaviorCandidate",
    "ChooserDecision",
    "Decision",
    "Event",
    "EventInput",
    "FreeplayConfig",
    "FreeplayEngine",
    "Observation",
    "ScoreGraph",
    "Transition",
    "choose_priority_behavior",
    "choose_scored_behavior",
    "default_families",
    "evaluate_behavior_score",
    "score_activities",
    "simple_mood",
]

# Proven chooser formula constants (clean-room REA, 2026-12-17): the noise
# span, the running bonus constant, the running floor and the repetition
# suppression window are part of the formulas, not tuning values. Every
# graph point and base score below remains an injected parameter; no
# original configuration value is shipped or implied.
CHOOSER_NOISE_SPAN = 0.1
CHOOSER_RUNNING_BONUS_CONST = 0.1
CHOOSER_RUNNING_SCORE_MIN = 0.01
REPETITION_SUPPRESSION_SECONDS = 1.0

# Simple-mood thresholds, shared with pycozmo.emotions.Mood.simple_mood.
SIMPLE_MOOD_HAPPY = 0.33
SIMPLE_MOOD_SAD_HAPPY = -0.33
SIMPLE_MOOD_SAD_CONFIDENT = -0.29

_BRACKETS = ("Full", "Normal", "Warning", "Critical")
_LOW_BRACKETS = ("Warning", "Critical")
_ROUTES = ("alone", "face", "cube", "both")


def simple_mood(happy: float, confident: float) -> str:
    """Classify mood values as "Happy", "Sad" or "Default"; Sad takes precedence."""
    if confident < SIMPLE_MOOD_SAD_CONFIDENT or happy < SIMPLE_MOOD_SAD_HAPPY:
        return "Sad"
    if happy > SIMPLE_MOOD_HAPPY:
        return "Happy"
    return "Default"


@dataclass(frozen=True)
class ScoreGraph:
    """
    Piecewise-linear graph over time, the shape of every bonus and penalty.

    Points are ``(seconds, value)`` pairs with strictly increasing seconds,
    injected by the caller: the original graph points are unknown
    configuration and are never invented here. Evaluation clamps to the end
    values outside the point range and interpolates linearly between points.
    """

    points: tuple[tuple[float, float], ...]

    def __post_init__(self) -> None:
        points = tuple((float(x), float(y)) for x, y in self.points)
        if not points:
            raise ValueError("a score graph needs at least one point")
        for x, y in points:
            if not math.isfinite(x) or not math.isfinite(y):
                raise ValueError("score graph points must be finite")
        if any(points[i][0] >= points[i + 1][0] for i in range(len(points) - 1)):
            raise ValueError("score graph seconds must strictly increase")
        object.__setattr__(self, "points", points)

    @classmethod
    def constant(cls, value: float) -> "ScoreGraph":
        """A graph worth ``value`` at every time."""
        return cls(((0.0, value),))

    def evaluate(self, seconds: float) -> float:
        """Graph value at ``seconds``, clamped to the end points."""
        points = self.points
        if seconds <= points[0][0]:
            return points[0][1]
        if seconds >= points[-1][0]:
            return points[-1][1]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if seconds <= x1:
                return y0 + (y1 - y0) * ((seconds - x0) / (x1 - x0))
        return points[-1][1]  # pragma: no cover - unreachable


@dataclass(frozen=True)
class BehaviorCandidate:
    """
    One behavior as the choosers see it; all values are caller-injected.

    ``mood_score`` is the combined mood-scorer score when the behavior has
    mood scorers, else ``None`` and ``constant_score`` is the base score.
    ``running_score`` defaults to the base score. ``accumulated_bonus`` is
    fed by the caller while acting and reset on every action-state change.
    ``stopped_cleanly`` arms the 1 s repetition-penalty suppression window
    after a stop without an immediate penalty.
    """

    id: int
    name: str = ""
    constant_score: float = 0.0
    mood_score: float | None = None
    running_score: float | None = None
    accumulated_bonus: float = 0.0
    running: bool = False
    base_runnable: bool = True
    condition_runnable: bool = True
    started_at: float | None = None
    last_stopped_at: float | None = None
    stopped_cleanly: bool = False
    repetition_penalty_enabled: bool = True
    running_penalty_enabled: bool = True
    repetition_graph: ScoreGraph = field(
        default_factory=lambda: ScoreGraph.constant(1.0))
    running_graph: ScoreGraph = field(
        default_factory=lambda: ScoreGraph.constant(1.0))
    cooldown_until: float | None = None

    @property
    def base_score(self) -> float:
        """Mood-scorer score when present, else the configured constant."""
        return self.mood_score if self.mood_score is not None else self.constant_score

    def is_runnable(self, now: float) -> bool:
        """Base and own condition hold, and any behavior cooldown elapsed."""
        return (self.base_runnable and self.condition_runnable
                and (self.cooldown_until is None or now >= self.cooldown_until))


def evaluate_behavior_score(candidate: BehaviorCandidate, now: float) -> float:
    """
    Raw behavior score, before the chooser adjustment.

    Running: ``(running score + accumulated bonus)`` times the running
    penalty graph over the running duration when enabled (1.0 if never
    started). Not running: 0 when not runnable, else the base score times
    the repetition penalty graph over the time since the last stop when
    enabled, suppressed during the first second after a clean stop.
    """
    if not math.isfinite(now):
        raise ValueError("now must be finite")
    for value in (candidate.constant_score, candidate.mood_score,
                  candidate.running_score, candidate.accumulated_bonus):
        if value is not None and not math.isfinite(value):
            raise ValueError("candidate scores must be finite")
    if candidate.running:
        base = (candidate.running_score if candidate.running_score is not None
                else candidate.base_score)
        score = base + candidate.accumulated_bonus
        if candidate.running_penalty_enabled and candidate.started_at is not None:
            score *= candidate.running_graph.evaluate(
                max(0.0, now - candidate.started_at))
        return score
    if not candidate.is_runnable(now):
        return 0.0
    score = candidate.base_score
    if candidate.repetition_penalty_enabled \
            and candidate.last_stopped_at is not None:
        age = max(0.0, now - candidate.last_stopped_at)
        if not (candidate.stopped_cleanly
                and age < REPETITION_SUPPRESSION_SECONDS):
            score *= candidate.repetition_graph.evaluate(age)
    return score


@dataclass(frozen=True)
class ChooserDecision:
    """Scored-chooser result: winner, adjusted scores in id order, draws."""

    winner_id: int | None
    adjusted_scores: tuple[tuple[int, float], ...]
    draws_consumed: int
    multiple_running: bool = False


def choose_scored_behavior(
        candidates: Sequence[BehaviorCandidate], now: float,
        bonus_graph: ScoreGraph, draws: Sequence[float]) -> ChooserDecision:
    """
    Scored chooser over candidates ordered by ascending id.

    A raw score ``<= 0`` is ignored and consumes no draw. The running
    candidate scores ``max(raw + bonus_graph(duration) + 0.1, 0.01)`` and
    consumes no draw; every other passing candidate scores
    ``raw + draw * 0.1`` with one uniform draw in ``[0, 1)``, consumed in
    id order. The winner is the strict argmax: the first candidate wins
    ties, and there is no winner when nothing passes. More than one running
    candidate passing the filter is reported, not hidden.
    """
    _check_draws(draws)
    ordered = sorted(candidates, key=lambda candidate: candidate.id)
    if any(ordered[i].id == ordered[i + 1].id for i in range(len(ordered) - 1)):
        raise ValueError("behavior ids must be unique")
    adjusted: list[tuple[int, float]] = []
    consumed = 0
    running_passing = 0
    winner_id: int | None = None
    best: float | None = None
    for candidate in ordered:
        raw = evaluate_behavior_score(candidate, now)
        if raw <= 0:
            continue
        if candidate.running:
            running_passing += 1
            duration = (max(0.0, now - candidate.started_at)
                        if candidate.started_at is not None else 0.0)
            score = max(raw + bonus_graph.evaluate(duration)
                        + CHOOSER_RUNNING_BONUS_CONST,
                        CHOOSER_RUNNING_SCORE_MIN)
        else:
            if consumed >= len(draws):
                raise ValueError("not enough draws for the scored chooser")
            score = raw + draws[consumed] * CHOOSER_NOISE_SPAN
            consumed += 1
        adjusted.append((candidate.id, score))
        if best is None or score > best:
            best = score
            winner_id = candidate.id
    return ChooserDecision(winner_id, tuple(adjusted), consumed,
                           running_passing > 1)


def choose_priority_behavior(
        candidates: Sequence[BehaviorCandidate], now: float) -> int | None:
    """
    Strict-priority chooser: the first candidate in list order that is
    running or runnable wins; list order is the priority. No draws.
    """
    for candidate in candidates:
        if candidate.running or candidate.is_runnable(now):
            return candidate.id
    return None


@dataclass(frozen=True)
class ActivitySpec:
    """
    Activity strategy parameters, all caller-injected.

    The cooldown is ``cooldown_base_seconds`` plus a uniform draw times
    ``cooldown_span_seconds``; ``mood_threshold`` is the minimum mood value
    to start; ``can_finish_after_seconds`` / ``must_finish_after_seconds``
    bound a run; ``start_in_cooldown`` arms the cooldown at creation.
    """

    cooldown_base_seconds: float = 0.0
    cooldown_span_seconds: float = 0.0
    mood_threshold: float = -math.inf
    can_finish_after_seconds: float = 0.0
    must_finish_after_seconds: float = math.inf
    start_in_cooldown: bool = False

    def __post_init__(self) -> None:
        for name in ("cooldown_base_seconds", "cooldown_span_seconds",
                     "can_finish_after_seconds"):
            value = getattr(self, name)
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and not negative")
        if math.isnan(self.mood_threshold) or math.isnan(
                self.must_finish_after_seconds):
            raise ValueError("activity thresholds must not be NaN")
        if self.must_finish_after_seconds < self.can_finish_after_seconds:
            raise ValueError("must_finish must not precede can_finish")


class ActivityGate:
    """
    Explicit-state activity cooldown and run-duration gate.

    ``wants_to_start`` is the decision point: before the cooldown deadline
    it returns ``False`` and consumes no draw; at or after the deadline it
    re-draws the next cooldown (``now + base + draw * span``, one draw) and
    returns whether the mood reaches the threshold. Calling it therefore
    commits the next cooldown whether or not the caller then starts, which
    is what breaks regular restart cycles. ``start``/``finish`` only track
    the run for the can/must-finish durations.
    """

    def __init__(self, now: float, spec: ActivitySpec,
                 draws: Sequence[float] = ()) -> None:
        if not math.isfinite(now):
            raise ValueError("now must be finite")
        _check_draws(draws)
        self.spec = spec
        self._started_at: float | None = None
        self._cooldown_until: float | None = None
        self.draws_consumed = 0
        if spec.start_in_cooldown:
            self._cooldown_until = now + self._draw_cooldown(draws)

    def _draw_cooldown(self, draws: Sequence[float]) -> float:
        if len(draws) < 1:
            raise ValueError("an activity cooldown draw is required")
        self.draws_consumed += 1
        return (self.spec.cooldown_base_seconds
                + draws[0] * self.spec.cooldown_span_seconds)

    @property
    def cooldown_until(self) -> float | None:
        return self._cooldown_until

    @property
    def started_at(self) -> float | None:
        return self._started_at

    def wants_to_start(self, now: float, mood: float,
                       draws: Sequence[float] = ()) -> tuple[bool, int]:
        """``(wants, draws consumed)``; re-draws the cooldown at expiry."""
        if not math.isfinite(now) or not math.isfinite(mood):
            raise ValueError("now and mood must be finite")
        _check_draws(draws)
        if self._cooldown_until is not None and now < self._cooldown_until:
            return False, 0
        before = self.draws_consumed
        self._cooldown_until = now + self._draw_cooldown(draws)
        return mood >= self.spec.mood_threshold, self.draws_consumed - before

    def start(self, now: float) -> None:
        if not math.isfinite(now):
            raise ValueError("now must be finite")
        self._started_at = now

    def finish(self, now: float) -> None:
        if not math.isfinite(now):
            raise ValueError("now must be finite")
        self._started_at = None

    def can_finish(self, now: float) -> bool:
        return (self._started_at is not None
                and now - self._started_at
                >= self.spec.can_finish_after_seconds)

    def must_finish(self, now: float) -> bool:
        return (self._started_at is not None
                and now - self._started_at
                >= self.spec.must_finish_after_seconds)


@dataclass(frozen=True)
class ActivityFamily:
    """One freeplay activity family: synthetic score, duration bounds and routes."""

    id: str
    flat_score: float
    min_seconds: float
    max_seconds: float
    routes: tuple[str, ...]
    wheels: bool = False


def default_families() -> tuple[ActivityFamily, ...]:
    """Synthetic shipped families; the caller may replace them wholesale."""
    return (
        ActivityFamily("social", 1.2, 3.0, 9.0, ("face", "both")),
        ActivityFamily("idle", 1.0, 3.0, 8.0, _ROUTES),
        ActivityFamily("objects", 1.15, 3.0, 10.0, ("cube", "both")),
        ActivityFamily("exploration", 1.05, 4.0, 12.0, _ROUTES, wheels=True),
        ActivityFamily("calm", 0.8, 5.0, 14.0, _ROUTES),
        ActivityFamily("games", 0.95, 3.0, 8.0, ("face", "cube", "both")),
        ActivityFamily("cube_play", 1.25, 0.0, 60.0, ("cube", "both"), wheels=True),
    )


@dataclass(frozen=True)
class FreeplayConfig:
    """Synthetic defaults for the scheduler; every value is caller-overridable."""

    queue_capacity: int = 64
    interrupt_rank: int = 65
    urgent_ttl_seconds: float = 4.0
    normal_ttl_seconds: float = 35.0
    playback_retry_seconds: float = 0.5
    reserve_timeout_seconds: float = 15.0
    max_active_seconds: float = 180.0
    media_grace_seconds: float = 3.0
    idle_media_timeout_seconds: float = 20.0
    silence_face_seconds: float = 20.0
    silence_alone_seconds: float = 30.0
    bored_alone_seconds: float = 30.0
    boredom_activity_seconds: float = 60.0
    boredom_protest_seconds: float = 120.0
    fallback_retry_seconds: float = 5.0
    freeplay_first_delay_seconds: float = 4.0
    freeplay_interval_min_seconds: float = 3.0
    freeplay_interval_span_seconds: float = 3.0
    family_rest_seconds: float = 6.0
    repetition_floor: float = 0.12
    repetition_window_seconds: float = 45.0
    running_floor: float = 0.1
    running_bonus_max: float = 0.2
    running_bonus_window_seconds: float = 12.0
    # Injected penalty/bonus graphs. None derives a synthetic two-point
    # graph from the scalar fields above; the original graph points are
    # unknown configuration and are never shipped as defaults.
    repetition_graph: ScoreGraph | None = None
    running_penalty_graph: ScoreGraph | None = None
    chooser_bonus_graph: ScoreGraph | None = None
    families: tuple[ActivityFamily, ...] = field(default_factory=default_families)

    def __post_init__(self) -> None:
        if self.queue_capacity < 1:
            raise ValueError("queue_capacity must be at least 1")
        for name in ("urgent_ttl_seconds", "normal_ttl_seconds", "reserve_timeout_seconds",
                     "max_active_seconds", "idle_media_timeout_seconds",
                     "repetition_window_seconds", "running_bonus_window_seconds"):
            if not math.isfinite(getattr(self, name)) or getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive and finite")
        ids = [family.id for family in self.families]
        if len(ids) != len(set(ids)):
            raise ValueError("family ids must be unique")
        for family in self.families:
            if family.flat_score < 0 or family.min_seconds < 0 or family.max_seconds < family.min_seconds:
                raise ValueError(f"invalid family {family.id!r}")
            if not family.routes or any(route not in _ROUTES for route in family.routes):
                raise ValueError(f"invalid routes for family {family.id!r}")


@dataclass(frozen=True)
class EventInput:
    """An event offered by the caller; rank and cooldown are product policy."""

    kind: str
    rank: int
    situation: str | None = None
    source: str = ""
    cooldown_seconds: float = 0.0
    probability: float = 1.0
    wheels: bool = False
    family: str | None = None
    ttl_seconds: float | None = None
    merge_key: str | None = None
    merge_window_seconds: float = 0.0
    hold_seconds: float = 0.0


@dataclass
class Event:
    """Scheduler state of one event. Copies are returned to the caller."""

    id: int
    kind: str
    situation: str
    rank: int
    source: str
    key: str
    expires_at: float
    cooldown_seconds: float
    wheels: bool = False
    family: str | None = None
    merge_key: str | None = None
    hold_seconds: float = 0.0
    state: str = "received"
    retry_at: float = -math.inf
    admitted_at: float | None = None
    ends_at: float | None = None
    media_deadline: float | None = None
    reserved_until: float | None = None
    open_ended: bool = False


@dataclass(frozen=True)
class Transition:
    """One journalable state change; no event leaves the queue without one."""

    event_id: int
    kind: str
    state: str
    reason: str | None = None


@dataclass(frozen=True)
class Observation:
    """Caller observations for one background step; values, never callbacks."""

    face: bool = False
    cube: bool = False
    media_busy: bool = False
    unavailable_families: tuple[str, ...] = ()
    needs_brackets: Mapping[str, str] = field(default_factory=dict)
    happy: float = 0.0
    confident: float = 0.0


@dataclass(frozen=True)
class Decision:
    """Result of one engine call: transitions to journal plus the decision."""

    transitions: tuple[Transition, ...] = ()
    event: Event | None = None
    draws_consumed: int = 0
    media_blocks: bool | None = None
    scores: tuple[tuple[str, float], ...] = ()
    mood: str | None = None


def _check_draws(draws: Sequence[float]) -> None:
    for draw in draws:
        if not math.isfinite(draw) or not 0.0 <= draw < 1.0:
            raise ValueError("draws must be uniform values in [0, 1)")


def _mood_factor(family_id: str, mood: str) -> float:
    if mood == "Sad":
        return {"calm": 1.25, "social": 0.75}.get(family_id, 1.0)
    if mood == "Happy":
        return {"social": 1.1, "games": 1.1}.get(family_id, 1.0)
    return 1.0


def _repetition_factor(
        config: FreeplayConfig, family_id: str, now: float,
        last_stop: Mapping[str, float],
        last_stop_clean: Mapping[str, bool]) -> float:
    """Repetition graph value, suppressed 1 s after a clean stop."""
    if family_id not in last_stop:
        return 1.0
    age = max(0.0, now - last_stop[family_id])
    if last_stop_clean.get(family_id, False) \
            and age < REPETITION_SUPPRESSION_SECONDS:
        return 1.0
    graph = config.repetition_graph or ScoreGraph((
        (0.0, config.repetition_floor),
        (config.repetition_window_seconds, 1.0)))
    return graph.evaluate(age)


def _family_draw_needed(
        config: FreeplayConfig, family: ActivityFamily, now: float,
        last_stop: Mapping[str, float],
        last_stop_clean: Mapping[str, bool], mood: str) -> bool:
    """Whether a non-running family passes the raw score > 0 filter."""
    raw = family.flat_score * _mood_factor(family.id, mood) * _repetition_factor(
        config, family.id, now, last_stop, last_stop_clean)
    return raw > 0


def score_activities(
        config: FreeplayConfig, now: float, eligible: Sequence[str],
        current_family: str | None, family_started_at: float | None,
        last_stop: Mapping[str, float], mood: str,
        draws: Sequence[float],
        last_stop_clean: Mapping[str, bool] | None = None,
        accumulated_bonuses: Mapping[str, float] | None = None,
) -> tuple[tuple[tuple[str, float], ...], int]:
    """
    Score eligible families with the chooser formulas. Configuration order
    is the ordered candidate order and breaks ties. A raw score <= 0 is
    ignored and consumes no draw; the running family scores
    ``max((base + accumulated bonus) * running graph + bonus graph + 0.1,
    0.01)`` and consumes no draw; every other passing family consumes one
    draw in configuration order and adds ``draw * 0.1``. The
    repetition penalty is the repetition graph over the time since the
    last stop, suppressed during the first second after a clean stop.
    Returns scores sorted best first and the number of draws consumed.
    """
    _check_draws(draws)
    clean = last_stop_clean or {}
    bonuses = accumulated_bonuses or {}
    eligible_set = set(eligible)
    scored: list[tuple[int, str, float]] = []
    consumed = 0
    for index, family in enumerate(config.families):
        if family.id not in eligible_set:
            continue
        base = family.flat_score * _mood_factor(family.id, mood)
        if family.id == current_family:
            age = (max(0.0, now - family_started_at)
                   if family_started_at is not None else 0.0)
            running_graph = config.running_penalty_graph or ScoreGraph((
                (0.0, 1.0),
                (max(family.max_seconds, 1e-9), config.running_floor)))
            # Never started: unit running penalty, bonus graph at 0.
            penalty = (running_graph.evaluate(age)
                       if family_started_at is not None else 1.0)
            raw = (base + bonuses.get(family.id, 0.0)) * penalty
            if not raw > 0:
                continue
            bonus_graph = config.chooser_bonus_graph or ScoreGraph((
                (0.0, config.running_bonus_max),
                (config.running_bonus_window_seconds, 0.0)))
            score = max(CHOOSER_RUNNING_SCORE_MIN,
                        raw + bonus_graph.evaluate(age)
                        + CHOOSER_RUNNING_BONUS_CONST)
        else:
            raw = base * _repetition_factor(
                config, family.id, now, last_stop, clean)
            if not raw > 0:  # also skips NaN, matching draw prevalidation
                continue
            if consumed >= len(draws):
                raise ValueError("not enough draws for activity scoring")
            score = raw + draws[consumed] * CHOOSER_NOISE_SPAN
            consumed += 1
        scored.append((index, family.id, score))
    scored.sort(key=lambda item: (-item[2], item[0]))
    return tuple((family_id, score) for _, family_id, score in scored), consumed


class FreeplayEngine:
    """
    Explicit-state scheduler. Create one per session; ``reset`` starts fresh.
    State does not survive Stop unless the caller keeps the object: ``cancel``
    empties the queue with a transition per event, and a fresh engine has no
    carry-over. Cooldowns live in one ledger and commit only at admission
    (family rest commits when a family ends).
    """

    def __init__(self, now: float, config: FreeplayConfig | None = None) -> None:
        self.config = config or FreeplayConfig()
        self.reset(now)

    def reset(self, now: float) -> None:
        if not math.isfinite(now):
            raise ValueError("now must be finite")
        self._last_now = now
        self._serial = 0
        self._pending: list[Event] = []
        self._reserved: Event | None = None
        self._active: Event | None = None
        self._cooldowns: dict[str, float] = {}
        self._last_admitted_merge: dict[str, tuple[int, float]] = {}
        self._last_expression = now
        self._last_interaction = now
        self._boredom = 0
        self._next_freeplay = now + self.config.freeplay_first_delay_seconds
        self._next_fallback = -math.inf
        self._media_busy_since: float | None = None
        self._media_timed_out = False
        self._current_family: str | None = None
        self._family_started_at: float | None = None
        self._family_last_stop: dict[str, float] = {}
        self._family_stop_clean: dict[str, bool] = {}
        self._running_bonus = 0.0
        self._excluded_family: str | None = None
        self._undelivered: list[Transition] = []
        self._inflight: list[Transition] | None = None

    def drain_transitions(self) -> tuple[Transition, ...]:
        """
        Transitions produced before a call raised (for example a missing
        draw after expiries already happened). Drain and journal them; the
        queue never discards an event silently, even on a caller error.
        """
        drained, self._undelivered = tuple(self._undelivered), []
        return drained

    # Read-only views (copies, so callers cannot mutate engine state).
    @property
    def pending(self) -> tuple[Event, ...]:
        return tuple(replace(event) for event in self._pending)

    @property
    def reserved(self) -> Event | None:
        return replace(self._reserved) if self._reserved is not None else None

    @property
    def active(self) -> Event | None:
        return replace(self._active) if self._active is not None else None

    @property
    def cooldowns(self) -> dict[str, float]:
        return dict(self._cooldowns)

    @property
    def boredom(self) -> int:
        return self._boredom

    @property
    def current_family(self) -> str | None:
        return self._current_family

    @property
    def running_bonus(self) -> float:
        """Bonus accumulated while acting; reset at admit/family end."""
        return self._running_bonus

    def increase_score_while_acting(self, amount: float) -> None:
        """
        Feed the running family's accumulated score bonus. The caller
        decides when acting earns bonus; the engine accumulates it while
        the family acts, lets it influence the next family choice, and
        resets it when a new action is admitted or the family ends, so it
        never leaks into another action or family.
        """
        if not math.isfinite(amount):
            raise ValueError("amount must be finite")
        if self._current_family is None:
            raise ValueError("no running family to accumulate bonus for")
        self._running_bonus += amount

    def _tick(self, now: float) -> None:
        if not math.isfinite(now):
            raise ValueError("now must be finite")
        if now < self._last_now:
            raise ValueError("now must be monotonic")
        self._last_now = now

    @staticmethod
    def _transition(transitions: list[Transition], event: Event, state: str,
                    reason: str | None = None) -> None:
        event.state = state
        transitions.append(Transition(event.id, event.kind, state, reason))

    def _end_family(self, now: float, family: str | None = None,
                    clean: bool = False) -> None:
        target = family if family is not None else self._current_family
        if target is None:
            return
        self._family_last_stop[target] = now
        self._family_stop_clean[target] = clean
        if self._current_family == target:
            self._running_bonus = 0.0
        self._cooldowns[f"family:{target}"] = now + self.config.family_rest_seconds
        if self._current_family == target:
            self._current_family = None
            self._family_started_at = None

    def _refuse(self, transitions: list[Transition], event: Event, now: float, reason: str) -> None:
        self._transition(transitions, event, "refused", reason)
        if event.kind == "fallback":
            self._next_fallback = now + self.config.fallback_retry_seconds
        if event.family is not None:
            self._end_family(now, event.family)

    def receive(self, now: float, offered: EventInput,
                draws: Sequence[float] = ()) -> Decision:
        """Offer an event. Probability below 1 consumes exactly one draw."""
        self._tick(now)
        _check_draws(draws)
        if not offered.kind:
            raise ValueError("kind must not be empty")
        if not 0.0 <= offered.probability <= 1.0:
            raise ValueError("probability must be in [0, 1]")
        if offered.cooldown_seconds < 0 or offered.hold_seconds < 0:
            raise ValueError("cooldown and hold must not be negative")
        if offered.family is not None and offered.family not in {
                family.id for family in self.config.families}:
            raise ValueError(f"unknown family {offered.family!r}")
        consumed = 0
        if offered.probability < 1.0:
            if not draws:
                raise ValueError("a probability draw is required")
            consumed = 1
        ttl = offered.ttl_seconds
        if ttl is None:
            ttl = (self.config.urgent_ttl_seconds if offered.rank >= self.config.interrupt_rank
                   else self.config.normal_ttl_seconds)
        if ttl <= 0:
            raise ValueError("ttl must be positive")
        self._serial += 1
        event = Event(
            id=self._serial, kind=offered.kind,
            situation=offered.situation or offered.kind, rank=offered.rank,
            source=offered.source, key=f"{offered.kind}:{offered.source}",
            expires_at=now + ttl, cooldown_seconds=offered.cooldown_seconds,
            wheels=offered.wheels, family=offered.family,
            merge_key=offered.merge_key, hold_seconds=offered.hold_seconds)
        transitions: list[Transition] = []
        self._transition(transitions, event, "received")
        if offered.merge_key is not None:
            for queued in (*self._pending, self._reserved, self._active):
                if queued is not None and queued.merge_key == offered.merge_key:
                    self._transition(transitions, event, "merged", f"merged_into_{queued.id}")
                    return Decision(tuple(transitions), replace(event), consumed)
            recent = self._last_admitted_merge.get(offered.merge_key)
            if (recent is not None and offered.merge_window_seconds > 0
                    and now - recent[1] < offered.merge_window_seconds):
                self._transition(transitions, event, "merged", f"merged_into_{recent[0]}")
                return Decision(tuple(transitions), replace(event), consumed)
        if consumed and draws[0] >= offered.probability:
            self._refuse(transitions, event, now, "probability")
            return Decision(tuple(transitions), replace(event), consumed)
        if len(self._pending) >= self.config.queue_capacity:
            lowest = min(self._pending, key=lambda item: (item.rank, item.id))
            if lowest.rank >= event.rank:
                self._refuse(transitions, event, now, "queue_full")
                return Decision(tuple(transitions), replace(event), consumed)
            self._pending.remove(lowest)
            self._refuse(transitions, lowest, now, "displaced_by_higher_rank")
        self._pending.append(event)
        self._transition(transitions, event, "pending")
        return Decision(tuple(transitions), replace(event), consumed)

    def advance(self, now: float, media_busy: bool = False) -> Decision:
        """
        Expire pending events, finish or watchdog-release the active event,
        bound a stale reservation, and report whether media still blocks
        scheduling. The watchdog never truncates a clip before its estimated
        end plus hold plus grace, and an idle busy episode unblocks once.
        """
        self._tick(now)
        transitions: list[Transition] = []
        media_blocks = self._watchdog(now, media_busy, transitions)
        if self._reserved is not None and self._reserved.reserved_until is not None \
                and now >= self._reserved.reserved_until:
            stale, self._reserved = self._reserved, None
            self._refuse(transitions, stale, now, "reservation_timeout")
        for event in list(self._pending):
            if now >= event.expires_at:
                self._pending.remove(event)
                reason = ("lower_rank_while_busy"
                          if self._active is not None and not self._can_interrupt(event)
                          else "expired")
                self._transition(transitions, event, "expired", reason)
                if event.family is not None and event.family == self._current_family:
                    self._end_family(now)
        return Decision(tuple(transitions), media_blocks=media_blocks)

    def _watchdog(self, now: float, media_busy: bool,
                  transitions: list[Transition]) -> bool:
        if not media_busy:
            self._media_busy_since = None
            self._media_timed_out = False
            if self._active is not None and self._active.ends_at is not None \
                    and now >= self._active.ends_at:
                self._finish_active(transitions, now, None)
            return False
        if self._media_timed_out:
            return False
        active = self._active
        if active is not None:
            self._media_busy_since = None
            if active.media_deadline is not None:
                if now >= active.media_deadline:
                    self._finish_active(transitions, now, "watchdog/media_busy_timeout")
                    self._media_timed_out = True
                    return False
                if active.ends_at is not None:
                    active.ends_at = min(
                        active.media_deadline, max(active.ends_at, now + 0.1))
            elif active.ends_at is not None and now >= active.ends_at and active.open_ended:
                self._finish_active(transitions, now, "active_timeout")
            return True
        if self._media_busy_since is None:
            self._media_busy_since = now
        if now - self._media_busy_since >= self.config.idle_media_timeout_seconds:
            transitions.append(Transition(
                0, "watchdog", "timeout", "watchdog/media_busy_timeout_no_active"))
            self._media_timed_out = True
            return False
        return True

    def _can_interrupt(self, event: Event) -> bool:
        return event.rank >= self.config.interrupt_rank and (
            self._active is None or event.rank > self._active.rank)

    def reserve(self, now: float, wheels_available: bool = True, busy: bool = False,
                media_busy: bool = False,
                not_ready_kinds: Sequence[str] = ()) -> Decision:
        """
        Reserve the highest-ranked admissible event (rank, then arrival).
        Cooldown and wheel refusals are terminal transitions; busy, retry and
        not-ready events stay pending and are never discarded here.
        """
        advanced = self.advance(now, media_busy)
        transitions = list(advanced.transitions)
        if self._reserved is not None:
            return Decision(tuple(transitions), media_blocks=advanced.media_blocks)
        not_ready = set(not_ready_kinds)
        for event in sorted(self._pending, key=lambda item: (-item.rank, item.id)):
            reason = None
            if event.wheels and not wheels_available:
                reason = "wheels_disabled"
            elif now < self._cooldowns.get(event.key, -math.inf):
                reason = "cooldown"
            if reason is not None:
                self._pending.remove(event)
                self._refuse(transitions, event, now, reason)
            elif now >= event.retry_at and event.kind not in not_ready and (
                    not busy and self._active is None or self._can_interrupt(event)):
                self._pending.remove(event)
                event.reserved_until = min(
                    event.expires_at, now + self.config.reserve_timeout_seconds)
                self._reserved = event
                self._transition(transitions, event, "reserved")
                return Decision(tuple(transitions), replace(event),
                                media_blocks=advanced.media_blocks)
        return Decision(tuple(transitions), media_blocks=advanced.media_blocks)

    def requeue(self, now: float, event_id: int, reason: str) -> Decision:
        """Return a reserved event to pending, or terminate it explicitly."""
        self._tick(now)
        transitions: list[Transition] = []
        if self._reserved is None or self._reserved.id != event_id:
            raise ValueError(f"event {event_id} is not reserved")
        event, self._reserved = self._reserved, None
        event.reserved_until = None
        if now >= event.expires_at:
            self._transition(transitions, event, "expired", reason)
        elif len(self._pending) >= self.config.queue_capacity:
            self._refuse(transitions, event, now, "queue_full")
        else:
            event.retry_at = now + self.config.playback_retry_seconds
            self._pending.append(event)
            self._transition(transitions, event, "pending", reason)
        return Decision(tuple(transitions), replace(event))

    def admit(self, now: float, event_id: int, ends_at: float | None = None,
              media_watchdog: bool = True) -> Decision:
        """
        Admit a reserved event after the caller's gate accepted playback.
        This is the only point where its cooldown commits. ``ends_at=None``
        is an open-ended window (for example feeding): no media deadline, but
        still bounded by ``max_active_seconds``.
        """
        self._tick(now)
        if self._reserved is None or self._reserved.id != event_id:
            raise ValueError(f"event {event_id} is not reserved")
        if ends_at is not None and (not math.isfinite(ends_at) or ends_at < now):
            raise ValueError("ends_at must be finite and not in the past")
        transitions: list[Transition] = []
        event, self._reserved = self._reserved, None
        event.reserved_until = None
        if self._active is not None:
            self._finish_active(transitions, now, f"interrupted_by_{event.kind}")
        if event.cooldown_seconds:
            self._cooldowns[event.key] = now + event.cooldown_seconds
        if event.merge_key is not None:
            self._last_admitted_merge[event.merge_key] = (event.id, now)
        self._last_expression = now
        event.admitted_at = now
        event.open_ended = ends_at is None
        event.ends_at = ends_at if ends_at is not None else now + self.config.max_active_seconds
        event.media_deadline = (
            max(now, event.ends_at, now + event.hold_seconds)
            + self.config.media_grace_seconds
            if media_watchdog and ends_at is not None else None)
        self._active = event
        # A new action starts with no accumulated bonus; the previous
        # action's bonus already influenced the choice to continue.
        self._running_bonus = 0.0
        # A newly admitted clip starts its own watchdog episode, even if the
        # previous episode timed out while media stayed busy.
        self._media_timed_out = False
        self._media_busy_since = None
        if event.family is not None:
            if self._current_family != event.family:
                self._end_family(now)
                self._current_family = event.family
                self._family_started_at = now
                self._excluded_family = None
        else:
            self._end_family(now)
        if event.situation == "bored" and now - self._last_interaction \
                >= self.config.bored_alone_seconds:
            self._boredom = max(1, self._boredom)
        if event.kind == "boredom_activity":
            self._boredom = 2
        if event.kind == "boredom_protest":
            self._boredom = 3
        self._transition(transitions, event, "admitted")
        return Decision(tuple(transitions), replace(event))

    def _finish_active(self, transitions: list[Transition], now: float,
                       reason: str | None) -> None:
        if self._active is None:
            return
        event, self._active = self._active, None
        self._transition(transitions, event,
                         "interrupted" if reason else "done", reason)
        self._last_expression = now
        if reason:
            self._end_family(now)
        if event.family is None:
            self._next_freeplay = now

    def finish(self, now: float, reason: str | None = None) -> Decision:
        """Finish the active event (done, or interrupted with a reason)."""
        self._tick(now)
        transitions: list[Transition] = []
        self._finish_active(transitions, now, reason)
        return Decision(tuple(transitions))

    def cancel(self, now: float, reason: str) -> Decision:
        """Stop: terminate active, reserved and pending, each with a transition."""
        self._tick(now)
        transitions: list[Transition] = []
        self._finish_active(transitions, now, reason)
        if self._reserved is not None:
            reserved, self._reserved = self._reserved, None
            self._refuse(transitions, reserved, now, reason)
        for event in list(self._pending):
            self._pending.remove(event)
            self._refuse(transitions, event, now, reason)
        self._end_family(now)
        return Decision(tuple(transitions))

    def change_family(self, now: float) -> Decision:
        """End the current family and exclude it from the next choice."""
        self._tick(now)
        self._excluded_family = self._current_family
        self._end_family(now, clean=True)
        return Decision()

    def interacted(self, now: float) -> Decision:
        """Record interaction: boredom resets, bored pending work is refused."""
        self._tick(now)
        transitions: list[Transition] = []
        self._last_interaction = now
        self._boredom = 0
        for event in list(self._pending):
            if event.kind.startswith("boredom") or (
                    event.kind == "fallback" and event.situation == "bored"):
                self._pending.remove(event)
                self._refuse(transitions, event, now, "interaction")
        return Decision(tuple(transitions))

    def _family_completed(self, now: float) -> bool:
        """Whether the current family reached its maximum duration."""
        if self._current_family is None or self._family_started_at is None:
            return False
        spec = next(item for item in self.config.families
                    if item.id == self._current_family)
        return now - self._family_started_at >= min(spec.max_seconds, 60.0)

    def _eligible_families(self, observation: Observation, now: float) -> list[str]:
        route = ("both" if observation.face and observation.cube else
                 "face" if observation.face else
                 "cube" if observation.cube else "alone")
        brackets = {str(need).lower(): str(bracket).capitalize()
                    for need, bracket in observation.needs_brackets.items()}
        for bracket in brackets.values():
            if bracket not in _BRACKETS:
                raise ValueError(f"unknown need bracket {bracket!r}")
        eligible = [
            family.id for family in self.config.families
            if route in family.routes
            and family.id not in observation.unavailable_families
            and family.id != self._excluded_family
            and self._cooldowns.get(f"family:{family.id}", -math.inf) <= now]
        if brackets.get("energy") in _LOW_BRACKETS:
            eligible = [name for name in eligible
                        if name not in ("exploration", "cube_play")]
        return eligible

    def _schedule_family(self, transitions: list[Transition], now: float, family_id: str,
                         kind: str = "freeplay") -> Event:
        family = next(item for item in self.config.families if item.id == family_id)
        decision = self.receive(now, EventInput(
            kind=kind, rank=10, situation=family_id, family=family_id,
            wheels=family.wheels))
        transitions.extend(decision.transitions)
        assert decision.event is not None
        return decision.event

    def background(self, now: float, observation: Observation,
                   draws: Sequence[float] = ()) -> Decision:
        """
        Anti-silence, boredom progression and freeplay activity choice.
        Draw order: one interval draw at a freeplay opportunity, then one
        scoring draw per eligible non-running family in configuration order.
        A critical need strictly prioritizes the calm family when eligible.
        """
        try:
            return self._background(now, observation, draws)
        except ValueError:
            if self._inflight:
                self._undelivered.extend(self._inflight)
            raise
        finally:
            self._inflight = None

    def _background(self, now: float, observation: Observation,
                    draws: Sequence[float]) -> Decision:
        _check_draws(draws)
        mood = simple_mood(observation.happy, observation.confident)
        advanced = self.advance(now, observation.media_busy)
        transitions = list(advanced.transitions)
        self._inflight = transitions
        if self._active is not None or self._reserved is not None or self._pending:
            return Decision(tuple(transitions), media_blocks=advanced.media_blocks,
                            mood=mood)
        ignored = now - self._last_interaction
        if self._boredom in (1, 2) and ignored >= self.config.boredom_protest_seconds \
                and now >= self._next_fallback:
            self._next_fallback = now + 30.0
            decision = self.receive(now, EventInput(
                kind="boredom_protest", rank=10, situation="bored_protest"))
            transitions.extend(decision.transitions)
            return Decision(tuple(transitions), decision.event,
                            media_blocks=advanced.media_blocks, mood=mood)
        eligible = self._eligible_families(observation, now)
        if self._boredom == 1 and ignored >= self.config.boredom_activity_seconds \
                and now >= self._next_freeplay:
            family = "cube_play" if observation.cube else "exploration"
            if family in eligible:
                event = self._schedule_family(transitions, now, family,
                                              kind="boredom_activity")
                return Decision(tuple(transitions), event,
                                media_blocks=advanced.media_blocks, mood=mood)
        if self._boredom == 0 and not observation.face \
                and ignored >= self.config.bored_alone_seconds \
                and now >= self._next_fallback:
            decision = self.receive(now, EventInput(
                kind="fallback", rank=10, situation="bored"))
            transitions.extend(decision.transitions)
            self._next_freeplay = now + self.config.freeplay_first_delay_seconds
            return Decision(tuple(transitions), decision.event,
                            media_blocks=advanced.media_blocks, mood=mood)
        silence = (self.config.silence_face_seconds if observation.face
                   else self.config.silence_alone_seconds)
        if now - self._last_expression >= silence:
            if now >= self._next_fallback:
                decision = self.receive(now, EventInput(
                    kind="fallback", rank=10,
                    situation="social_glance" if observation.face else "bored"))
                transitions.extend(decision.transitions)
                self._next_freeplay = now + self.config.freeplay_first_delay_seconds
                return Decision(tuple(transitions), decision.event,
                                media_blocks=advanced.media_blocks, mood=mood)
            return Decision(tuple(transitions), media_blocks=advanced.media_blocks,
                            mood=mood)
        if now < self._next_freeplay:
            return Decision(tuple(transitions), media_blocks=advanced.media_blocks,
                            mood=mood)
        brackets = {str(bracket).capitalize()
                    for bracket in observation.needs_brackets.values()}
        critical_winner = "calm" if "Critical" in brackets and "calm" in eligible else None
        current = self._current_family
        keep_current = False
        end_current = False
        if current is not None and self._family_started_at is not None:
            spec = next(item for item in self.config.families if item.id == current)
            age = now - self._family_started_at
            if current not in eligible or age >= min(spec.max_seconds, 60.0) \
                    or critical_winner is not None and critical_winner != current:
                end_current = True
            elif age < spec.min_seconds:
                keep_current = True
        # Validate the draw count before mutating family or schedule state:
        # one interval draw, plus one scoring draw per eligible non-running
        # family when neither keeping the current family nor strict priority.
        eligible_after = [name for name in eligible
                          if not end_current or name != current]
        critical_after = ("calm" if "Critical" in brackets
                          and "calm" in eligible_after else None)
        needed = 1
        if not keep_current and critical_after is None:
            running = None if end_current else current
            # A family ending now stops at ``now``: account for its fresh
            # repetition penalty when counting the draws scoring will use.
            stops_after = dict(self._family_last_stop)
            clean_after = dict(self._family_stop_clean)
            if end_current and current is not None:
                stops_after[current] = now
                clean_after[current] = self._family_completed(now)
            needed += sum(
                1 for family in self.config.families
                if family.id in eligible_after and family.id != running
                and _family_draw_needed(
                    self.config, family, now, stops_after, clean_after, mood))
        if len(draws) < needed:
            raise ValueError(
                f"freeplay opportunity requires {needed} draws, got {len(draws)}")
        if end_current:
            self._end_family(now, clean=self._family_completed(now))
            eligible = self._eligible_families(observation, now)
            critical_winner = critical_after
        self._next_freeplay = now + self.config.freeplay_interval_min_seconds \
            + draws[0] * self.config.freeplay_interval_span_seconds
        if keep_current and current is not None:
            event = self._schedule_family(transitions, now, current)
            return Decision(tuple(transitions), event, draws_consumed=1,
                            media_blocks=advanced.media_blocks, mood=mood)
        if critical_winner is not None:
            event = self._schedule_family(transitions, now, critical_winner)
            return Decision(tuple(transitions), event, draws_consumed=1,
                            media_blocks=advanced.media_blocks, mood=mood)
        bonuses = ({self._current_family: self._running_bonus}
                   if self._current_family is not None else {})
        scores, consumed = score_activities(
            self.config, now, eligible, self._current_family,
            self._family_started_at, self._family_last_stop, mood, draws[1:],
            self._family_stop_clean, bonuses)
        if not scores:
            return Decision(tuple(transitions), draws_consumed=1 + consumed,
                            media_blocks=advanced.media_blocks, mood=mood,
                            scores=scores)
        event = self._schedule_family(transitions, now, scores[0][0])
        return Decision(tuple(transitions), event, draws_consumed=1 + consumed,
                        media_blocks=advanced.media_blocks, mood=mood, scores=scores)
