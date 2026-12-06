from __future__ import annotations

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from get_input import GetInput

from dataclasses import dataclass, field
from collections import defaultdict, deque
from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray

@dataclass
class Bulb():
    id: int
    left: Bulb | None = None
    right: Bulb | None = None
    up: Bulb | None = None
    down: Bulb | None = None
    connected: set[Bulb] = field(default_factory=set)

    def connect(self, other: Bulb) -> None:
        self.connected.add(other)
        other.connected.add(self)
        
    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, value: object) -> bool:
        if isinstance(value, Bulb):
            return self.id == value.id
        if isinstance(value, int):
            return self.id == value
        return NotImplemented

    def __repr__(self) -> str:
        return f"{self.id} - {[other.id for other in self.connected]}"

type Position = tuple[int, int]
type Movement = Callable[[Position], Position]

def solve_1(puzzle_input: str) -> int:

    bulbs: dict[int, Bulb] = {}

    for line in puzzle_input.splitlines():
        bulb_str, bulbs_str = line.split("-")
        bulb_list_str = bulbs_str.split(",")

        bulb_id = int(bulb_str)
        bulb_list = [int(b) for b in bulb_list_str]
        
        current = bulbs.setdefault(bulb_id, Bulb(id=bulb_id))

        for bulb_id in bulb_list:
            other = bulbs.setdefault(bulb_id, Bulb(id=bulb_id))
            current.connect(other)

    G: dict[Position, Bulb] = {}

    corner = next(
        bulb for bulb in bulbs.values()
        if len(bulb.connected) == 2
    )

    right, down = corner.connected

    G[0, 0] = corner
    G[0, 1] = right
    G[1, 0] = down

    corner.right = right
    corner.down = down

    right.left = corner
    down.up = corner

    pos_left: Movement = lambda p: (p[0], p[1] - 1)
    pos_right: Movement = lambda p: (p[0], p[1] + 1)
    pos_up: Movement = lambda p: (p[0] - 1, p[1])
    pos_down: Movement = lambda p: (p[0] + 1, p[1])


    queue: deque[tuple[Position, Bulb]] = deque()
    visited: set[Bulb] = set()

    queue.append(((0, 0), corner))

    def find_right(position: Position) -> Bulb | None:
        row, col = position
        current = G[position]

        if current.right is not None:
            return current.right

        # Prima riga: seguiamo il bordo
        if row == 0:
            if col > 0 and len(current.connected) == 2:
                return None

            candidates = {
                bulb for bulb in current.connected
                if len(bulb.connected) <= 3
                and bulb != current.left
            }

            return next(iter(candidates), None)

        # Righe successive: intersezione
        upper = G[pos_up(position)]
        upper_right = G.get(pos_right(pos_up(position)))

        if upper_right is None:
            return None

        candidates = (
            current.connected
            & upper_right.connected
        ) - {upper}

        candidate, = candidates
        return candidate
        
    def find_down(position: Position) -> Bulb | None:
        current = G[position]

        known: set[Bulb] = {
            bulb
            for bulb in (current.left, current.right, current.up)
            if bulb is not None
        }

        candidates = current.connected - known

        return next(iter(candidates), None)

    while queue:
        position, current = queue.popleft()

        if current in visited:
            continue

        visited.add(current)
        G[position] = current

        current.left = G.get(pos_left(position))
        current.up = G.get(pos_up(position))

        current.right = find_right(position)
        current.down = find_down(position)

        if current.right is not None:
            current.right.left = current
            queue.appendleft((pos_right(position), current.right))

        if current.down is not None:
            current.down.up = current
            queue.append((pos_down(position), current.down))
        


    height = max(row for row, col in G) + 1
    width = max(col for row, col in G) + 1
    half = height // 2

    return G[half,half].id, G

def find_bulb(matrix: NDArray[np.int_], bulb_id: int,) -> NDArray[np.int_]:
    return np.argwhere(matrix == bulb_id)[0]

def solve_2(G: dict[Position, Bulb]) -> int:
    
    height = max(row for row, col in G) + 1
    width = max(col for row, col in G) + 1

    matrix: NDArray[np.int_] = np.array([
        [G[row, col].id for col in range(width)]
        for row in range(height)
    ], dtype=int)

    target_1 = np.array([47, 30])
    target_2 = np.array([29, 59])
    target_3 = np.array([56, 35])

    target_v12 = target_2 - target_1  # [-18, 29]
    target_v13 = target_3 - target_1  # [  9,  5]

    for k in range(4):
        rotated = np.rot90(matrix, k=k)
        reflected = np.fliplr(rotated)

        for candidate in (rotated, reflected):
            p1 = find_bulb(candidate, 1)
            p2 = find_bulb(candidate, 2)
            p3 = find_bulb(candidate, 3)

            v12 = p2 - p1
            v13 = p3 - p1

            if (
                np.array_equal(v12, target_v12)
                and np.array_equal(v13, target_v13)
            ):
                offset = target_1 - p1
                result = find_bulb(candidate, 2026) + offset

                return f"{result[0]},{result[1]}"






if __name__ == "__main__":
    puzzle_input = GetInput().input
    p1, G = solve_1(puzzle_input)
    print(f"Part 1: {p1}")
    print(f"Part 2: {solve_2(G)}")
