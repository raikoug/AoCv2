from __future__ import annotations

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput
from collections import Counter
from itertools import product
from collections.abc import Iterator

def get_letters(line: str) -> list:
    res = list()
    for c in line:
        if c.isalpha():
            res.append(c)

    return res

def make_barcode(pattern: str, lenght: int) -> str:
    res = ""
    while len(res) < lenght:
        res += pattern

    return res[:lenght]

def check_barcode(damaged: str, barcode:str) -> bool:
    for l,r in zip(damaged,barcode):
        if l != "?":
            if l != r: return False
    return True

def generate(letters: str, max_length: int ) -> Iterator[str]:
    alphabet = set(letters)

    for length in range(len(alphabet), max_length + 1):
        for p in product(alphabet, repeat=length):
            if set(p) == alphabet:
                yield "".join(p)

def check_module(line: str, module: int) -> bool:

    # if pattern has lenght "module" then every char at index%module should be equal
    # False will trigger when:
        # 2 different chars are found ad index%module
        # 2 different char map to a `?`
    # otherwise true

    # we must remember the `?`, we can also remember all the pattern itself :D
    D: dict[int,str] = {}

    for i,c in enumerate(line):
        if c == "?":
            continue
        # get or set D[index%module] to `c` but if it was already set it doesn't change
        d_t = D.setdefault(i%module, c)
        if d_t == c:
            # if the actual value in D[index%module] == c then we are in 1 of the 2 condition we like:
              # we now setted it to `c` then we are euqal to `c`, it's the first time we get to this `index%module`
              # we setteed it to `c` bofore this cycle and we are good with the pattern
            continue
        else:
            # we are out of options, d_t != from a real character is wrong
            return False
            

    return True

def solve_1(puzzle_input: str) -> int:
    res: int = 0

    for line in puzzle_input.splitlines():
        qms = line.count("?")
        lns = len(line)
        if qms >= (lns - 1): 
            res += 1
            continue

        letters = get_letters(line)
        c = Counter(letters)
        distincts = len(c)
        if distincts == 1:
            res += 1
            continue

        patterns: Iterator[str] = generate(letters,lns)

        for p in patterns:
            tmp = make_barcode(p, lns)
            if check_barcode(line, tmp): 
                res += len(p)
                break
    return res


def solve_2(puzzle_input: str) -> int:
    puzzle_input_single_line = puzzle_input.replace("\n", "").strip()
    for i in range(1,len(puzzle_input_single_line)+1):
        if check_module(puzzle_input_single_line,i): return i
    return 0


if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
