"""

Cozmo protocol client and high-level API.

``pycozmo/client_upstream.py`` is upstream's client module, kept verbatim so that upstream changes to it rebase without
conflicts. This package composes the ``Client`` class from it and the fork's mixins, one module per theme of the fork
(see FORK.md).

"""

import inspect
from typing import Any

from ..client_upstream import Client as UpstreamClient
from .animations import AnimationsMixin
from .connection import ConnectionMixin
from .motion import MotionMixin
from .objects import CUBE_GAMMA, ObjectsMixin
from .robot_state import RobotStateMixin
from .sound import SoundMixin


__all__ = [
    "Client",
    "CUBE_GAMMA",
]


class Client(
        ObjectsMixin,
        MotionMixin,
        RobotStateMixin,
        AnimationsMixin,
        SoundMixin,
        ConnectionMixin,
        UpstreamClient):
    """ Cozmo protocol client and high-level API class. """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

    # The mixins pass the arguments on to upstream's Client: show its signature.
    __init__.__signature__ = inspect.signature(UpstreamClient.__init__)  # type: ignore[attr-defined]
