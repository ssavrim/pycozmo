from typing import Any

import numpy as np

import pycozmo
from pycozmo import anim_encoder
from pycozmo import audio
from pycozmo import protocol_encoder
from pycozmo.anim import PreprocessedClip
from tests.test_animation_wire import FakeAnimationController


class Mixer:
    """ Plays 2 frames of sound with any clip. """

    def mix(self, clip: anim_encoder.AnimClip, seed: int | None = None) -> np.ndarray:
        return np.full(2 * audio.SAMPLES_PER_FRAME, 1000, dtype=np.int16)


def play_with_audio(clip: anim_encoder.AnimClip, num_audio_pkts: int) -> list[tuple[Any, Any, Any]]:
    """ Frames that play_anim_ppclip() sends for a clip and some silent sound. """
    cli = pycozmo.Client()
    cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
    audio_pkts = audio.encode_pcm(np.zeros(num_audio_pkts * audio.SAMPLES_PER_FRAME, dtype=np.int16))
    cli.play_anim_ppclip(PreprocessedClip.from_anim_clip(clip), audio_pkts)
    frames: list[tuple[Any, Any, Any]] = cli.anim_controller.frames  # type: ignore[attr-defined]
    # The first frame starts the animation and the last one ends it.
    assert frames[0][0] is None and frames[-1][0] is None
    assert [audio_pkt for audio_pkt, _, _ in frames[1:-1] if audio_pkt] == audio_pkts
    return frames


def sounds(mixer: Any, allowed_types: Any = None) -> int:
    """ Number of frames with sound that play_anim() sends. """
    cli = pycozmo.Client()
    cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
    cli.anim_audio_mixer = mixer
    cli._clip_metadata = {"clip": None}  # type: ignore[dict-item]
    cli._clips = {"clip": anim_encoder.AnimClip("clip", [
        anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=33, angle_deg=10)])}
    cli.play_anim("clip", allowed_types=allowed_types)
    return sum(pkt is not None for pkt, _, _ in cli.anim_controller.frames)  # type: ignore[attr-defined]


def test_sound_keeps_its_offset_to_a_late_first_keyframe() -> None:
    clip = anim_encoder.AnimClip("audio", [
        anim_encoder.AnimHeadAngle(trigger_time_ms=100, duration_ms=33, angle_deg=10),
    ])
    frames = play_with_audio(clip, 6)
    assert [i - 1 for i, (_, _, pkts) in enumerate(frames)
            if any(isinstance(pkt, protocol_encoder.AnimHead) for pkt in pkts or ())] == [3]


def test_plays_sound_unless_disabled_or_filtered_out() -> None:
    assert sounds(Mixer()) == 2
    assert sounds(None) == 0
    assert sounds(Mixer(), (anim_encoder.AnimHeadAngle, )) == 0
    assert sounds(Mixer(), (anim_encoder.AnimHeadAngle, anim_encoder.AnimRobotAudio)) == 2


def test_play_anim_combines_keyframe_types_and_ignored_tracks() -> None:
    cli = pycozmo.Client()
    cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
    cli._clip_metadata = {"clip": None}  # type: ignore[dict-item]
    cli._clips = {"clip": anim_encoder.AnimClip("clip", [
        anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=33, angle_deg=10),
        anim_encoder.AnimLiftHeight(trigger_time_ms=0, duration_ms=33, height_mm=50),
        anim_encoder.AnimRecordHeading(trigger_time_ms=0),
    ])}
    cli.play_anim("clip", allowed_types=(anim_encoder.AnimHeadAngle, anim_encoder.AnimRecordHeading),
                  ignore_head_track=True)
    frames = cli.anim_controller.frames  # type: ignore[attr-defined]
    assert {type(pkt).__name__ for _, _, pkts in frames for pkt in pkts or ()} == {
        "StartAnimation", "RecordHeading", "EndAnimation"}


def test_faces_can_be_kept_until_the_next_one() -> None:
    clip = anim_encoder.AnimClip("face", [
        anim_encoder.AnimProceduralFace(trigger_time_ms=0, left_eye=[0] * 19, right_eye=[0] * 19),
        anim_encoder.AnimProceduralFace(trigger_time_ms=330, left_eye=[0] * 19, right_eye=[0] * 19, center_y=20),
    ])
    assert len(PreprocessedClip.from_anim_clip(clip).keyframes) == 11
    assert sorted(PreprocessedClip.from_anim_clip(clip, interpolate_faces=False).keyframes) == [0, 330]


def test_long_sound_is_cut_at_the_playback_limit() -> None:
    clip = anim_encoder.AnimClip("audio", [
        anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=33, angle_deg=10),
    ])
    cli = pycozmo.Client()
    cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
    cli.play_anim_ppclip(PreprocessedClip.from_anim_clip(clip),
                         audio.encode_pcm(np.ones(1000 * audio.SAMPLES_PER_FRAME, dtype=np.int16)))
    assert len(cli.anim_controller.frames) == 30 * 30  # type: ignore[attr-defined]
