from typing import Any

import numpy as np

import pycozmo
from pycozmo import anim_encoder
from pycozmo import audio
from pycozmo import protocol_encoder
from pycozmo.anim import PreprocessedClip


class TestAnimationWire:

    def test_head_duration_uses_both_bytes(self) -> None:
        pkt = protocol_encoder.AnimHead(duration_ms=1000, angle_deg=-20)
        assert pkt.to_bytes() == b"\xe8\x03\xec"
        decoded = protocol_encoder.AnimHead.from_bytes(b"\xe8\x03\xec")
        assert (decoded.duration_ms, decoded.angle_deg) == (1000, -20)

    def test_lift_duration_uses_both_bytes(self) -> None:
        pkt = protocol_encoder.AnimLift(duration_ms=1500, height_mm=60)
        assert pkt.to_bytes() == b"\xdc\x05\x3c"
        decoded = protocol_encoder.AnimLift.from_bytes(b"\xdc\x05\x3c")
        assert (decoded.duration_ms, decoded.height_mm) == (1500, 60)

    def test_variability_does_not_change_duration(self) -> None:
        clip = anim_encoder.AnimClip("duration", [
            anim_encoder.AnimHeadAngle(duration_ms=1000, angle_deg=-20, variability_deg=4),
            anim_encoder.AnimLiftHeight(duration_ms=1500, height_mm=60, variability_mm=7),
        ])
        head, lift = PreprocessedClip.from_anim_clip(clip).keyframes[0]
        # PyCozmo draws the variability on the host, like the original application: only the angle and the height
        # vary.
        assert isinstance(head, protocol_encoder.AnimHead) and isinstance(lift, protocol_encoder.AnimLift)
        assert [head.to_bytes()[:2], lift.to_bytes()[:2]] == [b"\xe8\x03", b"\xdc\x05"]
        assert abs(head.angle_deg + 20) <= 4
        assert abs(lift.height_mm - 60) <= 7

    def test_turn_to_recorded_heading_sends_parameters(self) -> None:
        keyframe = anim_encoder.AnimTurnToRecordedHeading(
            offset_deg=-90, speed_deg_per_sec=120, accel_deg_per_sec_2=500, decel_deg_per_sec_2=600,
            tolerance_deg=3, num_half_revs=2, use_shortest_dir=True)
        pkt = PreprocessedClip.from_anim_clip(anim_encoder.AnimClip("turn", [keyframe])).keyframes[0][0]
        assert pkt.to_bytes() == b"\xa6\xff\x78\x00\xf4\x01\x58\x02\x03\x00\x02\x00\x01"


class FakeAnimationController:

    def __init__(self) -> None:
        self.frames: list[tuple[Any, Any, Any]] = []

    def play_anim_frame(self, audio_pkt: Any, image_pkt: Any, pkts: Any) -> None:
        self.frames.append((audio_pkt, image_pkt, pkts))

    def cancel_anim(self) -> None:
        pass


class TestPlayAnimEnd:

    def test_last_keyframe_finishes_before_end(self) -> None:
        clip = anim_encoder.AnimClip("end", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=100, angle_deg=0),
            anim_encoder.AnimHeadAngle(trigger_time_ms=330, duration_ms=990, angle_deg=-20),
        ])
        ppclip = PreprocessedClip.from_anim_clip(clip)
        assert ppclip.duration_ms == 1320

        cli = pycozmo.Client()
        cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
        cli.play_anim_ppclip(ppclip)
        frames = cli.anim_controller.frames  # type: ignore[attr-defined]
        pkts = [pkt for _, _, pkts in frames for pkt in pkts or ()]
        assert isinstance(pkts[-1], protocol_encoder.EndAnimation)
        # Frames from the last head keyframe up to, but not including, EndAnimation must cover its 990 ms.
        last_head = max(i for i, (_, _, pkts) in enumerate(frames)
                        if any(isinstance(pkt, protocol_encoder.AnimHead) for pkt in pkts or ()))
        assert (len(frames) - 1 - last_head) * 33 >= 990

    def test_keyframe_timing(self) -> None:
        clip = anim_encoder.AnimClip("timing", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=33, angle_deg=0),
            anim_encoder.AnimHeadAngle(trigger_time_ms=33, duration_ms=33, angle_deg=10),
            anim_encoder.AnimHeadAngle(trigger_time_ms=330, duration_ms=33, angle_deg=20),
        ])
        cli = pycozmo.Client()
        cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
        cli.play_anim_ppclip(PreprocessedClip.from_anim_clip(clip))
        frames = cli.anim_controller.frames  # type: ignore[attr-defined]
        # The first frame starts the animation. Each keyframe is sent in the frame that contains its trigger time.
        head_frames = [i - 1 for i, (_, _, pkts) in enumerate(frames)
                       if any(isinstance(pkt, protocol_encoder.AnimHead) for pkt in pkts or ())]
        assert head_frames == [0, 1, 10]


