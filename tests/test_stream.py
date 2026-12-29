import io
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from obd_replay import Replay
from obd_replay.__main__ import main


class SerialReads(unittest.TestCase):
    def setUp(self):
        self.port = Replay([{"command": "A\tB", "chunks": [
            [0, "AB"], [0, "C"], [3, "DE>"], [10, "X"]]}])
        self.assertEqual(self.port.next_command, b"AB")
        self.port.write(b"ab\r")

    def test_fragmentation(self):
        port = self.port
        self.assertEqual(port.in_waiting, 3)
        self.assertEqual(port.read(), b"A")
        self.assertEqual(port.read(3, timeout_ms=2), b"BC")
        self.assertEqual(port.now_ms, 2)
        self.assertEqual(port.in_waiting, 0)
        self.assertEqual(port.read(1, timeout_ms=1), b"D")
        self.assertEqual(port.in_waiting, 2)
        self.assertEqual(port.read_until(), b"E>")
        self.assertTrue(port.response_pending)
        self.assertIsNone(port.next_command)
        self.assertEqual(port.read(2, timeout_ms=10), b"X")
        self.assertEqual(port.now_ms, 13)
        self.assertTrue(port.complete)

    def test_invalid_size_and_zero_read(self):
        for size in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                self.port.read(size)
        self.assertEqual(self.port.read(0), b"")
        self.assertEqual(self.port.now_ms, 0)
        self.assertEqual(self.port.read(6), b"ABCDE>")

    def test_all_chunk_boundaries(self):
        payload = "41 0D 2A\r\n>"
        for split in range(1, len(payload)):
            port = Replay([{"command": "010D", "chunks": [
                [0, payload[:split]], [1, payload[split:]]]}])
            port.write(b"010D\r")
            self.assertEqual(port.read_until(b"\r\n"), payload[:-1].encode())
            self.assertEqual(port.read(), b">")
            self.assertTrue(port.complete)


class CommandLine(unittest.TestCase):
    def invoke(self, *args):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            try:
                code = main(args)
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_demo_and_strict(self):
        self.assertEqual(self.invoke("check")[0], 0)
        code, output, _ = self.invoke("run")
        self.assertEqual(code, 0)
        self.assertIn("010C", output)
        self.assertIn("timeout", output)
        self.assertIn("010D", output)
        self.assertEqual(self.invoke("run", "--strict")[0], 1)

    def test_unread_bytes(self):
        code, output, error = self.invoke("run", "--timeout-ms", "250")
        self.assertEqual(code, 1)
        self.assertIn("SEARCHING", output)
        self.assertIn("Unread", error)

    def test_invalid_input(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "bad.json"
            self.assertEqual(self.invoke("check", str(path))[0], 2)
            path.write_text("[{}]")
            code, _, error = self.invoke("check", str(path))
            self.assertEqual(code, 2)
            self.assertIn("step 0", error)
        self.assertEqual(self.invoke("run", "--timeout-ms", "-1")[0], 2)

    def test_check_rejects_run_only_options(self):
        for options in (("--strict",), ("--timeout-ms", "1")):
            with self.subTest(options=options):
                self.assertEqual(self.invoke("check", *options)[0], 2)

    def test_explicit_empty_path_never_runs_demo(self):
        code, output, _ = self.invoke("run", "")
        self.assertEqual((code, output), (2, ""))

    def test_empty_script_is_not_a_successful_cli_test(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "empty.json"
            path.write_text("[]")
            for action in ("check", "run"):
                self.assertEqual(self.invoke(action, str(path))[0], 2)

    def test_utf8_bom_and_option_order(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "session.json"
            path.write_text('[{"command":"ATI","chunks":[[2,"OK>"]]}]', encoding="utf-8-sig")
            code, output, _ = self.invoke("run", "--timeout-ms", "2", str(path))
            self.assertEqual(code, 0)
            self.assertIn("OK>", output)

    def test_duplicate_keys_are_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "ambiguous.json"
            path.write_text('[{"command":"A","command":"B","chunks":[]}]')
            with self.assertRaisesRegex(ValueError, "duplicate"):
                Replay.from_file(path)
            self.assertEqual(self.invoke("check", str(path))[0], 2)

    def test_distinguish_extra_output_from_timeout(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "suffix.json"
            path.write_text('[{"command":"ATI","chunks":[[0,"OK>extra"]]}]')
            code, _, error = self.invoke("run", str(path))
            self.assertEqual(code, 1)
            self.assertIn("after the prompt", error)
            self.assertNotIn("increase", error)

    def test_partial_reply_fails_but_silence_is_allowed(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "short.json"
            path.write_text('[{"command":"010D","chunks":[[0,"41 0D 2"]]}]')
            code, output, error = self.invoke("run", str(path))
            self.assertEqual(code, 1)
            self.assertIn("41 0D 2", output)
            self.assertIn("No prompt", error)
            path.write_text('[{"command":"010D","chunks":[]}]')
            self.assertEqual(self.invoke("run", str(path))[0], 0)
            self.assertEqual(self.invoke("run", str(path), "--strict")[0], 1)

    def test_invalid_chunk_identifies_file_and_position(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "bad-delay.json"
            path.write_text('[{"command":"A","chunks":[[0,"A"],[-1,">"]]}]')
            code, _, error = self.invoke("check", str(path))
            self.assertEqual(code, 2)
            self.assertIn("bad-delay.json", error)
            self.assertIn("step 0: chunk 1", error)
