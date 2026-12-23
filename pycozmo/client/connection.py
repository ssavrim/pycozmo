"""

Connection readiness of the fork's Client.

"""

from threading import Event
from typing import Any

from .. import client_upstream
from .. import exception
from ..event import EvtRobotFound, EvtRobotReady


__all__ = [
    "ConnectionMixin",
]


class ConnectionMixin(client_upstream.Client):
    """ wait_for_robot() that also sees an initialization that came before the call. """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._robot_found = Event()
        self._robot_ready = Event()
        super().__init__(*args, **kwargs)

    def dispatch(self, event: Any, *args: Any, **kwargs: Any) -> None:
        """ Dispatch an event; EvtRobotFound and EvtRobotReady also mark the robot found or ready. """
        if event is EvtRobotFound:
            self._robot_found.set()
        elif event is EvtRobotReady:
            self._robot_ready.set()
        super().dispatch(event, *args, **kwargs)

    def connect(self) -> None:
        """ Start connecting to the robot. Use wait_for_robot() to wait for the connection. """
        self._robot_found.clear()
        self._robot_ready.clear()
        super().connect()

    def disconnect(self) -> None:
        """ Disconnect from the robot. """
        self._robot_found.clear()
        self._robot_ready.clear()
        super().disconnect()

    def wait_for_robot(self, timeout: float = 5.0) -> None:
        """Wait for initialization, including events that arrived before this call.

        With automatic initialization disabled, wait for body information instead.
        The timeout applies to the complete wait. Replaces upstream's method, which only waited for events that came
        after the call.
        """
        ready = self._robot_ready if self.auto_initialize else self._robot_found
        if not ready.wait(timeout):
            message = "Failed to initialize Cozmo." if self.auto_initialize else "Failed to connect to Cozmo."
            raise exception.ConnectionTimeout(message)
