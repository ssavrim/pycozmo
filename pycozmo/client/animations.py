"""

Animations of the fork's Client: keyframe type filters, group cooldowns and animation events.

"""

from typing import Any

from .. import anim
from .. import anim_encoder
from .. import client_upstream
from .. import event
from .. import protocol_encoder
from ..logger import logger, logger_animation


__all__ = [
    "AnimationsMixin",
]


class AnimationsMixin(client_upstream.Client):
    """ play_anim() and play_anim_group() with keyframe type filters and cooldowns, and EvtAnimationEvent. """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._current_anim_id: int | None = None
        self._anim_cooldowns: dict[str, float] = {}   # clip name -> end of cooldown (time.monotonic)
        super().__init__(*args, **kwargs)

    def start(self) -> None:
        """ Start the connection and animation threads. """
        self.add_handler(protocol_encoder.AnimationEvent, self._on_animation_event)
        super().start()

    def _on_animation_event(self, cli: Any, pkt: protocol_encoder.AnimationEvent) -> None:
        del cli
        # Ignore events of an animation other than the current one.
        if self._current_anim_id is not None and pkt.anim_id != self._current_anim_id:
            logger.debug("Ignoring %s of animation %d.", pkt.event_id.name, pkt.anim_id)
            return
        self.dispatch(event.EvtAnimationEvent, self, pkt.event_id, pkt.timestamp)

    def play_anim(self, name: str, *, allowed_types: Any = None) -> None:
        """Play an original clip, optionally filtering to specified keyframe types."""
        if not self._clip_metadata:
            raise ValueError("Animations not loaded.")
        elif name not in self._clip_metadata:
            raise ValueError("Unknown clip name.")

        if name not in self._clips:
            self._load_clips(self._clip_metadata[name].fspec)
        if allowed_types is not None:
            ppclip = anim.PreprocessedClip.from_anim_clip(self._clips[name], allowed_types=allowed_types)
        else:
            if name not in self._ppclips:
                self._ppclips[name] = anim.PreprocessedClip.from_anim_clip(self._clips[name])
            ppclip = self._ppclips[name]
        # As for the other tracks, the sound only plays when it is not filtered out.
        with_audio = allowed_types is None or anim_encoder.AnimRobotAudio in tuple(allowed_types)
        self.play_anim_ppclip(ppclip, self._mix_anim_audio(self._clips[name]) if with_audio else None)

    def play_anim_group(self, anim_group_name: str, *,  # type: ignore[override]
                        allowed_types: Any = None) -> str | None:
        """
        Play an animation of a group, optionally filtering to specified keyframe types.

        Returns the name of the clip that plays, or None when the group is unknown or none of its clips can play now.
        """
        logger_animation.info("Playing animation group {}".format(anim_group_name))
        animation_group = self.animation_groups.get(anim_group_name)
        if not animation_group:
            logger_animation.error("Failed to find animation group {}.".format(anim_group_name))
            return None
        member = animation_group.choose_member(cooldowns=self._anim_cooldowns,
                                               head_angle_rad=self.head_angle.radians)
        if member is None:
            logger_animation.error("No animation of group {} can be played.".format(anim_group_name))
            return None
        logger_animation.info("Playing animation {}".format(member.name))
        self.play_anim(member.name, allowed_types=allowed_types)
        return str(member.name)
