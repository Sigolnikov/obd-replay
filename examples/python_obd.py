"""Run python-OBD against an entirely synthetic serial connection."""

from pathlib import Path
from unittest.mock import patch

import obd

from obd_replay import Replay


class DemoPort:
    """Only the serial operations used by this fixed-baud test."""

    def __init__(self, replay):
        self.replay = replay
        self.closed = False
        self.error = None

    @property
    def in_waiting(self):
        return self.replay.in_waiting

    def read(self, size):
        return self.replay.read(size, timeout_ms=100)

    def write(self, data):
        try:
            return self.replay.write(data)
        except (ValueError, RuntimeError) as exc:
            self.error = exc  # python-OBD catches serial failures internally
            raise

    def flushInput(self):
        self.replay.read(self.in_waiting, timeout_ms=0)

    def flush(self):
        pass

    def close(self):
        self.closed = True


def run():
    replay = Replay.from_file(Path(__file__).with_name("python_obd.json"))
    port = DemoPort(replay)
    with patch("obd.elm327.serial.serial_for_url", return_value=port):
        client = obd.OBD("replay://synthetic", baudrate=38400, protocol="6",
                         fast=False, timeout=0.1)
        try:
            rpm = client.query(obd.commands.RPM)
            missed = client.query(obd.commands.SPEED)
            speed = client.query(obd.commands.SPEED)
        finally:
            client.close()
    if port.error:
        raise port.error
    if not (port.closed and replay.complete):
        raise RuntimeError(f"Incomplete replay, next command {replay.next_command!r}")
    return rpm.value.magnitude, missed.is_null(), speed.value.magnitude, replay.now_ms


if __name__ == "__main__":
    print(run())