class TestPlayAnimAudio:

    def play(self, clip: anim_encoder.AnimClip, num_audio_pkts: int) -> list[tuple[Any, Any, Any]]:
        cli = pycozmo.Client()
        cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
        audio_pkts = audio.encode_pcm(np.zeros(num_audio_pkts * audio.SAMPLES_PER_FRAME, dtype=np.int16))
        cli.play_anim_ppclip(PreprocessedClip.from_anim_clip(clip), audio_pkts)
        frames: list[tuple[Any, Any, Any]] = cli.anim_controller.frames  # type: ignore[attr-defined]
        # The first frame starts the animation and the last one ends it.
        assert frames[0][0] is None and frames[-1][0] is None
        assert [audio_pkt for audio_pkt, _, _ in frames[1:-1] if audio_pkt] == audio_pkts
        return frames

    def test_audio_starts_with_the_clip(self) -> None:
        clip = anim_encoder.AnimClip("audio", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=33, angle_deg=0),
            anim_encoder.AnimHeadAngle(trigger_time_ms=330, duration_ms=330, angle_deg=10),
        ])
        frames = self.play(clip, 5)
        # One audio packet per frame from the first animation frame.
        assert all(audio_pkt for audio_pkt, _, _ in frames[1:6])
        assert not any(audio_pkt for audio_pkt, _, _ in frames[6:])

    def test_animation_lasts_until_the_audio_ends(self) -> None:
        clip = anim_encoder.AnimClip("audio", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=99, angle_deg=0),
        ])
        frames = self.play(clip, 20)
        assert len(frames) == 22
        assert isinstance(frames[-1][2][0], protocol_encoder.EndAnimation)


    def test_sound_keeps_its_offset_to_a_late_first_keyframe(self) -> None:
        clip = anim_encoder.AnimClip("audio", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=100, duration_ms=33, angle_deg=10),
        ])
        frames = self.play(clip, 6)
        assert [i - 1 for i, (_, _, pkts) in enumerate(frames)
                if any(isinstance(pkt, protocol_encoder.AnimHead) for pkt in pkts or ())] == [3]

    def test_long_sound_is_cut_at_the_playback_limit(self) -> None:
        clip = anim_encoder.AnimClip("audio", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=33, angle_deg=10),
        ])
        cli = pycozmo.Client()
        cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
        cli.play_anim_ppclip(PreprocessedClip.from_anim_clip(clip),
                             audio.encode_pcm(np.ones(1000 * audio.SAMPLES_PER_FRAME, dtype=np.int16)))
        assert len(cli.anim_controller.frames) == 30 * 30  # type: ignore[attr-defined]


class TestPlayAnimSound:

    class Mixer:
        """ Plays 2 frames of sound with any clip. """

        def mix(self, clip: anim_encoder.AnimClip, seed: int | None = None) -> np.ndarray:
            return np.full(2 * audio.SAMPLES_PER_FRAME, 1000, dtype=np.int16)

    def sounds(self, mixer: Any, allowed_types: Any = None) -> int:
        """ Number of frames with sound that play_anim() sends. """
        cli = pycozmo.Client()
        cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
        cli.anim_audio_mixer = mixer
        cli._clip_metadata = {"clip": None}  # type: ignore[dict-item]
        cli._clips = {"clip": anim_encoder.AnimClip("clip", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=33, angle_deg=10)])}
        cli.play_anim("clip", allowed_types=allowed_types)
        return sum(pkt is not None for pkt, _, _ in cli.anim_controller.frames)  # type: ignore[attr-defined]

    def test_plays_sound_unless_disabled_or_filtered_out(self) -> None:
        assert self.sounds(self.Mixer()) == 2
        assert self.sounds(None) == 0
        assert self.sounds(self.Mixer(), (anim_encoder.AnimHeadAngle, )) == 0
        assert self.sounds(self.Mixer(), (anim_encoder.AnimHeadAngle, anim_encoder.AnimRobotAudio)) == 2


class TestInitAnimController:

    def test_id(self) -> None:
        assert protocol_encoder.PACKETS_BY_ID[0x9f] is protocol_encoder.InitAnimController
        assert protocol_encoder.InitAnimController().to_bytes() == b""
