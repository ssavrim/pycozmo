"""

Changes that the fork makes to the keyframes of a clip before and after ``anim.PreprocessedClip.from_anim_clip()``,
which stays upstream's except for its calls to this module: keyframe type filters, head and lift variability, speed
limits, sound, event keyframes, and face animations that replace procedural faces. See docs/specs/animation-stream.md.

"""

from collections.abc import Iterable
import copy
import pathlib
import random
from typing import Any

from . import anim_encoder
from . import anim_renderer
from . import protocol_encoder
from .logger import logger


__all__ = [
    "MAX_BODY_SPEED_MMPS",
    "MAX_BODY_TURN_SPEED_DEGPS",

    "prepare_clip",
    "audio_packets",
    "event_packet",
    "remove_covered_faces",
]


#: Speed limit of straight and arc motions.
MAX_BODY_SPEED_MMPS = 220
#: Speed limit of turns in place.
MAX_BODY_TURN_SPEED_DEGPS = 300
#: Duration of an animation frame, in milliseconds, as in anim.FRAME_MS.
FRAME_MS = 33


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def _vary(value: int, variability: int, rng: random.Random | None) -> int:
    """ Draw from [value - variability, value + variability]. """
    if variability <= 0:
        return value
    return (rng or random).randint(value - variability, value + variability)


def _limit(keyframe: anim_encoder.AnimKeyframe, rng: random.Random | None) -> anim_encoder.AnimKeyframe:
    """ Copy of a keyframe with its variability drawn and its values within the ranges of the robot. """
    if isinstance(keyframe, anim_encoder.AnimHeadAngle):
        keyframe = copy.copy(keyframe)
        keyframe.angle_deg = _clamp(_vary(keyframe.angle_deg, keyframe.variability_deg, rng), -128, 127)
        keyframe.duration_ms = _clamp(keyframe.duration_ms, 0, 0xffff)
    elif isinstance(keyframe, anim_encoder.AnimLiftHeight):
        keyframe = copy.copy(keyframe)
        keyframe.height_mm = _clamp(_vary(keyframe.height_mm, keyframe.variability_mm or 0, rng), 0, 255)
        keyframe.duration_ms = _clamp(keyframe.duration_ms, 0, 0xffff)
    elif isinstance(keyframe, anim_encoder.AnimBodyMotion):
        keyframe = copy.copy(keyframe)
        if keyframe.radius_mm == "POINT_TURN":
            keyframe.radius_mm = "TURN_IN_PLACE"
        elif keyframe.radius_mm not in ("STRAIGHT", "TURN_IN_PLACE"):
            keyframe.radius_mm = float(keyframe.radius_mm)
        limit = MAX_BODY_TURN_SPEED_DEGPS if keyframe.radius_mm == "TURN_IN_PLACE" else MAX_BODY_SPEED_MMPS
        keyframe.speed = _clamp(keyframe.speed, -limit, limit)
    return keyframe


def prepare_clip(clip: anim_encoder.AnimClip, allowed_types: Any = None,
                 rng: random.Random | None = None) -> anim_encoder.AnimClip:
    """
    Copy of a clip with only the keyframes of allowed_types (all for None), their variability drawn from rng (the
    module generator by default) and their values within the ranges of the robot.
    """
    return anim_encoder.AnimClip(clip.name, [
        _limit(keyframe, rng) for keyframe in clip.keyframes
        if allowed_types is None or isinstance(keyframe, allowed_types)])


def audio_packets(clip: anim_encoder.AnimClip, allowed_types: Any, renderer: Any) -> dict[int, protocol_encoder.Packet]:
    """ Sound of a clip by time in ms, from a wwise_audio.AnimAudioRenderer, or nothing without one. """
    if renderer is None or not (allowed_types is None or anim_encoder.AnimRobotAudio in tuple(allowed_types)):
        return {}
    # The whole track is rendered at once: sounds overlap and are mixed.
    track = renderer.render(clip)
    for line in track.log:
        logger.debug("{}: {}".format(clip.name, line))
    return dict(track.packets)


def event_packet(keyframe: anim_encoder.AnimEvent, clip_name: str) -> list[protocol_encoder.Packet]:
    """ Packet of an event keyframe. The robot reports it back with AnimationEvent when it plays it. """
    try:
        event_type = protocol_encoder.AnimEventType[keyframe.event_id]
    except KeyError:
        logger.warning("Ignoring unknown animation event '{}' in clip '{}'.".format(keyframe.event_id, clip_name))
        return []
    return [protocol_encoder.AnimEvent(event_id=event_type)]


def remove_covered_faces(keyframes: dict[int, list[protocol_encoder.Packet]],
                         sprite_anims: Iterable[anim_encoder.AnimFaceAnimation],
                         face_anim_dir: str | pathlib.Path | None) -> None:
    """ Remove the procedural faces during face animations, whose images are the last ones of their frames. """
    for sprite_anim in sprite_anims:
        start = sprite_anim.trigger_time_ms
        count = len(anim_renderer.load_face_sprites(face_anim_dir, sprite_anim.anim_name))
        for time_ms in [t for t in keyframes if start <= t < start + count * FRAME_MS]:
            pkts = keyframes[time_ms]
            images = [pkt for pkt in pkts if isinstance(pkt, protocol_encoder.DisplayImage)]
            covered = images[:-1] if (time_ms - start) % FRAME_MS == 0 else images
            pkts[:] = [pkt for pkt in pkts if not any(pkt is image for image in covered)]
            if not pkts:
                del keyframes[time_ms]
