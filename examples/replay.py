"""Run from the checkout with python -m examples.replay."""

from obd_replay import Replay


def main():
    adapter = Replay.demo()
    for command in (b"ATZ", b"01 00", b"010C", b"010D"):
        adapter.write(command + b"\r")
        reply = adapter.read_until(timeout_ms=250)
        print(f"{adapter.now_ms:4} ms  {command!r}  {reply!r}")
        if reply.startswith(b"SEARCHING...") and not reply.endswith(b">"):
            rest = adapter.read_until(timeout_ms=1000)
            print(f"{adapter.now_ms:4} ms  continued  {rest!r}")
        elif not reply:
            print("         timed out")
    assert adapter.complete


if __name__ == "__main__":
    main()
