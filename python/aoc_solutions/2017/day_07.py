from __future__ import annotations
from pathlib import Path
import sys
from collections import deque, Counter


PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput
from typing import Optional, Union
from dataclasses import dataclass, field

GI = GetInput()

@dataclass
class Node:
    name: str
    weight: int
    upper: set[str]
    lower: set[str] = field(default_factory=set)
    weight_from_me: int = 0

def compute_weights(D: dict[str, Node], name: str) -> int:
    node = D[name]

    node.weight_from_me = node.weight + sum(
        compute_weights(D, child)
        for child in node.upper
    )

    return node.weight_from_me

def solve_1(test_string: str | None = None) -> tuple[dict[str, Node], str]:
    inputs_1 = GI.input if test_string is None else test_string
    
    D : dict[str,Node] = dict()
    for line in inputs_1.strip().splitlines():
        if "->" in line:
            left, right  = line.split("->")
            name, weight = left.strip().split(" ")
            uppers = set(right.strip().split(", "))
        else:
            name, weight = line.split(" ")
            uppers = set()
        weight = int(weight.strip().replace("(","").replace(")",""))

        nodo = Node(name, weight, uppers)
        D[name] = nodo
        
    for name,node in D.items():
        if node.upper:
            for upper_node in node.upper:
                D[upper_node].lower.add(name)

    for name,node in D.items():
        if not node.lower:
            compute_weights(D, name)
            return D, name

    return D, "None"

def get_branch_weight(D: dict[str, Node], name: str) -> int:
    next_node: deque[Node] = deque([D[name]])
    res = 0

    while next_node:
        nodo = next_node.popleft()
        res += nodo.weight

        for uppernode in nodo.upper:
            next_node.append(D[uppernode])

    return res

def solve_2(D: dict[str,Node], name: str) -> str:
    
    branches: dict[str, int] = {
        child: D[child].weight_from_me
        for child in D[name].upper
    }

    C = Counter(branches.values())
    wrong_weight  = C.most_common()[-1][0]
    correct_weight = C.most_common()[0][0]
    diff_to_add = correct_weight-wrong_weight
    print(wrong_weight, diff_to_add)

    wrong_node = D[next(
        name
        for name, weight in branches.items()
        if weight == wrong_weight
    )]
    wrong_node = next(
                D[node] for node in branches if branches[node] == wrong_weight
            )

    print(wrong_node)
    while True:
        sub_branches: dict[str, int] = {
            child: D[child].weight_from_me
            for child in wrong_node.upper
        }
        print(sub_branches)
        C = Counter(sub_branches.values())
        if len(C) <= 1:
            return wrong_node.weight + diff_to_add
        wrong_weight  = C.most_common()[-1][0]
        correct_weight = C.most_common()[0][0]
        wrong_node = next(
            D[node] for node in sub_branches if sub_branches[node] == wrong_weight
        )
        
    return 0



if __name__ == "__main__":
    test = """pbga (66)
xhth (57)
ebii (61)
havc (66)
ktlj (57)
fwft (72) -> ktlj, cntj, xhth
qoyq (66)
padx (45) -> pbga, havc, qoyq
tknk (41) -> ugml, padx, fwft
jptl (61)
ugml (68) -> gyxo, ebii, jptl
gyxo (61)
cntj (57)
"""
    D, name = solve_1()
    print(f"Part 1: {name}")
    print(f"Part 2: {solve_2(D, name)}")
