from __future__ import annotations

from pathlib import Path
import sys
from typing import Tuple


PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput


def solve_1(puzzle_input: str) -> int:
    numbers : list = [int(i) for i in puzzle_input.splitlines()]
    first: Tuple[int,int] = (0,0)
    second: Tuple[int,int] = (0,0)
    third: Tuple[int,int] = (0,0)

    numbers_unique: set = set(numbers)

    for unique_i in numbers_unique:
        temp = numbers.count(unique_i)

        if temp > first[0]:
            third = second
            second = first
            first = [temp,unique_i]
        elif temp > second[0]:
            third = second
            second = [temp,unique_i]
        elif temp > third[0]:
            third = [temp,unique_i]

    print(f"{first},{second},{third} = {first[1]*second[1]*third[1]}")
    return first[1]*second[1]*third[1]

    


def solve_2(puzzle_input: str) -> int:
    numbers : list = [int(i) for i in puzzle_input.splitlines()]
    first: Tuple[int,int] = (len(numbers),0)
    second: Tuple[int,int] = (len(numbers),0)
    third: Tuple[int,int] = (len(numbers),0)

    numbers_unique: set = set(numbers)

    for unique_i in numbers_unique:
        temp = numbers.count(unique_i)

        if temp < first[0]:
            third = second
            second = first
            first = [temp,unique_i]
        elif temp < second[0]:
            third = second
            second = [temp,unique_i]
        elif temp < third[0]:
            third = [temp,unique_i]

    print(f"{first},{second},{third} = {first[1]*second[1]*third[1]}")
    return first[1]*second[1]*third[1]


if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
