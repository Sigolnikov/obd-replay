# OBD Replay roadmap

## 0.1.0

- Explore five offline dashboard scenarios and export them for Python replay.
- Replay synthetic ELM327 replies with deterministic timing.
- Check and run JSON transcripts from the command line.
- Demonstrate a complete offline session with python-OBD 0.7.3.

## Feedback wanted

- Which command sequences or response formats would help test your client?
- Can a short, invented transcript reproduce a parsing or timeout problem?
- Which serial operations does your test suite need beyond the current API?

Please follow [the reporting guide](CONTRIBUTING.md) and use only invented
data. Keep real vehicle logs and identifiers private. Future changes will
depend on reproducible examples and compatibility with the current API.
