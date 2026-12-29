# Contributing

Run `python -m unittest discover -s tests -v` from the checkout. The core suite
uses only the standard library. See the README for the optional client test.

## Report a problem

Provide the Python version, operating system, package version, smallest
synthetic JSON transcript, commands sent, read sizes, timeout budgets and
expected versus actual bytes and virtual times. Show control characters as
escapes. Please omit vehicle captures, VINs, account details, paths containing
usernames and adapter identifiers. Invent replacement data from scratch.

For dashboard issues, include your browser version, selected scenario,
gauge settings and the steps that produced the problem. If the exported
file is involved, include only the invented requests and replies.

## Submit a change

Include a test that demonstrates the issue before the fix. For timing changes,
cover the exact deadline and one millisecond before it. For streaming changes,
split a reply at the affected boundary. Preserve unread bytes. Update examples
when the public API changes. Keep optional client dependencies out of the core.

Use `python -m pip install build` and `python tools/verify_dist.py` to check the
source distribution and installed wheel. Building may download build tools.
The verification script uses a temporary environment and publishes nothing.
