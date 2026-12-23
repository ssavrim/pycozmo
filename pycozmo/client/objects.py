"""

Objects, cube lights, backpack lights and camera of the fork's Client.

"""

from threading import Lock
from typing import Any
import time

from .. import camera
from .. import client_upstream
from .. import lights
from .. import protocol_encoder


__all__ = [
    "CUBE_GAMMA",
    "ObjectsMixin",
]


#: Gamma of the cube LEDs, as set by the original application.
CUBE_GAMMA = 0x80


class ObjectsMixin(client_upstream.Client):
    """ Object slots and cube lights with their gamma, backpack side lights and the settle time of the camera. """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        # Since when the camera streams (time.monotonic) and in which color mode, if it does.
        self._camera_streaming: tuple[float, bool] | None = None
        self._cube_light_lock = Lock()
        self._cube_gamma: dict[int, int] = dict()
        super().__init__(*args, **kwargs)

    def _on_object_connection_state(self, cli: Any, pkt: protocol_encoder.ObjectConnectionState) -> None:
        # A cube that connects again may have lost its gamma.
        with self._cube_light_lock:
            self._cube_gamma.pop(pkt.object_id, None)
        if not pkt.connected:
            current = self.connected_objects.get(pkt.object_id)
            if current and pkt.factory_id != 0 and current["factory_id"] != pkt.factory_id:
                # A late disconnection of an object whose slot has been reused by another one.
                return
        super()._on_object_connection_state(cli, pkt)

    def set_object_connection(self, factory_id: int, slot: int = 1) -> None:
        """Connect a discovered cube or charging platform to one of the robot's 4 object slots (0-3).

        A factory ID of 0 disconnects the object in the slot. The default slot 1 is the byte that the former
        ``connect=True`` argument sent. Completion is asynchronous; listen for ObjectConnectionState and use its
        object_id when addressing the cube.
        """
        if isinstance(slot, bool) or not isinstance(slot, int) or not 0 <= slot <= 3:  # type: ignore[redundant-expr]
            raise ValueError("slot must be an integer in 0..3")
        self.conn.send(protocol_encoder.ObjectConnect(factory_id=factory_id, object_id=slot))

    def set_cube_lights(self, object_id: int, states: Any, *, rotation_period_frames: int = 0,
                        gamma: int | None = CUBE_GAMMA) -> None:
        """Set four cube lights by connected object ID.

        Calls to this method serialize selection and light packets. Direct sends
        of CubeId or CubeLights must also be coordinated by the application.

        The gamma of the cube LEDs is sent before the first lights of a cube (and again after the cube connects
        again), as the original application does; without it, white shows as yellow and red. Pass None to not send it.
        """
        select = protocol_encoder.CubeId(object_id=object_id, rotation_period_frames=rotation_period_frames)
        command = protocol_encoder.CubeLights(states=states)
        with self._cube_light_lock:
            if gamma is not None and self._cube_gamma.get(object_id) != gamma:
                self.conn.send(protocol_encoder.SetCubeGamma(gamma=gamma))
                self._cube_gamma[object_id] = gamma
            self.conn.send(select)
            self.conn.send(command)

    def set_object_accel_stream(self, object_id: int, enable: bool = True) -> None:
        """Enable or disable ObjectAccel packets for a connected object ID."""
        self.conn.send(protocol_encoder.StreamObjectAccel(object_id=object_id, enable=enable))

    def set_all_backpack_lights(self, light: protocol_encoder.LightState) -> None:
        """ Set the five backpack lights. The left and right LEDs are red only: they stay off for white and grey. """
        side = lights.side_light(light)
        self.set_backpack_lights(side, light, light, light, side)

    def enable_camera(self, enable: bool = True, color: bool = False) -> None:
        """ Enable or disable camera image streaming in color or grayscale. """
        super().enable_camera(enable, color)
        if not enable:
            self._camera_streaming = None
        elif self._camera_streaming is None or self._camera_streaming[1] != color:
            self._camera_streaming = (time.monotonic(), color)

    def camera_settle_remaining(self, color: bool = False) -> float | None:
        """
        Seconds before the images of the camera are clean (camera.SETTLE_TIME after it starts), or None when it does
        not stream in this color mode.
        """
        if self._camera_streaming is None or self._camera_streaming[1] != color:
            return None
        return max(0.0, self._camera_streaming[0] + camera.SETTLE_TIME - time.monotonic())
