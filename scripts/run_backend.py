#!/usr/bin/env python3

from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
VENV = ROOT / ".venv"


def virtualenv_python() -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def run(command: list[str], *, cwd: Path) -> None:
    subprocess.run(command, cwd=cwd, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create the Cyc.ly Python environment, install backend dependencies, and start FastAPI.",
    )
    parser.add_argument(
        "--skip-install",
        action="store_true",
        help="Start the backend without installing backend/requirements.txt.",
    )
    args = parser.parse_args()

    python = virtualenv_python()
    if not python.exists():
        print(f"Creating virtual environment at {VENV}...")
        run([sys.executable, "-m", "venv", str(VENV)], cwd=ROOT)

    if not args.skip_install:
        print("Installing backend dependencies...")
        run(
            [str(python), "-m", "pip", "install", "-r", str(BACKEND / "requirements.txt")],
            cwd=ROOT,
        )

    print("Starting Cyc.ly backend at http://127.0.0.1:8000")
    print("Health check: http://127.0.0.1:8000/health")
    print("API docs: http://127.0.0.1:8000/docs")

    try:
        run(
            [
                str(python),
                "-m",
                "uvicorn",
                "app.main:app",
                "--reload",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
            ],
            cwd=BACKEND,
        )
    except KeyboardInterrupt:
        print("\nCyc.ly backend stopped.")
    except subprocess.CalledProcessError as error:
        print(f"Backend exited with status {error.returncode}.", file=sys.stderr)
        return error.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
