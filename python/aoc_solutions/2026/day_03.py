from __future__ import annotations

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput

from dataclasses import dataclass, field
from collections import defaultdict
from itertools import combinations


@dataclass(frozen=True, slots=True)
class Point:
    row: int
    col: int


class Matrix:
    def __init__(self, puzzle_input: str) -> None:
        self.grid: list[list[bool]] = [
            [c == "#" for c in line]
            for line in puzzle_input.splitlines()
        ]

        self.height: int = len(self.grid)
        self.width: int = len(self.grid[0])

        self.points: set[Point] = set()
        self.rows: defaultdict[int, set[Point]] = defaultdict(set)
        self.cols: defaultdict[int, set[Point]] = defaultdict(set)

        for row, line in enumerate(self.grid):
            for col, is_tree in enumerate(line):
                if is_tree:
                    p = Point(row, col)

                    self.points.add(p)
                    self.rows[row].add(p)
                    self.cols[col].add(p)

    def is_tree(self, row: int, col: int) -> bool:
        return (
            0 <= row < self.height
            and 0 <= col < self.width
            and self.grid[row][col]
        )

@dataclass(frozen=True, slots=True)
class Square:
    a: Point
    b: Point
    c: Point
    d: Point

    @property
    def vertices(self) -> frozenset[Point]:
        return frozenset((self.a, self.b, self.c, self.d))

    def __hash__(self) -> int:
        return hash(self.vertices)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Square):
            return NotImplemented

        return self.vertices == other.vertices


def solve_1(matrix: Matrix) -> int:
    res: int = 0

    for p in matrix.points:
        for cp in matrix.cols[p.col]:

            if cp.row <= p.row:
                continue

            distance = cp.row - p.row
            target_col = p.col + distance

            if (
                matrix.is_tree(p.row, target_col)
                and matrix.is_tree(cp.row, target_col)
            ):
                res += 1

    return res


def solve_2(matrix: Matrix) -> int:
    res: int = 0

    for a, b in combinations(matrix.points, 2):
        # Vettore AB
        dr = b.row - a.row
        dc = b.col - a.col
        # Scarto geometrico preliminare
        if abs(dr) + abs(dc) >= min(matrix.height, matrix.width):
            continue
        # Rotazioni di +90° e -90°
        for vr, vc in [(dc, -dr), (-dc, dr)]:

            # Coordinate dei due vertici attesi
            c_row = a.row + vr
            c_col = a.col + vc

            d_row = b.row + vr
            d_col = b.col + vc

            # Verifica dei limiti e presenza degli alberi
            if (
                matrix.is_tree(c_row, c_col)
                and matrix.is_tree(d_row, d_col)
            ):
                res += 1
    return res//4


if __name__ == "__main__":
    matrix = Matrix(GetInput().input)

    print(f"Part 1: {solve_1(matrix)}")
    print(f"Part 2: {solve_2(matrix)}")
