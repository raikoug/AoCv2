#!/usr/bin/env python3
from __future__ import annotations

import get_day


SOLUTIONS_ROOT = get_day.ROOT / "nim" / "aoc_solutions"


def day_template(year: int, day: int) -> str:
    return f"""import ../../aoclib/aoc_input

const
  Year* = {year}
  Day*  = {day}

proc part1*(input: string): string =
  ""

proc part2*(input: string): string =
  ""

when isMainModule:
  let input = readInput(Year, Day)
  echo "Part 1: ", part1(input)
  echo "Part 2: ", part2(input)
"""


def create_day(year: int, day: int) -> None:
    year_dir = SOLUTIONS_ROOT / str(year)
    year_dir.mkdir(parents=True, exist_ok=True)

    day_filename = f"day_{day:02}.nim"
    day_path = year_dir / day_filename

    if day_path.exists():
        raise SystemExit(f"Refusing to overwrite existing file: {day_path}")

    with day_path.open("x", encoding="utf-8") as file:
        file.write(day_template(year, day))
    print(f"[new_nim] Created {day_path.relative_to(get_day.ROOT)}")


def main() -> None:
    args = get_day.parse_args("Crea una soluzione Nim per un giorno di Advent of Code.")
    year, day = args.year, args.day
    day_path = SOLUTIONS_ROOT / str(year) / f"day_{day:02d}.nim"
    if day_path.exists():
        raise SystemExit(f"Il file {day_path} esiste già.")
    get_day.ensure_day_data(year, day)
    create_day(year, day)


if __name__ == "__main__":
    main()
