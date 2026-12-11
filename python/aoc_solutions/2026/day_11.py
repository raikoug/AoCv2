from __future__ import annotations

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput
from collections.abc import Callable
from typing import cast
import re
from operator import lt, gt
from collections.abc import Callable
from dataclasses import dataclass

EXAMPLE = """acc = acc + 48 if acc < 460
acc = 1538 - acc
acc = 2109 - acc if acc > 1055
acc = acc + 513
acc = acc + -8 if acc > 1554
acc = 3937 - acc
acc = 4773 - acc if acc > 2385
acc = acc + 1 if acc > 2380
acc = 4765 - acc if acc < 2382
acc = acc + -1 if acc < 2384
acc = 4769 - acc if acc < 2385
acc = acc + -359
"""

@dataclass(frozen=True, slots=True, order=True)
class Interval:
    low: int
    high: int

    @property
    def size(self) -> int:
        return self.high - self.low + 1

    def transform(self, a: int, b: int) -> Interval:
        if a == 1:
            return Interval(self.low + b, self.high + b)

        if a == -1:
            return Interval(b - self.high, b - self.low)

        raise ValueError(f"Unsupported coefficient: {a}")

    def clip(
        self,
        sign: str,
        limit: int,
    ) -> Interval | None:

        low, high = self.low, self.high

        match sign:
            case "<":
                high = min(high, limit - 1)
            case ">":
                low = max(low, limit + 1)
            case "<=":
                high = min(high, limit)
            case ">=":
                low = max(low, limit)
            case _:
                raise ValueError(f"Unknown comparator: {sign}")

        if low > high:
            return None

        return Interval(low, high)

def merge_intervals(
    intervals: list[Interval],
) -> list[Interval]:

    if not intervals:
        return []

    intervals.sort()

    merged: list[Interval] = [intervals[0]]

    for current in intervals[1:]:
        previous = merged[-1]

        if current.low <= previous.high + 1:
            merged[-1] = Interval(
                previous.low,
                max(previous.high, current.high),
            )
        else:
            merged.append(current)

    return merged

comparators: dict[str, Callable[[int, int], bool]] = {
    "<": lt,
    ">": gt,
}

def calculate_bound(puzzle_input: str, target: int = 2026) -> int:
    bound = abs(target)

    for line in puzzle_input.strip().splitlines():
        operation, _, _ = line.partition(" if ")
        constants = re.findall(r"-?\d+", operation)
        bound += sum(abs(int(c)) for c in constants)

    return bound

def compile_calculator(puzzle_input: str) -> Callable[[int], int]:
    source: list[str] = ["def calculator(acc: int) -> int:"]

    for line in puzzle_input.strip().splitlines():
        operation, _, condition = line.strip().partition(" if ")

        if condition:
            source.append(f"    if {condition}:")
            source.append(f"        {operation}")
        else:
            source.append(f"    {operation}")

    source.append("    return acc")

    code = compile("\n".join(source), "<calculator>", "exec")

    namespace: dict[str, object] = {}
    exec(code, namespace)

    return cast(Callable[[int], int], namespace["calculator"])



def solve_1_comp(puzzle_input: str) -> int:
    calculator = compile_calculator(puzzle_input)
    return calculator(2026)


def solve_1(puzzle_input: str) -> int:
    acc = 2026

    for line in puzzle_input.splitlines():
        c = False
        condition: str = ""
        if "if" in line:
            c = True
            operation,condition = line.split(" if ")
            operation = operation.strip()
            condition = condition.strip()
        else:
            operation = line


        if c:
            _,sign,comp = condition.split(" ")
            comp = int (comp)
            if sign == "<":
                if acc >= comp:
                    continue
            else:
                if acc <= comp:
                    continue

        
        if " - " in operation:
            _,_,val,m,_ = operation.split(" ")
            val = int(val)
            acc = val - acc
        else:
            _,_,_,p,val = operation.split(" ")
            val = int(val)
            acc += val



    return acc


def solve_2_reverse(puzzle_input: str) -> int:
    debug = 1
    if debug: puzzle_input = EXAMPLE
    candidates: set[int] = {2026}
    instructions = puzzle_input.strip().splitlines()

    for i, instruction in enumerate(reversed(instructions), start=1):

        operation, _, condition = instruction.partition(" if ")

        if "+" in operation:
            a = 1
            b = -int(operation.split()[-1])
        elif " - " in operation:
            a = -1
            b = int(operation.split()[2])
        else:
            raise ValueError(f"Unknown operation: {operation}")

        if not condition:
            candidates = {a * el + b for el in candidates}

        else:
            _, sign, raw_limit = condition.split()

            compare = comparators[sign]
            limit = int(raw_limit)

            predecessors: set[int] = set()

            for el in candidates:

                # Hypothesis 1: the operation was executed
                previous = a * el + b

                if compare(previous, limit):
                    predecessors.add(previous)

                # Hypothesis 2: the operation was skipped
                if not compare(el, limit):
                    predecessors.add(el)

            candidates = predecessors

        print(
            f"{i:3}/{len(instructions)} | "
            f"{len(candidates):12,} candidates"
        )

        if not candidates:
            break

    return len(candidates)

def solve_2(puzzle_input: str) -> int:
    candidates: list[Interval] = [Interval(2026, 2026)]
    instructions = puzzle_input.strip().splitlines()

    opposite: dict[str, str] = {
        "<": ">=",
        ">": "<=",
    }

    for i, instruction in enumerate(
        reversed(instructions), start=1
    ):
        operation, _, condition = instruction.partition(" if ")

        if "+" in operation:
            a = 1
            b = -int(operation.split()[-1])
        elif " - " in operation:
            a = -1
            b = int(operation.split()[2])
        else:
            raise ValueError(f"Unknown operation: {operation}")

        predecessors: list[Interval] = []

        if not condition:
            predecessors = [
                el.transform(a, b)
                for el in candidates
            ]

        else:
            _, sign, raw_limit = condition.split()
            limit = int(raw_limit)

            for el in candidates:

                # Hypothesis 1: executed
                executed = el.transform(a, b).clip(sign, limit)

                if executed is not None:
                    predecessors.append(executed)

                # Hypothesis 2: skipped
                skipped = el.clip(opposite[sign], limit)

                if skipped is not None:
                    predecessors.append(skipped)

        candidates = merge_intervals(predecessors)

        count = sum(el.size for el in candidates)

        print(
            f"{i:3}/{len(instructions)} | "
            f"{count:20,} candidates | "
            f"{len(candidates):12,} intervals"
        )

        if not candidates:
            break

    return sum(el.size for el in candidates)

if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1_comp(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
