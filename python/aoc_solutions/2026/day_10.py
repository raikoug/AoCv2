from __future__ import annotations

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from typing import TypeAlias
from dataclasses import dataclass
from collections import deque

G: TypeAlias = list[list[str]]
P: TypeAlias = tuple[int, int]
State: TypeAlias = tuple[P, int]
P2State: TypeAlias = tuple[int, ...]
Transitions: TypeAlias = tuple[int, int, int, int]

EXAMPLE: str = """###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################

#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################
"""

DIRECTIONS: tuple[P, ...] = ((1, 0), (0, 1), (-1, 0), (0, -1))


def around_P(actual: P) -> list[P]:
    return [(actual[0] + dr, actual[1] + dc) for dr, dc in DIRECTIONS]


def print_grid(grid: G) -> None:
    for line in grid:
        print("".join(line))


@dataclass
class Maze:
    grid: G
    robots: list[P]

    def print_maze(self) -> None:
        print_grid(self.grid)

    @classmethod
    def from_text(cls, text: str) -> Maze:
        grid: G = [list(line) for line in text.splitlines()]
        robots: list[P] = [
            (row, col)
            for row, line in enumerate(grid)
            for col, char in enumerate(line)
            if char == "@"
        ]
        return cls(grid, robots)


def parse_mazes(puzzle_input: str) -> list[Maze]:
    mazes: list[Maze] = []
    lines: list[str] = []
    for line in puzzle_input.splitlines():
        if line.strip():
            lines.append(line)
        elif lines:
            mazes.append(Maze.from_text("\n".join(lines)))
            lines.clear()
    if lines:
        mazes.append(Maze.from_text("\n".join(lines)))
    return mazes


def possible_ps(grid: G, actual_p: P, seen: set[P]) -> list[P]:
    return [p for p in around_P(actual_p)
            if p not in seen and grid[p[0]][p[1]] in {".", "S"}]


def solve_1(puzzle_input: str) -> int:
    debug = 0
    if debug:
        puzzle_input = EXAMPLE
    total = 1
    for maze in parse_mazes(puzzle_input):
        tmp_total = 0
        for robot in maze.robots:
            seen_p: set[P] = {robot}
            q: deque[State] = deque([(robot, 0)])
            while q:
                actual_p, distance = q.popleft()
                if maze.grid[actual_p[0]][actual_p[1]] == "S":
                    tmp_total += distance
                    break
                for new_p in possible_ps(maze.grid, actual_p, seen_p):
                    seen_p.add(new_p)
                    q.append((new_p, distance + 1))
        total *= tmp_total
    return total


@dataclass(frozen=True, slots=True)
class BroadcastMaze:
    positions: tuple[P, ...]
    transitions: tuple[Transitions, ...]
    initial: P2State
    goal: P2State

    @classmethod
    def from_maze(cls, maze: Maze) -> BroadcastMaze:
        positions: tuple[P, ...] = tuple(
            (r, c) for r, line in enumerate(maze.grid)
            for c, char in enumerate(line) if char != "#"
        )
        ids: dict[P, int] = {p: i for i, p in enumerate(positions)}
        transitions: list[Transitions] = []
        for i, (r, c) in enumerate(positions):
            transitions.append((
                ids.get((r + 1, c), i),  # DOWN
                ids.get((r, c + 1), i),  # RIGHT
                ids.get((r - 1, c), i),  # UP
                ids.get((r, c - 1), i),  # LEFT
            ))
        initial: P2State = tuple(ids[p] for p in maze.robots)
        # Match each robot with the only shelter in its connected component.
        goals: list[int] = []
        occupied: set[int] = set()
        for start in initial:
            seen: set[int] = {start}
            q: deque[int] = deque([start])
            shelters: list[int] = []
            while q:
                node = q.popleft()
                r, c = positions[node]
                if maze.grid[r][c] == "S":
                    shelters.append(node)
                for neighbor in transitions[node]:
                    if neighbor not in seen:
                        seen.add(neighbor)
                        q.append(neighbor)
            if occupied.intersection(seen) or len(shelters) != 1:
                raise ValueError("Expected one robot and one reachable shelter per component")
            occupied.update(seen)
            goals.append(shelters[0])
        return cls(positions, tuple(transitions), initial, tuple(goals))

    def broadcast_move(self, state: P2State, direction: int) -> P2State:
        return tuple(self.transitions[node][direction] for node in state)

    def is_solved(self, state: P2State) -> bool:
        return state == self.goal

    def decode(self, state: P2State) -> tuple[P, ...]:
        return tuple(self.positions[node] for node in state)


def shortest_broadcast(maze: BroadcastMaze) -> tuple[int, int]:
    seen: set[P2State] = {maze.initial}
    q: deque[tuple[P2State, int]] = deque([(maze.initial, 0)])
    while q:
        state, distance = q.popleft()
        if maze.is_solved(state):
            return distance, len(seen)
        for direction in range(len(DIRECTIONS)):
            new_state = maze.broadcast_move(state, direction)
            if new_state not in seen:
                seen.add(new_state)
                q.append((new_state, distance + 1))
    raise ValueError("No broadcast sequence reaches all shelters")


def solve_2(puzzle_input: str) -> int:
    debug = 1
    if debug:
        puzzle_input = EXAMPLE
    total = 1
    for i, maze in enumerate(parse_mazes(puzzle_input), start=1):
        broadcast = BroadcastMaze.from_maze(maze)
        distance, visited = shortest_broadcast(broadcast)
        print(f"Maze {i}: {len(maze.robots)} robots, {distance} instructions, {visited:,} discovered states")
        total *= distance
    return total


if __name__ == "__main__":
    from get_input import GetInput
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
