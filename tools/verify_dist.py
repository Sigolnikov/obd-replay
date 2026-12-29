"""Build from source, then test the wheel in a clean environment."""

import argparse
import hashlib
import os
import re
import shutil
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import venv
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def verify(output=None):
    if output is not None and output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        dist = work / "artifacts"
        subprocess.run([sys.executable, "-m", "build", "--outdir", str(dist)],
                       cwd=ROOT, check=True)
        wheel, = dist.glob("*.whl")
        source, = dist.glob("*.tar.gz")
        # Ship the exact same standalone page in the source archive and release.
        dashboard = ROOT / "dashboard" / "obd-replay.html"
        with tarfile.open(source, "r:gz") as archive:
            page, = (entry for entry in archive if entry.isfile()
                     and entry.name.partition("/")[2] == "dashboard/obd-replay.html")
            if archive.extractfile(page).read() != dashboard.read_bytes():
                raise ValueError("The archived dashboard differs from the checkout")
        with ZipFile(wheel) as archive:
            files = {name for name in archive.namelist() if ".dist-info/" not in name}
            expected = {"obd_replay/__init__.py", "obd_replay/__main__.py",
                        "obd_replay/demo.json"}
            if files != expected:
                raise ValueError(f"Review wheel contents: {files ^ expected}")
        env = work / "env"
        venv.create(env, with_pip=True)
        scripts = env / ("Scripts" if os.name == "nt" else "bin")
        python = scripts / ("python.exe" if os.name == "nt" else "python")
        cli = scripts / ("obd-replay.exe" if os.name == "nt" else "obd-replay")
        clean = dict(os.environ)
        clean.pop("PYTHONPATH", None)

        def run(*args):
            subprocess.run(args, cwd=work, env=clean, check=True)

        run(python, "-m", "pip", "install", "--no-index", "--no-deps", wheel)
        run(cli, "check")
        run(cli, "run")
        run(python, "-I", "-m", "obd_replay", "run")
        # Exercise the documented retry transcript outside the checkout.
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        transcript, = re.findall(r"~~~json\n(.*?)\n~~~", readme, re.DOTALL)
        (work / "session.json").write_text(transcript, encoding="utf-8")
        run(cli, "check", "session.json")
        run(cli, "run", "session.json")
        run(python, "-I", "-m", "unittest", "discover", "-s", ROOT / "tests")
        if output is not None:
            output.mkdir(parents=True)
            lines = []
            for artifact in (source, wheel, dashboard):
                digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
                lines.append(f"{digest}  {artifact.name}\n")
                shutil.copyfile(artifact, output / artifact.name)
            (output / "SHA256SUMS").write_bytes("".join(lines).encode("ascii"))
        print(f"Verified {source.name} -> {wheel.name} and {dashboard.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="new directory for verified assets")
    verify(parser.parse_args().output)
