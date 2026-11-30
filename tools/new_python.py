#!/usr/bin/env python3
from __future__ import annotations

import get_day


TEMPLATE = '''from __future__ import annotations

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput


def solve_1(puzzle_input: str) -> int:
    return 0


def solve_2(puzzle_input: str) -> int:
    return 0


if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
'''


def main() -> None:
    args = get_day.parse_args("Crea una soluzione Python per un giorno di Advent of Code.")
    year, day = args.year, args.day
    day_file = get_day.ROOT / "python" / "aoc_solutions" / str(year) / f"day_{day:02d}.py"
    if day_file.exists():
        raise SystemExit(f"Il file {day_file} esiste già.")
    get_day.ensure_day_data(year, day)
    day_file.parent.mkdir(parents=True, exist_ok=True)
    with day_file.open("x", encoding="utf-8") as file:
        file.write(TEMPLATE)
    print(f"[OK] Creato {day_file}")


if __name__ == "__main__":
    main()
