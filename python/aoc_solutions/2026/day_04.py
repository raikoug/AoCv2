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

        #print(line, letters, c)

        patterns: Iterator[str] = generate(letters,lns)

        for p in patterns:
            tmp = make_barcode(p, lns)
            if check_barcode(line, tmp): 
                res += len(p)
                print(f"FOUND! {line:>10} - {tmp:>10}")
                break
    return res


def solve_2(puzzle_input: str) -> int:
    return 0


if __name__ == "__main__":
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
