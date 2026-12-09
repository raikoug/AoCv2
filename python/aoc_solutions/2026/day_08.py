from __future__ import annotations

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput


def solve_1(puzzle_input: str) -> str:
    debug = 0
    if debug : puzzle_input = """Seed: abcde
Password start: 60
Password length: 8
"""
    lines = puzzle_input.splitlines()
    seed = lines[0].split(" ")[-1]
    start = int(lines[1].split()[-1]) - 1
    password_length = int(lines[2].split()[-1])

    stop = start + password_length

    source = seed
    step = 1

    while len(source) < stop:
        offset = step - 1
        source += source[offset:offset + step][::-1]
        step += 1

    return source[start:stop]

from math import isqrt

def get_step(index: int, seed_length: int) -> int:
    if index < seed_length:
        return 0

    return (isqrt(1 + 8 * (index - seed_length)) + 1) // 2

def get_previous_index(index: int, step: int, seed_length: int) -> int:

    previous_length = seed_length + step * (step - 1) // 2

    offset = index - previous_length

    first_copied = step - 1
    last_copied = first_copied + step - 1

    return last_copied - offset

def get_char(seed: str, index: int) -> str:
    seed_length = len(seed)

    while index >= seed_length:
        step = get_step(index, seed_length)
        index = get_previous_index(index, step, seed_length)

    return seed[index]

def solve_2(puzzle_input: str) -> str:
    debug = 0
    if debug : puzzle_input = """Seed: abcde
Password start: 60
Password length: 8
"""
    lines = puzzle_input.splitlines()
    seed = lines[0].split(" ")[-1]
    start = (int(lines[1].split()[-1]) - 1) + 100000000000000
    password_length = int(lines[2].split()[-1])

    res = "".join([get_char(seed,i) for i in range(start,start+password_length)])
    return res


if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
