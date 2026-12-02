from __future__ import annotations

from pathlib import Path
import sys
import operator

from collections import defaultdict
from collections.abc import Callable

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput

GI = GetInput()

OPERATORS: dict[str, Callable[[int, int], bool]] = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "==": operator.eq,
    "!=": operator.ne,
}

ACTIONS: dict[str, Callable[[int, int], int]] = {
    "inc": operator.add,
    "dec": operator.sub,
}


def solve_1_2(
    test_string: str | None = None
) -> tuple[int, int]:
    inputs = GI.input if test_string is None else test_string

    D: defaultdict[str, int] = defaultdict(int)
    highest_ever: int = 0

    for line in inputs.splitlines():
        source, action, val, _, comparison, condition, c_val = line.split()

        value = int(val)
        c_value = int(c_val)

        # Inizializzazione del registro anche se non modificato
        D[source]

        if OPERATORS[condition](D[comparison], c_value):
            D[source] = ACTIONS[action](D[source], value)
            highest_ever = max(highest_ever, D[source])

    return max(D.values(), default=0), highest_ever


if __name__ == "__main__":
    print(f"Part 1 and 2: {solve_1_2()}")