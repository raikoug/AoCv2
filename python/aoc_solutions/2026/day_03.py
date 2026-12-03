from __future__ import annotations

from pathlib import Path
import sys
from dataclasses import dataclass 

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput

@dataclass
class Point():
    x: int
    y: int

    def __hash__(self):
        return self.x + 141 * self.y


@dataclass
class Square():
    a: Point
    b: Point
    c: Point
    d: Point

    def __hash__(self):
        return self.a.__hash__() * self.b.__hash__() * self.c.__hash__() * self.d.__hash__()
        

def solve_1(puzzle_input: str) -> int:
    squares = set()

    squares.add(Square(Point(1,1), Point(1,2),Point(2,1), Point(2,2)))


def solve_2(puzzle_input: str) -> int:
    return 0


if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
