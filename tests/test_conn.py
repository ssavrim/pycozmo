import socket
import time
import unittest
from threading import Event

import pycozmo


# Upper bound for any single wait in these loopback tests, in seconds.
TIMEOUT = 5.0


class TestConnection(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        pycozmo.setup_basic_logging(log_level="DEBUG", protocol_log_level="DEBUG")

    def setUp(self):
        self.s_conn_e = Event()
        self.c_conn_e = Event()
        self.s_e = Event()
        self.c_e = Event()
        self.started = False
        # Port 0: the operating system picks a free UDP port, so tests can run in parallel.
        self.s = pycozmo.conn.Connection(("127.0.0.1", 0), server=True)
        self.addCleanup(self.s.sock.close)
        self.s.add_handler(pycozmo.protocol_encoder.Connect, lambda cli, pkt: self.s_conn_e.set())
        self.c = pycozmo.conn.Connection(self.s.sock.getsockname())
        self.addCleanup(self.c.sock.close)
        self.c.add_handler(pycozmo.protocol_encoder.Connect, lambda cli, pkt: self.c_conn_e.set())

    def tearDown(self):
        # Runs even when an assertion fails, so no connection or thread outlives its test.
        if self.started:
            self.started = False
            self.c.stop()
            self.s.stop()

    def start(self):
        self.s.start()
        self.c.start()
        self.started = True

    def connect(self):
        self.c.connect()
        self.assertTrue(self.s_conn_e.wait(TIMEOUT))
        self.assertTrue(self.c_conn_e.wait(TIMEOUT))

    def test_connect(self):
        self.start()
        self.connect()
        self.assertEqual(self.c.state, pycozmo.conn.Connection.CONNECTED)
        self.c.disconnect()
        self.assertEqual(self.c.state, pycozmo.conn.Connection.IDLE)

    def test_ping(self):
        self.s.add_handler(pycozmo.protocol_encoder.Ping, lambda cli, pkt: self.s_e.set())
        self.c.add_handler(pycozmo.protocol_encoder.Ping, lambda cli, pkt: self.c_e.set())
        self.start()
        self.connect()
        # The client pings every PING_INTERVAL once connected.
        self.assertTrue(self.c_e.wait(TIMEOUT))
        self.assertTrue(self.s_e.wait(TIMEOUT))

    def test_send_30(self):
        COUNT = 30
        counts = []

        def on_set_robot_volume(cli, pkt):
            counts.append(pkt.level)
            if pkt.level >= COUNT - 1:
                self.s_e.set()

        self.s.add_handler(pycozmo.protocol_encoder.SetRobotVolume, on_set_robot_volume)
        self.start()
        self.connect()
        for i in range(COUNT):
            self.c.send(pycozmo.protocol_encoder.SetRobotVolume(i))
        self.assertTrue(self.s_e.wait(TIMEOUT))
        self.assertEqual(counts, list(range(COUNT)))

    def test_server_sends_robot_frames_that_the_client_accepts(self):
        self.start()
        self.connect()
        self.assertGreater(self.c.recv_thread.received_frames, 0)
        self.assertEqual(self.s.recv_thread.discarded_frames, 0)

    def test_client_ignores_frames_outside_of_a_session(self):
        self.start()
        self.connect()
        self.c.disconnect()
        self.c_conn_e.clear()
        discarded = self.c.recv_thread.discarded_frames
        # Send a robot frame with a Connect straight from the bound server socket, so that it reaches the client
        # whatever state the server is in. The closed client session must not deliver it.
        client_port = self.c.sock.getsockname()[1]
        frame = pycozmo.frame.Frame(
            pycozmo.protocol_declaration.FrameType.ROBOT, 0, 0, 0, [pycozmo.protocol_encoder.Connect()])
        self.s.sock.sendto(frame.to_bytes(), ("127.0.0.1", client_port))
        deadline = time.monotonic() + TIMEOUT
        while self.c.recv_thread.discarded_frames == discarded and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertGreater(self.c.recv_thread.discarded_frames, discarded)
        self.assertFalse(self.c_conn_e.wait(0.2))
        self.assertEqual(self.c.state, pycozmo.conn.Connection.IDLE)


class TestRetransmission:

    def setup_method(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.thread = pycozmo.conn.SendThread(self.sock, ("127.0.0.1", 5551))

    def teardown_method(self) -> None:
        self.sock.close()

    def transmit(self, count: int) -> None:
        """ Hand packets to the socket, as the thread does. """
        for _ in range(count):
            self.thread.send(pycozmo.protocol_encoder.OutputSilence())
        pkts, last_ack = self.thread._collect_messages()
        assert len(pkts) == count
        self.thread._send_packets(pkts, last_ack)

    def test_repeated_ack_does_not_postpone_retransmission(self) -> None:
        thread = self.thread
        self.transmit(3)
        # The robot acknowledges the first packet, then keeps repeating that acknowledgement while it waits for the
        # second one.
        thread.ack(0, 0)
        retry_after = thread.retry_after
        time.sleep(thread.ACK_TIMEOUT * 1.5)
        thread.ack(0, 1)
        assert thread.retry_after == retry_after
        resent = thread._resend_messages()
        assert [seq for seq, _ in resent] == [1, 2]

    def test_ping_bypasses_full_window(self) -> None:
        thread = self.thread
        while not thread.window.is_full():
            thread.window.put(pycozmo.protocol_encoder.Ping())
        sent_frames = thread.sent_frames
        thread.send(pycozmo.protocol_encoder.Ping(0.0, 1, 0))
        assert thread.sent_frames == sent_frames + 1
        assert not thread.queue
