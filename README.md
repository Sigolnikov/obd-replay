# OBD Replay

Test Python OBD-II clients without a car or adapter. Simulate ELM327 replies,
delays and timeouts in your browser, then replay the same requests in Python.

[![Try it live](docs/images/try-it-live.svg)](https://sigolnikov.github.io/obd-replay/)

[Download the offline dashboard](https://github.com/Sigolnikov/obd-replay/releases/latest/download/obd-replay.html) · [Python quick start](#try-the-python-demo) · [Report a problem](https://github.com/Sigolnikov/obd-replay/issues/new/choose)

[![Highway simulation showing 108 km/h and 2,800 RPM after a successful retry. Open the live dashboard.](docs/images/dashboard.png)](https://sigolnikov.github.io/obd-replay/)

## Try the dashboard

[Open the live demo](https://sigolnikov.github.io/obd-replay/) and click **Run test**.
No installation is needed. All readings are invented and the dashboard never
connects to a vehicle.

1. **Missing RPM** is selected by default. Watch the engine speed go blank
   when the first request times out, then return on the retry.
2. Select **Connection lost** and run it again. Only speed arrives.
   Switch to **Normal replies** to see all four readings return.
3. Choose **Save scenario** to download the requests and replies as JSON.
   For example, **Missing RPM** saves `obd-skip.json`.

<details>
<summary>See what happens during an 850 ms delay</summary>

Select **Slow response**, click **Run test** and expand **See the messages
behind the gauges**. The adapter sends `SEARCHING...` immediately. The speed
reply arrives 850 simulated milliseconds later, without a second request.

![The message log shows a single speed request at 0 ms and its reply at 850 ms.](docs/images/slow-response.png)

</details>

To work offline, open the downloaded **obd-replay.html** or the source file
`dashboard/obd-replay.html` in a browser with JavaScript enabled.

The dashboard runs on its own. You can replay the same data in Python
after installing the wheel. From the folder containing the saved file, run
`python -m obd_replay run obd-skip.json`. The dashboard slows down the
display so you can follow each step. The transcript keeps the simulated timing.

## Try the Python demo

Use Python 3.10 or later. The core library has no runtime dependencies.
Its virtual clock lets you test an 850 ms delay without waiting 850 ms.

**From the source folder**, run this without installing anything.

~~~sh
python -m obd_replay run
~~~

**From a downloaded wheel**, open a terminal in the download folder with
a virtual environment active. See the [release notes](CHANGELOG.md) for
checksum instructions. Install the wheel and run the same demo.

~~~sh
python -m pip install --no-index ./obd_replay-0.1.0-py3-none-any.whl
python -m obd_replay run
~~~

The demo sends four requests. All replies are invented.

| Virtual time | Request | What to look for |
| ---: | --- | --- |
| 0 ms | ATZ | The adapter resets and identifies itself. |
| 850 ms | 0100 | A search message precedes the supported PIDs. |
| 1850 ms | 010C | The RPM request intentionally times out. |
| 1870 ms | 010D | The speed reply includes extra spaces and a tab. |

If you see the speed reply after the timeout, the demo worked.

## Help test OBD Replay

Does your client see a reply this simulator can't reproduce? Open an issue
with a short, invented example. Tell us which command you sent, how long
you waited, and what you expected to read. A few lines are enough.

Please keep vehicle logs, VINs and device identifiers private. The
[contributing guide](CONTRIBUTING.md) explains how to report a problem
or suggest a change.

## Read a late reply in Python

Run this from the source folder or after installing the package. From a
source checkout, you can also install with `python -m pip install .`.

~~~python
from obd_replay import Replay

port = Replay.demo()
port.write(b"ATZ\r")
reset = port.read_until()
assert reset.endswith(b">")

port.write(b"01 00\r")
first = port.read_until(timeout_ms=250)
assert first == b"SEARCHING...\r"
assert port.response_pending

# Read the remaining 600 ms of the same request.
rest = port.read_until(timeout_ms=600)
assert rest == b"41 00 BE 3E B8 13\r\r>"
assert port.now_ms == 850
~~~

A late reply blocks the next write. Keep reading until `response_pending`
is false. For an example that handles all four requests with shorter read
budgets, run `python -m examples.replay` from the source folder.

## Test a retry after silence

Save this as `session.json` in UTF-8. Each step describes one command.
Each chunk gives a delay in milliseconds and the ASCII bytes to return.
The first delay starts at the write. Later delays start at the previous chunk.

~~~json
[
  {"command": "010D", "chunks": []},
  {"command": "010D", "chunks": [[10, "41 0D 2A\r"], [5, ">"]]}
]
~~~

An empty chunk list schedules no reply, so a client can resend the command
after its timeout. On the retry, the data arrives after 10 ms and the
`>` prompt follows 5 ms later.

~~~sh
python -m obd_replay check session.json
python -m obd_replay run session.json
~~~

In Python, load the same file with `Replay.from_file("session.json")` or
pass a list of steps directly to `Replay(...)`.

## Command-line behavior

After installation, `obd-replay` also works in place of `python -m obd_replay`.
Omit the path to use the built-in demo. Both commands require at least one
step. Repeated commands are fine. Duplicate keys in a JSON object are rejected.

- `check` validates the script structure without playing it.
- `run` sends each command and reads once through the first prompt. The
  default budget is 1000 ms per command. Use `--timeout-ms 250` to see the
  demo stop during the search. Use the Python API to resume a partial read.
- `run --strict` also treats silence as a failure. The built-in demo will
  stop at the RPM request in this mode.

| Exit code | Meaning |
| --- | --- |
| 0 | Validation or playback succeeded. Intentional silence is allowed by default. |
| 1 | A reply lacked a prompt, bytes remained unread, or strict mode encountered silence. |
| 2 | Invalid arguments, unreadable file or invalid transcript. |

## Python API and limits

- `write(data)` accepts one command as bytes ending in CR or CRLF and
  returns its byte count. Matching ignores ASCII case, spaces and tabs.
  A mismatch raises `UnexpectedCommand` without consuming a step. A write
  while data is pending raises `RuntimeError`.
- `read_until(marker=b">", timeout_ms=1000)` returns bytes through the
  first marker. Extra bytes remain buffered. Markers can span chunks within
  one read. Each new read starts a fresh search.
- `read(size=1, timeout_ms=1000)` waits for the requested byte count or
  returns what arrived by the deadline. Both read methods include bytes
  arriving exactly at the deadline. A zero timeout polls immediately.
- `now_ms` is elapsed virtual time. `in_waiting` counts ready bytes.
  `response_pending` includes future bytes. `next_command` shows the next
  normalized request or None. `complete` means all commands matched and
  all scripted bytes were consumed.
- The script supplies every echo, prompt and line ending. The simulator
  supports explicit commands only. A bare CR cannot repeat the last command.
  It does not open serial ports, track AT settings, decode PIDs or implement
  the full pySerial API.

## Optional python-OBD example

This example installs [python-OBD 0.7.3](https://github.com/brendan-w/python-OBD/blob/v0.7.3/LICENSE)
separately under the GNU GPL. OBD Replay itself uses the MIT license and
runs without python-OBD.

From the source folder, use a Python 3.12 virtual environment.

~~~sh
python -m pip install -r integration/requirements.txt
python -m examples.python_obd
python -m unittest discover -s integration -v
~~~

The [example](examples/python_obd.py) substitutes an in-memory port for the
serial factory during one synchronous session. Run it in its own process
because the patch temporarily affects other users of that factory. It uses
python-OBD 0.7.3 with protocol 6, fixed baud and fast mode disabled. The
client performs its own reset sleep. No device is opened.

Expected output is `(1726.0, True, 42.0, 50)`. The client reads 1726 RPM,
gets no speed data, then reads 42 km/h on retry. The [script](examples/python_obd.json)
takes 50 virtual milliseconds and ends with a silent reset.

[Roadmap](ROADMAP.md) | [Contributing](CONTRIBUTING.md) |
[Maintainer guide](MAINTAINING.md) | [MIT license](LICENSE)
