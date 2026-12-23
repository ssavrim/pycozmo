"""Loopback tests of the fork's session checks in pycozmo.conn."""

import time
from collections.abc import Iterator
from threading import Event

import pytest

import pycozmo


# Upper bound for any single wait in these loopback tests, in seconds.
TIMEOUT = 5.0


class Link:
    """ A server and a client connection on the loopback interface, on a port that the system picks. """

    def __init__(self) -> None:
        self.s_conn_e = Event()
        self.c_conn_e = Event()
        self.s = pycozmo.conn.Connection(("127.0.0.1", 0), server=True)
        self.s.add_handler(pycozmo.protocol_encoder.Connect, lambda cli, pkt: self.s_conn_e.set())
        self.c = pycozmo.conn.Connection(self.s.sock.getsockname())
        self.c.add_handler(pycozmo.protocol_encoder.Connect, lambda cli, pkt: self.c_conn_e.set())
        self.started = False

    def start(self) -> None:
        self.s.start()
        self.c.start()
        self.started = True

    def connect(self) -> None:
        self.c.connect()
        assert self.s_conn_e.wait(TIMEOUT)
        assert self.c_conn_e.wait(TIMEOUT)

    def close(self) -> None:
        # Runs even when an assertion fails, so no connection or thread outlives its test.
        if self.started:
            self.started = False
            self.c.stop()
            self.s.stop()
        self.c.sock.close()
        self.s.sock.close()


@pytest.fixture
def link() -> Iterator[Link]:
    result = Link()
    try:
        yield result
    finally:
        result.close()


def test_connect_and_disconnect_change_the_state(link: Link) -> None:
    link.start()
    link.connect()
    assert link.c.state == pycozmo.conn.Connection.CONNECTED
    link.c.disconnect()
    assert link.c.state == pycozmo.conn.Connection.IDLE


def test_server_sends_robot_frames_that_the_client_accepts(link: Link) -> None:
    link.start()
    link.connect()
    assert link.c.recv_thread.received_frames > 0
    assert link.s.recv_thread.discarded_frames == 0


def test_client_ignores_frames_outside_of_a_session(link: Link) -> None:
    link.start()
    link.connect()
    link.c.disconnect()
    link.c_conn_e.clear()
    discarded = link.c.recv_thread.discarded_frames
    # Send a robot frame with a Connect straight from the bound server socket, so that it reaches the client
    # whatever state the server is in. The closed client session must not deliver it.
    client_port = link.c.sock.getsockname()[1]
    frame = pycozmo.frame.Frame(
        pycozmo.protocol_declaration.FrameType.ROBOT, 0, 0, 0, [pycozmo.protocol_encoder.Connect()])
    link.s.sock.sendto(frame.to_bytes(), ("127.0.0.1", client_port))
    deadline = time.monotonic() + TIMEOUT
    while link.c.recv_thread.discarded_frames == discarded and time.monotonic() < deadline:
        time.sleep(0.01)
    assert link.c.recv_thread.discarded_frames > discarded
    assert not link.c_conn_e.wait(0.2)
    assert link.c.state == pycozmo.conn.Connection.IDLE
