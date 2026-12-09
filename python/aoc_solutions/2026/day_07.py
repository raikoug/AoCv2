from __future__ import annotations

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput
from dataclasses import dataclass
from fractions import Fraction
from typing import TypeAlias

@dataclass
class Mov:
    row: int
    col: int

@dataclass
class Point:
    row: int
    col: int

    def __add__(self, other) -> Point:
        if isinstance(other,Mov):
            return Point(self.row + other.row, self.col + other.col)

        return Point(0,0)

    def __sub__(self, other) -> Point:
        if isinstance(other,Mov):
            return Point(self.row - other.row, self.col - other.col)

        return Point(0,0)

    def __repr__(self) -> str:
        return f"{self.row},{self.col}"
    def __str__(self) -> str:
        return self.__repr__()

def between(A: Point, B: Point) -> Point:
    return Point((A.row+B.row)//2, (A.col + B.col)//2)

def solve_1(puzzle_input: str) -> Point:
    debug = 0
    if debug : puzzle_input = """A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B"""

    Map : dict[str,Point] = dict()

    row: int
    col: int
    lines = puzzle_input.splitlines()
    while lines:
        line = lines.pop(0)
        if "between" in line:
            who,__is,__between,pointA,__and,pointB = line.split(" ")
            if pointA in Map and pointB in Map:
                Map[who] = between(Map[pointA], Map[pointB])
            else:
                #print(f"Between: Al prossimo giro magari XD: {line}")
                lines.append(line)

        elif "from" in line:
            who,__is,rowcol,__from,whom = line.split(" ")
            row,col = [int(a) for a in rowcol.split(",")]
            if whom in Map:
                Map[who] = Map[whom] + Mov(row,col)
            else:
                #print(f"From: Al prossimo giro magari XD: {line}")
                lines.append(line)
        else:
            who,__is,__at,rowcol = line.split(" ")
            row,col = [int(a) for a in rowcol.split(",")]
            Map[who] = Point(row,col)

        if "SHOVEL" in Map:
            break
    return Map["SHOVEL"]


def reverse_between(BtwnP: Point, Known: Point) -> Point:
    # if BtwnP is between X and Known we had:
    # BtwnP.row = (X.row+Known.Row)//2
    #    2 * BtwnP.row = X.row + Known.row
    #    (2 * Btwn.row) - Known.row = X.row
    # same for col:
    return Point( (2*BtwnP.row) - Known.row, 
                  (2*BtwnP.col) - Known.col)


@dataclass
class Equation:
    coefficients: dict[str, int]
    row: int = 0
    col: int = 0

class Matrix(list[list[Fraction]]):

    def swap_rows(self, row1: int, row2: int) -> None:
        self[row1], self[row2] = self[row2], self[row1]

    def scale_row(self, row: int, k: Fraction) -> None:
        if k != 0:
            self[row] = [value*k for value in self[row]]
        else:
            print("Operation is not permitted, nothing changed")

    def add_rows(self, row1: int, row2: int, k: Fraction) -> None:
        # we change row2 in row2+(k * row1)
        self[row2] = [
            v2 + (k*v1) 
            for v1, v2 in zip(self[row1], self[row2], strict=True)
            ]

    def reduce(self, augmented_cols: int = 2) -> None:
        if not self:
            return

        n_rows: int = len(self)
        n_cols: int = len(self[0]) - augmented_cols

        pivot_row: int = 0

        for pivot_col in range(n_cols):

            if pivot_row >= n_rows:
                break

            # Find a valid pivot
            pivot_found: bool = False

            for j in range(pivot_row, n_rows):
                if self[j][pivot_col] != 0:
                    self.swap_rows(pivot_row, j)
                    pivot_found = True
                    break

            if not pivot_found:
                continue

            # Normalize the pivot to 1
            pivot_value: Fraction = self[pivot_row][pivot_col]
            scale: Fraction = 1 / pivot_value

            self.scale_row(pivot_row, scale)

            # Eliminate every other value in the pivot column
            for j, row in enumerate(self):

                if j == pivot_row or row[pivot_col] == 0:
                    continue

                k: Fraction = -row[pivot_col]

                self.add_rows(pivot_row, j, k)

            # Move to the next available row
            pivot_row += 1




def solve_2(puzzle_input: str) -> str:
    lines = puzzle_input.splitlines()
    equations: list[Equation] = list()

    points : list[str] = list()
    indexes: dict[str, int] = dict()
    index = 0


    while lines:
        line = lines.pop(0)
        if "between" in line:
            who,__is,__between,pointA,__and,pointB = line.split(" ")
            # who = (pointA + pointB) / 2
            # 2 * who = pointA + pointB
            # 2who - pointA - pointB = 0
            # who=2, pointA=-1, pointB=-1
            equations.append(
                Equation(
                    {who:2, pointA: -1, pointB:-1}, 0, 0 
                    ) )
            if who not in points: 
                points.append(who)
                indexes[who] = index
                index += 1
            if pointA not in points: 
                points.append(pointA)
                indexes[pointA] = index
                index += 1
            if pointB not in points: 
                points.append(pointB)
                indexes[pointB] = index
                index += 1
            
           
        elif "from" in line:
            who,__is,rowcol,__from,whom = line.split(" ")
            row,col = [int(a) for a in rowcol.split(",")]

            # who = whom + (row,col)
            # who - whom = (row,col)
            # who = 1, whom = -1
            equations.append(
                Equation(
                    {who:1, whom:-1}, row, col
                )
            )


            if who not in points: 
                points.append(who)
                indexes[who] = index
                index += 1
            if whom not in points: 
                points.append(whom)
                indexes[whom] = index
                index += 1
            
        else:
            who,__is,__at,rowcol = line.split(" ")
            row,col = [int(a) for a in rowcol.split(",")]
            equations.append(
                Equation(
                    {who: 1}, row,col
                )
            )
            if who not in points: 
                points.append(who)
                indexes[who] = index
                index += 1


    matrix: Matrix = Matrix()
    
    for eq in equations:
        row = [Fraction(0)] * (len(points) + 2)
        for k,v in eq.coefficients.items():
            row[indexes[k]] = Fraction(v)
            row[-2] = Fraction(eq.row)
            row[-1] = Fraction(eq.col)
        matrix.append(row)

    matrix.reduce()

    x_col: int = indexes["X"]
    for row in matrix:
        if row[x_col] == 1:
            return f"{row[-2]},{row[-1]}"

    return "NO"

    

if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
