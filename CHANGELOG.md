# OBD Replay 0.1.0

Test ELM327 client behavior offline with synthetic JSON transcripts. The
virtual clock lets a test exercise a delayed search, a silent request and a
successful retry without waiting for a real adapter.

## Try the release

For the interactive demo, download **obd-replay.html** and open it in a
browser with JavaScript enabled. Choose **Missing RPM** and click **Run test**
to see a timeout followed by a successful retry. No Python installation is
needed. The source archive includes the same file in `dashboard/`.

The checksums in `SHA256SUMS` cover the dashboard, source archive and wheel.

## Install the Python library

Download the wheel and SHA256SUMS from the same release. Compare the wheel
hash with the corresponding line using Get-FileHash on Windows or sha256sum
on Linux. In a fresh Python 3.10+ virtual environment, run

~~~sh
python -m pip install --no-index ./obd_replay-0.1.0-py3-none-any.whl
python -m obd_replay check
python -m obd_replay run
~~~

Expect four requests. The simulated RPM request times out by design. The
following speed reply arrives at 1870 virtual milliseconds.

## Included

- An offline dashboard with five scenarios, adjustable gauges and JSON export.

- Ordered command matching, partial reads, exact deadlines and buffered replies.
- A bundled demo and a command-line validator for custom transcripts.
- A source archive with tests and an optional python-OBD 0.7.3 example covering
  protocol discovery, 1726 RPM, a missing speed response and a 42 km/h retry.

## Scope

The core has no runtime dependencies. The optional example needs Python 3.12
for the tested setup and installs its own dependencies. Replay provides no
physical serial connection, automatic AT state or full pySerial emulation.
Checksums detect file changes and do not authenticate the publisher.
