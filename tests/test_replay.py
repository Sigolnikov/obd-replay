import tempfile
import unittest
from pathlib import Path

from obd_replay import Replay, UnexpectedCommand


class ReplayTests(unittest.TestCase):
    def test_demo(self):
        port = Replay.demo()
        self.assertEqual(port.write(b"atz\r\n"), 5)
        self.assertEqual(port.read_until(timeout_ms=0), b"ATZ\r\rELM327 v1.5\r\r>")
        port.write(b"01 00\r")
        self.assertEqual(port.read_until(timeout_ms=250), b"SEARCHING...\r")
        self.assertEqual(port.now_ms, 250)
        with self.assertRaises(RuntimeError):
            port.write(b"010C\r")
        self.assertEqual(port.read_until(timeout_ms=599), b"")
        self.assertEqual(port.read_until(timeout_ms=1), b"41 00 BE 3E B8 13\r\r>")
        self.assertEqual(port.now_ms, 850)
        port.write(b"010C\r")
        self.assertEqual(port.read_until(timeout_ms=250), b"")
        self.assertEqual(port.now_ms, 1100)
        port.write(b"01\t0d\r")
        self.assertFalse(port.complete)
        self.assertEqual(port.read_until(), b"  41  0D\t2A \r\n\r>")
        self.assertEqual(port.now_ms, 1120)
        self.assertTrue(port.complete)
        with self.assertRaises(UnexpectedCommand):
            port.write(b"ATZ\r")

    def test_split_delimiter_and_buffered_suffix(self):
        port = Replay([{"command": "A", "chunks": [[2, "one\r"], [3, "\ntwo>"]]}])
        port.write(b"A\r")
        self.assertEqual(port.read_until(b"\r\n"), b"one\r\n")
        self.assertEqual(port.now_ms, 5)
        self.assertFalse(port.complete)
        self.assertEqual(port.read_until(timeout_ms=0), b"two>")
        self.assertTrue(port.complete)

    def test_rejected_writes_do_not_advance(self):
        port = Replay.demo()
        for bad in (b"ATZ", b"ATZ\n", b"ATZ\rATZ\r", b"ATI\r"):
            with self.assertRaises(UnexpectedCommand):
                port.write(bad)
        port.write(b"ATZ\r")
        self.assertTrue(port.read_until().endswith(b">"))

    def test_repeated_commands_from_file(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "session.json"
            path.write_text('[{"command":"A","chunks":[]},{"command":"A","chunks":[[1,"OK>"]]}]')
            port = Replay.from_file(path)
        port.write(b"A\r")
        self.assertEqual(port.read_until(), b"")
        port.write(b"A\r")
        self.assertEqual(port.read_until(), b"OK>")
        self.assertEqual(port.now_ms, 1001)

    def test_invalid_fixtures(self):
        for chunks in (None, [[-1, "x"]], [[True, "x"]], [[0]], [[0, "\u00e9"]], [[0, ""]]):
            with self.subTest(chunks=chunks), self.assertRaisesRegex(ValueError, "step 0"):
                Replay([{"command": "A", "chunks": chunks}])

    def test_invalid_reads_preserve_pending_data(self):
        port = Replay.demo()
        port.write(b"ATZ\r")
        with self.assertRaises(ValueError):
            port.read_until(b"")
        with self.assertRaises(ValueError):
            port.read_until(timeout_ms=-1)
        self.assertEqual(port.read_until(b"\r"), b"ATZ\r")
