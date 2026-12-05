from __future__ import annotations

from pathlib import Path
import sys



PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput
import json

import operator
from collections.abc import Callable
from functools import partial
from itertools import permutations,product
from collections import deque

def to(reg: int, src: int, dst: int) -> int:
    src_s = str(src)
    dst_s = str(dst)

    return int(str(reg).replace(src_s, dst_s))
 

def bksp(reg: int) -> int:
    return int(str(reg)[:-1] or "0")

def num(reg: int, num: int) -> int:
    
    return reg*10 + num

def octal(reg: int) -> int:
    return int(format(reg, "o"))

type Operation = Callable[[int], int]

OPERATORS: dict[str, Operation] = {
    "*9": partial(operator.mul, 9),
    "*7": partial(operator.mul, 7),
    "/3": lambda reg: operator.floordiv(reg, 3),
    "1->9": partial(to, src=1, dst=9),
    "0->5": partial(to, src=0, dst=5),
    "oct": octal,
    "9": partial(num, num=9),
    "bksp": bksp,
    "4": partial(num, num=4),
}

def execute(reg: int, commands: tuple[Operation, ...]) -> int:

    for command in commands:
        reg = command(reg)

    return reg

def execute_2(reg: int, commands: tuple[Operation, ...]) -> int:

    for command in commands:
        reg = command(reg)

    return reg

def solve_1(puzzle_input: str) -> int:
    commands = puzzle_input.strip() \
            .replace("[", "").replace("]", "")  \
            .split(" ")


    print(len(commands), commands)
    # possible_commands = [
    #     p
    #     for length in range(1, 4)
    #     for p in product(commands, repeat=length)
    #     ]
    possible_commands: list[tuple[Operation, ...]] = [
        sequence
        for length in range(1, 4)
        for sequence in product(OPERATORS.values(), repeat=length)
    ]
 
    results: set[int] = set()

    for pc in possible_commands:
        results.add(execute(0,pc))

    return sum(results)


def solve_2(puzzle_input: str) -> int:

    visited: set[int] = {0}
    queue: deque[int] = deque([0])
    operations = ['oct', '1->9', '9', '/3', '0->5', '*9', 'bksp', '*7', '4']

    while queue:
        current = queue.pop()
        for operation in OPERATORS.values():
            candidate = operation(current)
            if candidate > 9999:
                continue
            if candidate in visited:
                continue

            visited.add(candidate)
            queue.append(candidate)

    print(f"Reachable states: {len(visited)}/10000")
    print(f"Unreachable states: {10000 - len(visited)}")
    print(f"Coverage: {len(visited) / 10000:.2%}")

    return sum(visited)


if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
