# Maintaining OBD Replay

## Local record

2026-12-28 | Interactive dashboard

- Added a standalone browser dashboard and included the same HTML file
  in the source archive. The wheel remains Python-only.
- Tested the five scenarios in Chrome on Windows, including JSON downloads,
  keyboard input, emulated touch and widths from 320 to 1280 pixels.
  Checked the five exported scenarios and a maximum-value case with the
  installed Python library.
- Ran all 20 core tests on Windows Python 3.10 through 3.14 and the
  python-OBD compatibility test on 3.12. Hosted CI remains unverified.

2026-12-27 | Pre-release review

- Added regression checks for truncated replies, ambiguous JSON, empty CLI
  inputs, UTF-8 byte order marks and command-line diagnostics. A missing
  prompt after data now fails playback. Intentional silence remains valid
  unless strict mode is enabled.
- Separated wheel and source instructions. Package verification now runs
  the README retry example against the installed command-line tool.

2026-12-27 | 0.1.0 local verification

- Repeated the 12 core tests and demo on Windows Python 3.10 through 3.14
  and the python-OBD integration on 3.12. All passed.
- Built the wheel from the source distribution. Verified the installed CLI,
  demo and tests in an isolated environment. Both files passed strict Twine
  metadata checks. These results cover local testing only.

2026-12-27 | Unreleased 0.1.0.dev1

- Added fixed-size reads, readiness inspection and CLI validation and playback.
  Corrected a mismatch where writes accepted tabs but fixture commands did not.
- Ran python-OBD 0.7.3 on Python 3.12.10 with an in-memory serial port. Initial
  attempts exposed missing 0600 and 0900 discovery requests in our script.
  Added both responses. The client decoded 1726 RPM, a null speed, then
  42 km/h on retry. This is a local compatibility test, not downstream adoption.
- All 12 core tests and the example passed on Windows with Python 3.10.22,
  3.11.18, 3.12.10, 3.13.18 and 3.14.11. Verified the source-to-wheel build,
  installed CLI, bundled demo and 12 tests in a clean Python 3.12 environment.
  These results cover Windows only.

2026-12-27 | Unreleased 0.1.0.dev0

- Implemented ordered byte replay and a virtual clock. Wrote the synthetic
  transcript from scratch. No hardware, private logs or sibling project files
  were used.
- Fixed a Windows source-encoding failure in the malformed fixture test by
  using a Unicode escape. Six unittest cases passed on Windows with Python
  3.12.10. The example finished at 1120 simulated ms.
- Built a wheel, installed it into a fresh temporary directory, and verified
  that the packaged demo loads and replies to ATZ outside the checkout.
  Python 3.10 and 3.11 were tested later for dev1.

## Handling changes

1. Ask for the Python version, expected bytes, observed bytes and the smallest
   synthetic sequence that reproduces the problem. Never solicit raw captures,
   VINs, device IDs, location data or proprietary logs.
2. Reproduce the issue with a failing unittest. Distinguish client parsing
   mistakes from scheduling errors by checking the virtual time and raw bytes.
3. Review command order, exact deadline behavior, leftover bytes and backwards
   compatibility. Run the README commands and test the minimum Python version
   before release. Rebuild with `python -m pip wheel . --no-deps -w dist`
   and smoke-test the installed wheel away from the source tree.
4. Record actual changes, test environments and limitations here. Link genuine
   reports, reviews and releases when available. Keep development versions
   distinct from releases. Obtain owner approval before any public action.

## Check the dashboard

Open `dashboard/obd-replay.html` in a browser with the network disconnected.
Run all five scenarios. For **Missing RPM**, select **City**, save the
scenario and run `python -m obd_replay run obd-skip.json` with the installed
wheel from the download folder. Expect a timeout at 1020 simulated ms,
a retry at 1040 ms and the last reply at 1080 ms. Check that the release
copy works on its own and that no separate assets are needed.

## Prepare a release locally

Start from a clean checkout. Use a fresh output directory for each build.
The verification tool only copies the exact files it tested. Keep older builds
out of the upload selection.

~~~sh
python -m pip install build twine
python tools/verify_dist.py --output dist/verified
python -m twine check --strict dist/verified/obd_replay-0.1.0.tar.gz dist/verified/obd_replay-0.1.0-py3-none-any.whl
~~~

Compare all three downloads against SHA256SUMS. On Linux, run
`sha256sum --check SHA256SUMS` from the asset directory. On Windows, run
`Get-FileHash *.whl,*.tar.gz,*.html -Algorithm SHA256` there and compare each digest.
Record the commit and test results. Review the release notes before publishing.
