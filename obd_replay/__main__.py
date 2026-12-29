"""Validate or inspect a transcript without opening a serial device."""

import argparse
import sys

from . import Replay


def main(argv=None):
    parser = argparse.ArgumentParser(prog="obd-replay", description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("check", "run"))
    parser.add_argument("path", nargs="?", help="JSON file (default: packaged demo)")
    parser.add_argument("--timeout-ms", type=int,
                        help="run only: read budget per command, default 1000")
    parser.add_argument("--strict", action="store_true",
                        help="run only: also fail on intentional silence")
    args = parser.parse_intermixed_args(argv)
    if args.action == "check" and (args.strict or args.timeout_ms is not None):
        parser.error("--strict and --timeout-ms require run")
    if args.timeout_ms is None:
        args.timeout_ms = 1000
    if args.timeout_ms < 0:
        parser.error("timeout must be nonnegative")
    try:
        replay = Replay.demo() if args.path is None else Replay.from_file(args.path)
    except OSError as error:
        parser.error(str(error))
    except (ValueError, RecursionError) as error:
        parser.error(f"{args.path or 'demo'}: {error}")
    if replay.complete:
        parser.error("empty transcript: provide at least one command")
    if args.action == "check":
        print("Valid transcript")
        return 0
    while (command := replay.next_command) is not None:
        replay.write(command + b"\r")
        reply = replay.read_until(timeout_ms=args.timeout_ms)
        status = "prompt" if reply.endswith(b">") else "timeout"
        print(f"{replay.now_ms:6} ms  {command!r}  {status}  {reply!r}", flush=True)
        if replay.response_pending:
            if status == "prompt":
                print("Unread bytes after the prompt. Check the script or use "
                      "the Python API for multiple reads.", file=sys.stderr)
            else:
                print("Unread bytes scheduled after the deadline. Increase "
                      "--timeout-ms or continue reading in Python.", file=sys.stderr)
            return 1
        if status == "timeout" and (reply or args.strict):
            print(f"No prompt for {command!r} within {args.timeout_ms} ms.", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
