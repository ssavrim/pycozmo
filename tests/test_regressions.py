# mypy: disable-error-code="arg-type,assignment,dict-item,operator"
# These tests drive the code with simple stand-ins for the client, the robot packets and the clips.
import struct
import threading
from unittest.mock import patch

import pytest

import pycozmo
from pycozmo import audio, protocol_encoder


def test_wait_for_robot_requires_completed_initialization():
    client = pycozmo.Client()
    client.robot_fw_sig = {'version': 2381}
    client.serial_number = 123
    with pytest.raises(pycozmo.exception.ConnectionTimeout):
        client.wait_for_robot(timeout=0.01)
    with patch.object(client.conn, 'send'), patch.object(client.anim_controller, 'start'), \
            patch('pycozmo.client.time.sleep'):
        client._initialize_robot()
    client.wait_for_robot(timeout=0.01)


def test_wait_for_robot_supports_early_and_late_ready():
    client = pycozmo.Client()
    client._robot_ready.set()
    client.wait_for_robot(timeout=0)
    client._robot_ready.clear()
    timer = threading.Timer(0.02, client._robot_ready.set)
    timer.start()
    try:
        client.wait_for_robot(timeout=1)
    finally:
        timer.join()


def test_disconnect_clears_robot_readiness():
    client = pycozmo.Client()
    client._robot_found.set()
    client._robot_ready.set()
    with patch.object(client.conn, 'disconnect'):
        client.disconnect()
    with pytest.raises(pycozmo.exception.ConnectionTimeout):
        client.wait_for_robot(timeout=0)


def test_manual_initialization_waits_for_robot_found():
    client = pycozmo.Client(auto_initialize=False)
    with pytest.raises(pycozmo.exception.ConnectionTimeout):
        client.wait_for_robot(timeout=0)
    client._robot_found.set()
    client.wait_for_robot(timeout=0)
