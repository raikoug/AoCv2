from __future__ import annotations
from functools import lru_cache
from enum import IntEnum

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput

order = "roygbvroygbv"

class P(IntEnum):
    red    = (6, "r")
    violet = (5, "v")
    blue   = (4, "b")
    green  = (3, "g")
    yellow = (2, "y")
    orange = (1, "o")

    char: str

    def __new__(cls, value: int, char: str):
        obj = int.__new__(cls, value)
        obj._value_ = value
        obj.char = char
        return obj

    def __str__(self):
        return self.char

    def __repr__(self):
        return self.char

MAP = {
    "r": P.red,
    "v": P.violet,
    "b": P.blue,
    "g": P.green,
    "y": P.yellow,
    "o": P.orange,
}

@lru_cache
def find_cost(start_c: str, end_c: str, O: str = order) -> int:
    if start_c == end_c : return 6
    
    start_index = O.find(start_c)
    end_index = O[start_index+1::].find(end_c) + 1
    #print(f" start_index di {start_c}:{start_index} e di {end_c}:{end_index}")

    return end_index

@lru_cache
def find_cost_P(start_c: P, end_c: P, O: str = order) -> int:
    if start_c.char == end_c.char : return 6
    
    start_index = O.find(start_c.char)
    end_index = O[start_index+1::].find(end_c.char) + 1
    #print(f" start_index di {start_c}:{start_index} e di {end_c}:{end_index}")

    return end_index

def solve_1(puzzle_input: str) -> int:
    path = list(puzzle_input)
    start = "r"
    res = 0
    for end_c in path:
        res += find_cost(start, end_c)
        start = end_c
    return res


def solve_2(puzzle_input: str) -> int:
    path: list[P] = [MAP[c] for c in puzzle_input if c.isalpha()]
    path.sort(reverse=True)
    start = P.red
    res = 0

    for end_c in path:
        res += find_cost_P(start, end_c)
        start = end_c

    return res


if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
