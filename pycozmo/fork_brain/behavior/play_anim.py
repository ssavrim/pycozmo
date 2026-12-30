"""

PlayAnim behavior.

"""

from typing import Any

from ... import event
from ... import client

from .base import Behavior, WHEEL_FREE_TYPES


__all__ = [
    "BehaviorPlayAnim",
]


class BehaviorPlayAnim(Behavior):
    """ Play animation triggers without wheel tracks (Brain has no motion safety controller). """

    ALLOWED_TYPES = WHEEL_FREE_TYPES

    def __init__(self, cli: client.Client, conf: Any):
        super().__init__(cli, conf)
        self.anim_triggers = conf.get("animTriggers", [])
        self.current_trigger = 0
        self.add_handler(event.EvtAnimationCompleted, self._on_animation_completed)

    def activate(self) -> None:
        """ Play the first animation trigger. """
        self.current_trigger = 0
        if self.anim_triggers:
            anim_trigger = self.anim_triggers[self.current_trigger]
            self.current_trigger += 1
            if self.cli.play_anim_group(anim_trigger, allowed_types=self.ALLOWED_TYPES) is not None:
                return
        # Finish before activation returns: a queued anonymous completion could cancel a later behavior.
        # Brain activates under its reentrant lock, so its completion handler can deactivate us here.
        self.cli.dispatch(event.EvtBehaviorDone, self.cli)

    def _on_animation_completed(self, cli: Any) -> None:
        # TODO: Support additional animation triggers.
        self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)

    def deactivate(self) -> None:
        """ Cancel the animation. """
        self.cli.cancel_anim()
