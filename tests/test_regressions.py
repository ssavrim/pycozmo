# mypy: disable-error-code="arg-type,assignment,dict-item,operator"
# These tests drive the code with simple stand-ins for the client, the robot packets and the clips.
import threading


import pycozmo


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
