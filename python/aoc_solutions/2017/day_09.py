from __future__ import annotations

from pathlib import Path
import sys

from re import sub, findall

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput


GI = GetInput()


def solve_1(test_string: str | None = None) -> int:
    inputs_1 = GI.input if test_string is None else test_string
    pattern_1 = r"!."
    pattern_2 = r"<.*?>"

    fase_1_a = sub(pattern_1,"",inputs_1)
    fase_2_a = sub(pattern_2,"",fase_1_a)

    res = 0
    counter = 0

    for c in fase_2_a:
        if c not in ["{","}"]:
            continue
        if c == "{":
            counter +=1
            res += counter
        else:
            counter -= 1

    return res


def solve_2(test_string: str | None = None) -> int:
    inputs_1 = GI.input if test_string is None else test_string
    pattern_1 = r"!."
    pattern_2 = r"<.*?>"

    fase_1_a = sub(pattern_1,"",inputs_1)

    groups = findall(pattern_2,fase_1_a)

    return sum(len(group)-2 for group in groups)


if __name__ == "__main__":
    print(f"Part 1: {solve_1()}")
    print(f"Part 2: {solve_2()}")
