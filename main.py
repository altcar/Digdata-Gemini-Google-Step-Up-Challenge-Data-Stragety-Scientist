from __future__ import annotations

import subprocess
import sys


def main() -> None:
    # Convenience entrypoint: generates figures + slides from the CSVs.
    cmd = [sys.executable, "analysis_and_slides.py"]
    raise SystemExit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
