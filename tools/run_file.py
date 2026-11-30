"""Esegue il file aperto nel workspace di VS Code."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    path = parser.parse_args().file.resolve()
    if not path.is_file() or not path.is_relative_to(ROOT):
        parser.error("Apri e salva un file del repository prima di avviare il task.")

    relative_path = path.relative_to(ROOT).as_posix()
    if path.suffix == ".py":
        command = [sys.executable, str(path)]
    elif re.fullmatch(r"nim/aoc_solutions/\d{4}/day_\d{2}\.nim", relative_path):
        command = ["nim", "c", "-r", str(path)]
    else:
        rust_day = re.fullmatch(r"rust/crates/(y\d{4})/src/bin/(day_\d{2})\.rs", relative_path)
        if rust_day is None:
            parser.error("Apri un file Python o una soluzione del giorno Nim o Rust.")
        package, binary = rust_day.groups()
        command = [
            "cargo", "run", "--manifest-path", str(ROOT / "rust" / "Cargo.toml"),
            "-p", package, "--bin", binary,
        ]

    try:
        return subprocess.call(command, cwd=ROOT)
    except FileNotFoundError:
        parser.exit(1, f"Comando {command[0]} assente dal PATH di VS Code.\n")


if __name__ == "__main__":
    raise SystemExit(main())
